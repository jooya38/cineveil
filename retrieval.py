"""Local retrieval. Protected chat only accesses metadata, never the plot index."""
import re,json,math,os
from functools import lru_cache
from pathlib import Path
MEDIA=json.loads(Path('src/media.json').read_text('utf8'))
ALIASES={
    'tt1375666':{'코브':'Cobb','아서':'Arthur','팽이':'spinning top spins totem','사이토':'Saito','아리아드네':'Ariadne'},
    'tt0816692':{'쿠퍼':'Cooper','머피':'Murph','블랙홀':'black hole','중력':'gravity'},
    'tt6751668':{'기택':'Ki-taek','기우':'Ki-woo','기정':'Ki-jung','반지하':'semi-basement'},
    'tt0076759':{'루크':'Luke','레아':'Leia','베이더':'Vader','광선검':'lightsaber'},
    'tt0848228':{'토니':'Tony','로키':'Loki','헐크':'Hulk','토르':'Thor'}
}
def terms(mid,text):
    return [v for k,v in ALIASES.get(mid,{}).items() if k in text]

from contextvars import ContextVar
engine=ContextVar('inference_device',default='cpu')

def encoder():
    return _encoder(engine.get())

@lru_cache(maxsize=2)
def _encoder(device):
    from transformers import AutoModel,AutoTokenizer
    import torch
    torch.set_num_threads(int(os.environ.get('CINEVEIL_THREADS','4')))
    path='.local/encoder'
    return AutoTokenizer.from_pretrained(path,local_files_only=True),AutoModel.from_pretrained(path,local_files_only=True,use_safetensors=True).eval().to(device)

def embed(texts):
    import torch
    tok,net=encoder()
    out=[]
    with torch.inference_mode():
        for start in range(0,len(texts),12):
            data=tok(texts[start:start+12],padding=True,truncation=True,max_length=128,return_tensors='pt')
            data=data.to(net.device)
            vec=net(**data).last_hidden_state
            mask=data.attention_mask.unsqueeze(-1)
            out.append(torch.nn.functional.normalize((vec*mask).sum(1),dim=1))
    return torch.cat(out).cpu()

@lru_cache(maxsize=12)
def index(mid,plot):
    parts=[p.strip()[:550] for p in re.split(r'(?<=[.!?])\s+|\n+',plot) if len(p.strip())>12][:180]
    intro=MEDIA.get(mid,{}).get('description') or ''
    if not parts:return [],None,False
    return parts,embed(parts+([intro] if intro else [])),bool(intro)

def retrieve(movie,queries):
    parts,vec,has=index(movie['imdb_id'],movie['plot'])
    if not parts:return [[] for _ in queries]
    sims=embed(queries) @ vec.T
    hits=[]
    from sklearn.feature_extraction.text import TfidfVectorizer
    vocab=TfidfVectorizer(stop_words='english',analyzer='word')
    lex=vocab.fit_transform(parts+['plot synopsis'])
    expanded=[' '.join([q]+terms(movie['imdb_id'],q)) for q in queries]
    overlap=(vocab.transform(expanded)@lex[:-1].T).toarray()
    for query,sim,words in zip(queries,sims,overlap):
        order=sorted(range(len(parts)),key=lambda i:float(sim[i])+.65*words[i],reverse=True)
        if re.search('결말|마지막|ending|at the end',query,re.I):
            order=sorted(order,key=lambda i:float(sim[i])+.65*words[i]+.22*(i>=len(parts)-2),reverse=True)
        hits.append([dict(quote=parts[i],similarity=round(float(sim[i]),4),
                          lexical=round(float(words[i]),4),expanded=bool(terms(movie['imdb_id'],query)),
                          public=round(float(sim[-1]),4) if has else None,position=i+1)
                     for i in order[:3]])
    return hits

def genres(row):
    return {x.strip() for x in row['genre'].split(',') if x.strip()}

@lru_cache(maxsize=1)
def catalog():
    from server import connect
    with connect() as db:
        return [(dict(x),genres(x)) for x in db.execute("select imdb_id,title,year,vote_count,directors,genre from films where genre!='' order by cast(vote_count as int) desc")]

def director_ids(names):
    return {n.strip().casefold() for n in re.split(r'[,;/&]',names or '') if n.strip().casefold() not in ('','unknown','n/a','none','nan')}

def director_mode(q):
    s=re.sub(r'\s+','',q.lower())
    if re.search('다른감독|감독만다른|감독은다르게|감독이아닌|감독이다른|감독은다른|감독이다르|감독말고|감독제외|감독빼고|같은감독이아닌|다른연출|differentdirector|notsamedirector',s):return 'different'
    if re.search('같은감독|동일감독|감독이같|감독의다른|감독다른작품|samedirector',s):return 'same'
    return ''

def recommend(row,q,skip):
    g=genres(row)
    tags={'sf':'science fiction','공상과학':'science fiction','액션':'action','스릴러':'thriller','로맨스':'roman','공포':'horror','코미디':'comedy','애니':'animat','우주':'space','판타지':'fantasy','미스터리':'mystery','시간 여행':'time-travel'}
    wanted={v for k,v in tags.items() if k in q.lower() or v in q.lower()}
    mode=director_mode(q)
    original=director_ids(row['directors'])
    if mode and not original:return []
    def rank():
        for other,h in catalog():
            if other['imdb_id'] in skip or other['imdb_id']==row['imdb_id']:continue
            shared=g & h
            candidate=director_ids(other['directors'])
            director=bool(original & candidate)
            if mode=='different' and (director or not candidate or not shared):continue
            if mode=='same' and not director:continue
            if not shared and not director:continue
            if wanted and not all(w in other['genre'].lower() for w in wanted):continue
            value=len(shared)/len(g|h)+.42*director+.027*math.log1p(max(0,float(other['vote_count'] or 0)))
            why=(['같은 감독 · '+row['directors']] if director else ['다른 감독 · '+other['directors']] if mode=='different' else [])+sorted(shared)[:3]
            yield value,dict(other,reason=' / '.join(why))
    from heapq import nlargest
    return [x[1] for x in nlargest(3,rank(),key=lambda pair:pair[0])]

def field_answer(r,q):
    meta=MEDIA.get(r['imdb_id'],{})
    fields=[('감독|direct','감독',r['directors']),('개봉|연도|년도|몇 년|year|release','개봉 연도',r['year']),('장르|genre','장르',r['genre']),('배우|출연|cast|actor','출연',', '.join(meta.get('cast') or [])),('러닝|상영 시간|runtime|길이','상영 시간',meta.get('runtime'))]
    facts=[label+' · '+v for pattern,label,v in fields if re.search(pattern,q,re.I) and v]
    if facts:return dict(answer=' / '.join(facts),evidence=[r['title']+' · '+r['imdb_id']]+facts)
