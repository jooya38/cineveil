import sys;sys.path.insert(0,'.')
from pathlib import Path
from collections import Counter
from server import connect
from korean import title,genre,load,intro
from conversation import endings
import json,requests,re
base=Path('.local/demo')
info=json.loads((base/'info.json').read_text('utf8'))
info['intro']=intro
films=json.loads(Path('src/data.json').read_text('utf8'))['movies']
counts=Counter(f.stem.split('-')[0] for f in base.glob('tt*.json'))
ko=load('ko_feed',{})
info['koCounts']={mid:len(rows) for mid,rows in ko.items()}
counts.update(info['koCounts'])
info['counts']=counts
db=connect()
ids={r['imdb_id'] for r in films}|set(info['titles'])|set(counts)
rows=[]
for mid in sorted(ids):
    r=db.execute('select imdb_id,title,year,genre,directors,vote_count from films where imdb_id=?',(mid,)).fetchone()
    if r:rows.append(dict(r,ko=title(r),category=genre(r)))
reviews={f.stem:json.loads(f.read_text('utf8')) for f in base.glob('tt*.json')}
examples={}
for example in ["The acting was excellent. In the end, the main character dies and his friend turns out to be the killer. I loved the soundtrack.","연기가 정말 좋았다. 마지막에 주인공이 죽는다. 음악도 마음에 들었다.","The acting was excellent. Cobb fled the U.S., leaving his children behind. I loved the soundtrack."]:
    r=requests.post('http://127.0.0.1:8767/api/analyze',json={'q':example,'id':'tt1375666'},timeout=180)
    r.raise_for_status()
    examples[example]=r.json()
data=dict(koFeed=ko,info=info,lab=dict(json.loads((base/'lab.json').read_text('utf8')),metrics=load("metrics",None),cross=load("cross",None),rows=load('lab',[])),rows=rows,reviews=reviews,examples=examples,endings=endings)
(base/'public.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(len(rows),len(reviews))

