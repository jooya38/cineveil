"""Re-score cached Korean reviews and compare fixed-threshold decisions."""
import sys,json,csv,re
from pathlib import Path
sys.path.insert(0,'.')
from server import model,mixed_head,reaction,risk
import torch
root=Path('.local')
def read(name):return json.loads((root/name).read_text('utf8'))
def save(name,d):
    tmp=(root/name).with_suffix('.staging')
    tmp.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(root/name)
feed=read('ko_feed.json')
demo=read('demo/public.json')
parts=[x for reviews in feed.values() for review in reviews for x in review]
examples=[x for e in demo['examples'].values() for x in e['sentences'] if re.search('[가-힣]',x['text'])]
with (Path.home()/'Downloads/korean_labeled.csv').open(encoding='utf-8-sig') as f:old=[(r['text'],int(r['label'])) for r in csv.DictReader(f)]
labels=read('ko/decisions.json')
test=[(r['text'],int(labels[r['id']]['label']=='스포')) for r in read('ko/queue.json') if r['split']=='test' and labels[r['id']]['label']!='애매']
texts=sorted({x['text'] for x in parts+examples}|{s for s,y in old+test},key=len)
tok,m=model('xlmr_spoiler')
scores={}
with torch.inference_mode():
    for i in range(0,len(texts),12):
        b=texts[i:i+12]
        h=m.roberta(**tok(b,padding=True,truncation=True,max_length=256,return_tensors='pt')).last_hidden_state
        scores.update(zip(b,zip(m.classifier(h).softmax(-1)[:,1].tolist(),mixed_head()(h).softmax(-1)[:,1].tolist())))
for rows in (old,test):
    for mode in range(3):
        flags=[(s,y) for s,y in rows if risk(s) or (scores[s][int(mode>0)]>=.4 and not (mode==2 and reaction(s)))]
        print(len(rows),mode,len(flags),sum(y for s,y in flags),flush=True)
for x in parts+examples:
    s=x['text']
    x['mixed']=round(scores[s][1],6)
    x['reaction']=reaction(s)
    x['rule']=risk(s) or x.get('rule','')
    if x['rule']:x['reason']=x['rule']
for x in parts:
    x['score']=x['mixed']
    if not x['rule']:x['reason']='감탄·감상 단독 표현' if x['reaction'] else '한영 혼합 분류층'
demo['koFeed']=feed
save('ko_feed.json',feed)
save('demo/public.json',demo)
print('Updated',len(parts),[(x['mixed'],x['rule']) for x in examples])
