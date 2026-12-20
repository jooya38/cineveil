"""Fit only the XLM-R classification head. No review text or features go into git."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,json,time
from server import model
import torch
from safetensors.torch import save_file,load_file
root=Path('.local')
rows=json.loads((root/'queue.json').read_text('utf8'))
assert len(rows)==len(set(r['id'] for r in rows))==len(set(r['source'] for r in rows))==60
groups=lambda part:{r['mid'] for r in rows if r['split']==part}
assert not groups('train') & groups('test')
torch.manual_seed(20261220)
torch.set_num_threads(4)
start=time.time()
tok,net=model('xlmr_spoiler')
net.requires_grad_(False)
def encode(sentences):
    pieces=[]
    with torch.no_grad():
        for i in range(0,len(sentences),6):
            tensors=tok(sentences[i:i+6],padding=True,truncation=True,max_length=256,return_tensors='pt')
            pieces.append(net.roberta(**tensors).last_hidden_state[:,:1].contiguous())
    return torch.cat(pieces)
def fit(x,y):
    head=deepcopy(net.classifier).requires_grad_(True).train()
    optimizer=torch.optim.AdamW(head.parameters(),lr=0.0001,weight_decay=.01)
    weights=len(y)/(2*y.bincount().float())
    for _ in range(5):
        for batch in torch.randperm(len(y)).split(8):
            optimizer.zero_grad()
            loss=torch.nn.functional.cross_entropy(head(x[batch]),y[batch],weight=weights)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(head.parameters(),1.)
            optimizer.step()
    return head.eval()

def measure(head,x,y):
    with torch.no_grad():pred=head(x).softmax(-1)[:,1]>=.4
    tp=int((pred & y.bool()).sum())
    return dict(n=len(y),positive=int(y.sum()),detected=int(pred.sum()),tp=tp,
                recall=tp/max(1,int(y.sum())),precision=tp/max(1,int(pred.sum())),
                f1=2*tp/max(1,int(pred.sum()+y.sum())))
cache=root/'features.safetensors'
if '--prior-reviews' in sys.argv:
    import csv
    def records(name):
        with (Path.home()/'Downloads'/name).open(encoding='utf-8-sig') as f:
            return list(csv.DictReader(f))
    train=records('label_check_filled.csv')
    mask=records('mask_check_filled.csv')
    korean=records('korean_labeled.csv')
    assert not {r['title'] for r in train} & {r['영화'] for r in mask}
    assert all(r['내_판단'] in ('안전','스포') for r in train)
    head=fit(encode([r['review_text'] for r in train]),torch.tensor([int(r['내_판단']=='스포') for r in train]))
    report={'train':len(train),'source':'label_check_filled.csv','threshold':.4}
    for key,examples,field in [('inception',mask,'문장'),('ko',korean,'text')]:
        x=encode([r[field] for r in examples])
        y=torch.tensor([int(r.get('내_판단',r.get('label')) in ('스포','1')) for r in examples])
        report[key]={'baseline':measure(net.classifier,x,y),'adapted':measure(head,x,y)}
    save_file(head.state_dict(),root/'prior_head.safetensors')
    (root/'prior_metrics.json').write_text(json.dumps(report,indent=2))
    print(report)
    sys.exit()
if '--prepare' in sys.argv:
    X=encode([r['text'] for r in rows])
    save_file({r['id']:x.clone() for r,x in zip(rows,X)},cache)
    print('Encoded',X.shape,'in',round(time.time()-start,2),'s')
    # Engineering check only. The artificial labels are discarded with the head.
    subset=X[[i for i,r in enumerate(rows) if r['split']=='train']]
    demo=fit(subset,torch.arange(len(subset))%2)
    assert all(torch.isfinite(p).all() for p in demo.parameters())
    assert not torch.equal(demo.out_proj.weight,net.classifier.out_proj.weight)
    print('Gradient test passed. No trained weights retained.')
    sys.exit()
labels=json.loads((root/'decisions.json').read_text('utf8'))
if not all(r['id'] in labels for r in rows) and '--allow-skipped' not in sys.argv:
    raise SystemExit('Waiting for completed labels')
features=load_file(cache)
def split(part):
    keep=[r for r in rows if r['split']==part and labels.get(r['id'],{}).get('label') in ('안전','스포')]
    y=torch.tensor([int(labels[r['id']]['label']=='스포') for r in keep])
    print(part,len(keep),Counter(y.tolist()))
    if len(set(y.tolist()))<2:raise SystemExit('Need both classes for '+part)
    return torch.stack([features[r['id']] for r in keep]),y
if '--cross' in sys.argv:
    import csv
    from korean import risk
    with (Path.home()/'Downloads/korean_labeled.csv').open(encoding='utf-8-sig') as f:old=list(csv.DictReader(f))
    assert {r['label'] for r in old}=={'0','1'}
    xx=encode([r['text'] for r in old])
    yy=torch.tensor([int(r['label']) for r in old])
    english=deepcopy(net.classifier).eval()
    english.load_state_dict(load_file(root/'adapted_head.safetensors'))
    heads={'base':net.classifier,'english':english}
    tests={'english':split('test'),'previous_ko':(xx,yy)}
    kd=root/'ko'
    if (kd/'decisions.json').exists():
        k=json.loads((kd/'decisions.json').read_text('utf8'))
        q=json.loads((kd/'queue.json').read_text('utf8'))
        assert len(k)==len(q)==60 and all(k[r['id']]['label'] in ('스포','안전','애매') for r in q)
        features.update(dict(zip([r['id'] for r in q],encode([r['text'] for r in q]))))
        rows+=q
        labels.update(k)
        assert not groups('train') & groups('test')
        assert not {r['text'] for r in old}&{r['text'] for r in q}
        heads['mixed']=fit(*split('train'))
        save_file(heads['mixed'].state_dict(),kd/'mixed.safetensors')
        rows=q
        tests['new_ko']=split('test')
    report={key:{name:measure(h,*pair) for name,h in heads.items()} for key,pair in tests.items()}
    with torch.no_grad():
        pred=(net.classifier(xx).softmax(-1)[:,1]>=.4)|torch.tensor([bool(risk(r['text'])) for r in old])
    report['rule_check']=dict(detected=int(pred.sum()),tp=int((pred&yy.bool()).sum()))
    (root/'cross.json').write_text(json.dumps(report,indent=2))
    print(report)
    sys.exit()
x,y=split('train')
xt,yt=split('test')
head=fit(x,y)
result=dict(baseline=measure(net.classifier,xt,yt),adapted=measure(head,xt,yt),train=len(y),
            excluded=len(rows)-len(y)-len(yt),threshold=.4)
save_file(head.state_dict(),root/'adapted_head.safetensors')
(root/'metrics.json').write_text(json.dumps(result,indent=2))
print(result)
