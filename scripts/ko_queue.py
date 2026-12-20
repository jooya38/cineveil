import json,random,hashlib
from pathlib import Path
d=Path('.local/ko')
d.mkdir(exist_ok=True)
names=dict(zip('tt1375666 tt0816692 tt0848228 tt0468569 tt0111161 tt0103064 tt0076759 tt0086190 tt0080684 tt6751668'.split(),'인셉션 인터스텔라 어벤져스 다크나이트 쇼생크탈출 터미네이터2 새로운희망 제다이의귀환 제국의역습 기생충'.split()))
q=[]
rng=random.Random(21)
for mid,reviews in json.loads(Path('.local/ko_feed.json').read_text('utf8')).items():
 rng.shuffle(reviews)
 reviews.sort(key=lambda r:not any(p['rule'] for p in r))
 for j,r in enumerate(reviews[:6]):
  i=next((i for i,p in enumerate(r) if p['rule']),0)
  text=r[i]['text']
  q.append(dict(mid=mid,movie=names[mid],text=text,before=' '.join(p['text'] for p in r[:i]),after=' '.join(p['text'] for p in r[i+1:]),id='ko'+hashlib.sha256(text.encode()).hexdigest()[:14],split='test' if mid in ['tt1375666','tt0086190','tt6751668'] else 'train'))
rng.shuffle(q)
assert len(set(r['id'] for r in q))==60
with (d/'queue.json').open('x',encoding='utf8') as f:json.dump(q,f)
