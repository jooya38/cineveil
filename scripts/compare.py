from pathlib import Path
import json,torch
from server import model,connect
from pipeline import combine
from safetensors.torch import load_file
from copy import deepcopy
D=Path('.local')
sentences=json.loads((D/'lab.json').read_text('utf8'))
truth=json.loads(Path('src/data.json').read_text('utf8'))['scores']
tok,m=model('xlmr_spoiler')
head=deepcopy(m.classifier).eval()
head.load_state_dict(load_file(D/'prior_head.safetensors'))
with connect() as db:r=db.execute("select imdb_id,title,plot from films where imdb_id='tt1375666'").fetchone()
for start in range(0,len(sentences),6):
    part=sentences[start:start+6]
    with torch.inference_mode():
        h=m.roberta(**tok([x['text'] for x in part],padding=True,truncation=True,max_length=256,return_tensors='pt')).last_hidden_state
        for x,a in zip(part,head(h).softmax(-1)[:,1].tolist()):x['adapted']=round(a,5)
for g in ['1','2','3','4']:
    subset=[x for x in sentences if x['group']==g]
    combine(r,subset,model)
    print('completed',g,flush=True)
result=[]
for x,(score,y) in zip(sentences,truth):
    result.append(dict(text=x['text'],group=x['group'],adapted=x['adapted'],boost=x['boost'],reason=x['reason']))
for kind in ('base','adapted','hybrid'):
    values=[(a if kind=='base' else x['adapted'] if kind=='adapted' else a+x['boost'],y) for x,(a,y) in zip(result,truth)]
    h=[y for s,y in values if s>=.4]
    print(kind,len(h),sum(h),2*sum(h)/(len(h)+14))
(D/'lab-v6.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
(D/'lab-v6.json').replace(D/'lab.json')
