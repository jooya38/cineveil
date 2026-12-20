from server import model
import csv,torch
from pathlib import Path
tok,m=model('xlmr_spoiler')
assert m.config.id2label[1]=='스포일러'
for name,key in [('mask_check_filled','문장'),('korean_labeled','text')]:
    rows=list(csv.DictReader((Path.home()/'Downloads'/(name+'.csv')).open(encoding='utf-8-sig')))
    scores=[]
    with torch.inference_mode():
        for i in range(0,len(rows),8):
            batch=tok([r[key] for r in rows[i:i+8]],padding=True,truncation=True,max_length=256,return_tensors='pt')
            scores.extend(m(**batch).logits.softmax(-1)[:,1].tolist())
    if key=='문장':
        errors=[abs(s-float(r['모델확률'])) for r,s in zip(rows,scores)]
        print('max error',max(errors),'within .001',sum(e<=.001 for e in errors))
    for v in [.4,.1,.05] if key=='문장' else [.5]:
        print(name,v,sum(s>=v for s in scores),sum(s>=v and r.get('내_판단',r.get('label')) in ('스포','1') for r,s in zip(rows,scores)))
print('ready')
