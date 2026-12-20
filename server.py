import sys,sqlite3,json,re,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
from functools import lru_cache
sys.path.insert(0,str(Path('.runtime').resolve()))
lock=threading.Lock()
def connect():
    db=sqlite3.connect('file:.local/catalog.db?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    return db

@lru_cache(maxsize=2)
def model(kind):
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,AutoModelForSequenceClassification
    torch.set_num_threads(4)
    folder=Path('.local')/kind
    if kind=='xlmr_spoiler' and not folder.exists():
        folder=Path.home()/'Downloads/xlmr_spoiler'
    if not (folder/'model.safetensors').exists():
        raise FileNotFoundError(kind)
    cls=AutoModelForCausalLM if kind=='qwen' else AutoModelForSequenceClassification
    return AutoTokenizer.from_pretrained(folder,local_files_only=True),cls.from_pretrained(folder,local_files_only=True,use_safetensors=True).eval()

def analyze(text):
    import torch
    tok,m=model('xlmr_spoiler')
    if not text.strip() or len(text)>2000:
        return {'error':'1~2,000자 이내로 입력해 주세요.'}
    chunks=[s.strip() for s in re.split(r'\n+|(?<=[.!?。！？])\s+|(?<=[.!?。！？])(?=[가-힣])',text.strip()) if s.strip()]
    if len(chunks)>12:
        return {'error':'문장이 12개를 넘습니다. 리뷰를 나눠서 검사해 주세요.'}
    if m.config.id2label.get(1)!='스포일러':
        raise ValueError('Unexpected label mapping')
    context=[' '.join(chunks[max(i-1,0):i+2]) for i in range(len(chunks))]
    inputs=list(dict.fromkeys(chunks+context))
    scores={}
    with torch.inference_mode():
        for i in range(0,len(inputs),6):
            batch=inputs[i:i+6]
            tokens=tok(batch,padding=True,truncation=True,max_length=256,return_tensors='pt')
            scores.update(zip(batch,m(**tokens).logits.softmax(-1)[:,1].tolist()))
    return {'sentences':[dict(text=x,score=scores[x],context=scores[c],truncated=len(tok(x,verbose=False).input_ids)>256,
                            contextTruncated=len(tok(c,verbose=False).input_ids)>256) for x,c in zip(chunks,context)]}

def answer(req):
    import torch
    from sklearn.feature_extraction.text import TfidfVectorizer
    with connect() as db:
        r=db.execute('select * from films where imdb_id=?',(req['id'],)).fetchone()
    if not r: return {'answer':'영화 정보가 없습니다.'}
    question=req['q'][:300]
    fields=[('감독|direct','감독','directors'),('개봉|연도|년도|몇 년|year|release','개봉 연도','year'),('장르|genre','장르','genre')]
    facts=[label+' · '+r[key] for pattern,label,key in fields if re.search(pattern,question,re.I) and r[key]]
    if facts:return dict(answer=' / '.join(facts),evidence=[r['title']+' · '+r['imdb_id']]+facts)
    evidence=[r['title']+' ('+r['year']+')', 'Director: '+r['directors'],'Genre: '+r['genre']]
    if req.get('spoilers') is True:
        parts=[s[:450] for s in re.split(r'(?<=[.!?])\s+',r['plot']) if len(s)>15]
        if parts:
            matrix=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4)).fit_transform(parts+[question])
            sim=(matrix[:-1]@matrix[-1].T).toarray().ravel()
            evidence.extend(parts[i] for i in sim.argsort()[::-1][:2] if sim[i]>0.01)
    if len(evidence)<=3:return dict(answer='근거 부족 · 보호 모드에서는 감독, 개봉 연도, 장르를 질문할 수 있어요.',evidence=evidence)
    evidence=evidence[3:]
    tok,m=model('qwen')
    messages=[{'role':'system','content':'Answer the question by copying one exact contiguous passage from the evidence, in English. No commentary. If missing say UNKNOWN.'},{'role':'user','content':'Evidence: '+'\n'.join(evidence)+'\nQuestion: '+question}]
    inputs=tok.apply_chat_template(messages,add_generation_prompt=True,enable_thinking=False,return_tensors='pt',return_dict=True)
    with torch.inference_mode():
        result=m.generate(**inputs,max_new_tokens=48,do_sample=False,pad_token_id=tok.eos_token_id)
    out=tok.decode(result[0,inputs.input_ids.shape[1]:],skip_special_tokens=True)
    out=out.strip().strip('"')
    if len(out)<4 or not any(out in x for x in evidence):
        out='생성 답변을 원문과 대조할 수 없어 검색 근거만 표시합니다.'
    return dict(answer=out,evidence=evidence)
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory='dist',**kwargs)
    def send_json(self,data,status=200):
        b=json.dumps(data).encode()
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if urlsplit(self.path).path!='/api/search':return super().do_GET()
        q=parse_qs(urlsplit(self.path).query).get('q',[''])[0][:80]
        with connect() as db:
            rows=db.execute('select imdb_id,title,year,vote_count,directors,genre from films where instr(lower(title),lower(?)) or year=? or imdb_id=? order by cast(vote_count as integer) desc limit 40',(q,q,q))
            self.send_json([dict(r) for r in rows])
    def do_POST(self):
        if self.path not in ('/api/analyze','/api/ask') or self.headers.get_content_type()!='application/json':return self.send_error(400)
        try:
            req=json.loads(self.rfile.read(min(10000,int(self.headers.get('Content-Length',0)))))
            with lock: res=answer(req) if self.path.endswith('ask') else analyze(req['q'])
            self.send_json(res)
        except FileNotFoundError:self.send_json({'error':'로컬 모델 파일을 확인해 주세요.'},503)
        except Exception as e:
            print(type(e),str(e)[:250],flush=True)
            self.send_json({'error':'분석을 완료하지 못했습니다.'},500)
if __name__=='__main__':ThreadingHTTPServer(('127.0.0.1',8767),Handler).serve_forever()
