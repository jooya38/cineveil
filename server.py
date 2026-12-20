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

@lru_cache(maxsize=2)
def model(kind):
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,AutoModelForSequenceClassification
    torch.set_num_threads(int(os.environ.get('CINEVEIL_THREADS','4')))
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
    scores,adapted={},{}
    head=None
    path=Path('.local/adapted_head.safetensors')
    if path.exists():
        from copy import deepcopy
        from safetensors.torch import load_file
        head=deepcopy(m.classifier).eval()
        head.load_state_dict(load_file(path))
    with torch.inference_mode():
        for i in range(0,len(inputs),6):
            batch=inputs[i:i+6]
            tokens=tok(batch,padding=True,truncation=True,max_length=256,return_tensors='pt')
            hidden=m.roberta(**tokens).last_hidden_state
            scores.update(zip(batch,m.classifier(hidden).softmax(-1)[:,1].tolist()))
            if head is not None:
                adapted.update(zip(batch,head(hidden).softmax(-1)[:,1].tolist()))
    return {'sentences':[dict(text=x,score=scores[x],adapted=adapted.get(x),context=scores[c],truncated=len(tok(x,verbose=False).input_ids)>256,
                            contextTruncated=len(tok(c,verbose=False).input_ids)>256) for x,c in zip(chunks,context)]}

from pipeline import combine,chat

def process(req):
    rows=analyze(req['q'])
    if not req.get('id') or 'error' in rows:return rows
    with connect() as db:
        movie=db.execute('select imdb_id,title,plot from films where imdb_id=?',(req['id'],)).fetchone()
    if not movie:return {'error':'영화 정보를 찾지 못했습니다.'}
    return combine(movie,rows['sentences'],model)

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
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=10000:return self.send_error(413)
            req=json.loads(self.rfile.read(size))
            if not isinstance(req,dict) or not isinstance(req.get('q'),str):return self.send_error(400)
            with lock: res=chat(req,connect,model) if self.path.endswith('ask') else process(req)
            self.send_json(res)
        except FileNotFoundError:self.send_json({'error':'로컬 모델 파일을 확인해 주세요.'},503)
        except Exception as e:
            print(type(e),str(e)[:250],flush=True)
            self.send_json({'error':'분석을 완료하지 못했습니다.'},500)
if __name__=='__main__':ThreadingHTTPServer((os.getenv('CINEVEIL_HOST','127.0.0.1'),int(os.getenv('PORT','8767'))),Handler).serve_forever()
