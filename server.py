import os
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

from retrieval import engine
def model(kind):
    return _model(kind,engine.get())

@lru_cache(maxsize=4)
def _model(kind,device):
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,AutoModelForSequenceClassification
    torch.set_num_threads(int(os.environ.get('CINEVEIL_THREADS','4')))
    folder=Path('.local')/kind
    if kind=='xlmr_spoiler' and not folder.exists():
        folder=Path.home()/'Downloads/xlmr_spoiler'
    if not (folder/'model.safetensors').exists():
        raise FileNotFoundError(kind)
    cls=AutoModelForCausalLM if kind=='qwen' else AutoModelForSequenceClassification
    return AutoTokenizer.from_pretrained(folder,local_files_only=True),cls.from_pretrained(folder,local_files_only=True,use_safetensors=True).eval().to(device)

def mixed_head():
    return _mixed_head(engine.get())

@lru_cache(maxsize=2)
def _mixed_head(device):
    from copy import deepcopy
    from safetensors.torch import load_file
    head=deepcopy(model('xlmr_spoiler')[1].classifier).eval()
    head.load_state_dict(load_file('.local/ko/mixed.safetensors'))
    return head

def analyze(text,feed=False):
    import torch
    tok,m=model('xlmr_spoiler')
    if not text.strip() or len(text)>2000:
        return {'error':'1~2,000자 이내로 입력해 주세요.'}
    chunks=[s.strip() for s in re.split(r'\n+|(?<=[.!?。！？])\s+|(?<=[.!?。！？])(?=[가-힣])',text.strip()) if s.strip()]
    if len(chunks)>12 and not feed:
        return {'error':'문장이 12개를 넘습니다. 리뷰를 나눠서 검사해 주세요.'}
    if m.config.id2label.get(1)!='스포일러':
        raise ValueError('Unexpected label mapping')
    context=[' '.join(chunks[max(i-1,0):i+2]) for i in range(len(chunks))]
    inputs=list(dict.fromkeys(chunks+context))
    scores,adapted,mixed={},{},{}
    use_ko=bool(re.search('[가-힣]',text)) and Path('.local/ko/mixed.safetensors').exists()
    head=None
    path=Path('.local/adapted_head.safetensors')
    if not path.exists():path=Path('.local/prior_head.safetensors')
    if path.exists():
        from copy import deepcopy
        from safetensors.torch import load_file
        head=deepcopy(m.classifier).eval()
        head.load_state_dict(load_file(path))
    with torch.inference_mode():
        for i in range(0,len(inputs),6):
            batch=inputs[i:i+6]
            tokens=tok(batch,padding=True,truncation=True,max_length=256,return_tensors='pt')
            hidden=m.roberta(**tokens.to(m.device)).last_hidden_state
            scores.update(zip(batch,m.classifier(hidden).softmax(-1)[:,1].tolist()))
            if use_ko:mixed.update(zip(batch,mixed_head()(hidden).softmax(-1)[:,1].tolist()))
            if head is not None:
                adapted.update(zip(batch,head(hidden).softmax(-1)[:,1].tolist()))
    return {'sentences':[dict(text=x,mixed=mixed.get(x) if re.search('[가-힣]',x) else None,reaction=reaction(x),score=scores[x],adapted=adapted.get(x),context=scores[c],truncated=len(tok(x,verbose=False).input_ids)>256,
                            contextTruncated=len(tok(c,verbose=False).input_ids)>256) for x,c in zip(chunks,context)]}

from pipeline import combine,chat
from korean import reaction,load,search,risk,titles,intro
from conversation import reply
reviews=load('reviews',{})
ko_feed=load('ko_feed',{})
@lru_cache(maxsize=250)
def review(mid,i):
    cached=load(f'demo/{mid}-{i}',None)
    if cached:return cached
    parts=reviews[mid][i]
    outcome=process(dict(id=mid,q=chr(10).join(parts)))
    if 'sentences' not in outcome:
        outcome=process(dict(id=mid,q=' '.join(parts),feed=True))
    return [dict(text=r['text'],score=round(r['score'],4),boost=r['boost'],reason=r['reason'],rule=r['rule']) for r in outcome['sentences']]


def process(req):
    rows=analyze(req['q'],req.get('feed') is True)
    if not req.get('id') or 'error' in rows:return rows
    with connect() as db:
        movie=db.execute('select imdb_id,title,plot from films where imdb_id=?',(req['id'],)).fetchone()
    if not movie:return {'error':'영화 정보를 찾지 못했습니다.'}
    result=combine(movie,rows['sentences'],model)
    for row in result['sentences']:row['rule']=risk(row['text'])
    return result

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory='dist',**kwargs)
    def end_headers(self):
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def send_json(self,data,status=200):
        b=json.dumps(data).encode()
        self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        path=urlsplit(self.path).path
        args=parse_qs(urlsplit(self.path).query)
        if path=='/api/info':
            return self.send_json(dict(titles=titles(),intro=intro,koCounts={k:len(v) for k,v in ko_feed.items()},counts={k:len(reviews.get(k,[]))+len(ko_feed.get(k,[])) for k in reviews.keys()|ko_feed.keys()}))
        if path=='/api/lab':
            return self.send_json(dict(rows=load('lab',[]),prior=load('prior_metrics',None),cross=load('cross',None),metrics=load('metrics',None)))
        if path=='/api/reviews':
            mid=args.get('id',[''])[0]
            if args.get('lang')==['ko']:
                idx=args.get('i',[''])[0]
                rows=ko_feed.get(mid,[])
                if not idx.isdecimal() or len(idx)>6 or int(idx)>=len(rows):return self.send_json([],404)
                return self.send_json(rows[int(idx)])
            if mid not in reviews:return self.send_json([])
            try:
                i=int(args.get('i',['0'])[0])
                if not 0<=i<len(reviews[mid]):return self.send_json([],404)
                items=load(f'demo/{mid}-{i}',None)
                if not items:
                    with lock:items=review(mid,i)
                return self.send_json(items)
            except Exception as exc:
                print(type(exc),str(exc)[:180],flush=True)
                return self.send_json([],500)
        if path!='/api/search':return super().do_GET()
        with connect() as db:
            self.send_json(search(db,args.get('q',[''])[0][:80]))
    def do_POST(self):
        if self.path not in ('/api/analyze','/api/ask') or self.headers.get_content_type()!='application/json':return self.send_error(400)
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=10000:return self.send_error(413)
            req=json.loads(self.rfile.read(size))
            if not isinstance(req,dict) or not isinstance(req.get('q'),str):return self.send_error(400)
            with lock: res=reply(req,connect,model,chat) if self.path.endswith('ask') else process(req)
            self.send_json(res)
        except FileNotFoundError:self.send_json({'error':'로컬 모델 파일을 확인해 주세요.'},503)
        except Exception as e:
            print(type(e),str(e)[:250],flush=True)
            self.send_json({'error':'분석을 완료하지 못했습니다.'},500)
if __name__=='__main__' and '--lab' in sys.argv:
    sys.modules['server']=sys.modules[__name__]
    import runpy
    def calculate_lab():
        with lock:runpy.run_path('scripts/compare.py')
    threading.Thread(target=calculate_lab,daemon=True).start()
if __name__=='__main__':ThreadingHTTPServer((os.getenv('CINEVEIL_HOST','127.0.0.1'),int(os.getenv('PORT','8767'))),Handler).serve_forever()
