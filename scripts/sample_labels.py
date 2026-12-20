import csv,random,json,re,zipfile,hashlib
from pathlib import Path
from collections import defaultdict
base=Path('.local')
d=Path.home()/'Downloads'
films={'tt1375666':'인셉션','tt0076759':'스타워즈 IV','tt0080684':'스타워즈 V','tt0086190':'스타워즈 VI','tt0468569':'다크 나이트','tt0103064':'터미네이터 2'}
def norm(s):return re.sub(r'\W+','',s.casefold())
def read(name):
    with (d/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
old={norm(r['review_text']) for r in read('label_check_filled')}
oldsent={norm(r['문장']) for r in read('mask_check_filled')}|{norm(r['text']) for r in read('korean_labeled')}
rng=random.Random(20261220)
pool=defaultdict(list)
with zipfile.ZipFile(base/'imdb.zip').open('IMDB_reviews.json') as f:
    for line in f:
        if not any(i in line[:160] for i in [x.encode() for x in films]):continue
        r=json.loads(line)
        mid=r['movie_id']
        if mid not in films:continue
        s=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',r['review_text'])).strip()
        if norm(s) in old:continue
        parts=re.split(r'(?<=[.!?])\s+(?=[A-Z"])',s)
        if any(norm(t) in oldsent for t in parts):continue
        candidates=[j for j,t in enumerate(parts) if 38<=len(t)<=180 and norm(t) not in oldsent and not re.search('spoiler|http|rating|/10',t,re.I)]
        if not candidates:continue
        event=[j for j in candidates if re.search(r'\b(dies?|kills?|killed|leaves?|returns?|reveals?|finally|actually|ends?|becomes?|father|discovers?|saves?|finds?|escapes?|tells?|turns?|destroys?|ending|death|twist)\b',parts[j],re.I)]
        j=rng.choice(event or candidates)
        pool[mid,bool(event)].append(dict(movie=films[mid],mid=mid,source=hashlib.sha256(norm(s).encode()).hexdigest()[:16],text=parts[j],before=parts[j-1][-260:] if j else '',after=parts[j+1][:260] if j+1<len(parts) else '',split='test' if mid in ['tt1375666','tt0086190'] else 'train'))
out=[]
for mid in films:
    for flag,n in [(True,6),(False,4)]:
        rng.shuffle(pool[mid,flag])
        for x in pool[mid,flag]:
            k=norm(x['text'])
            if k in oldsent:continue
            x['id']=hashlib.sha256(k.encode()).hexdigest()[:14]
            oldsent.add(k)
            out.append(x)
            n-=1
            if n==0:break
        assert not n,(mid,flag)
rng.shuffle(out)
p=base/'queue.json'
if p.exists() and (base/'decisions.json').exists():raise SystemExit('Existing queue preserved')
p.write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
print(len(out),len({x['id'] for x in out}),len({x['source'] for x in out}))

