from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import csv,io,json,threading
lock=threading.Lock()
import sys
ko='--ko' in sys.argv
root=Path('.local/ko' if ko else '.local')
port=8771 if ko else 8770
queue=json.loads((root/'queue.json').read_text('utf8'))
save=root/'decisions.json'
labels=json.loads(save.read_text('utf8')) if save.exists() else {}
class Handler(BaseHTTPRequestHandler):
    def send(self,data,mime='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
        self.wfile.write(data.encode('utf8'))
    def do_GET(self):
        if self.path=='/':return self.send(Path('label.html').read_text('utf8').replace('cineveil_labels.csv','cineveil_ko.csv' if ko else 'cineveil_labels.csv').replace('REVIEW LAB','한국어 검수' if ko else 'REVIEW LAB'),'text/html')
        if self.path=='/data':return self.send(json.dumps(dict(rows=[{k:x[k] for k in ['movie','id','text','before','after']} for x in queue],labels=labels)))
        if self.path=='/labels.csv':
            buf=io.StringIO()
            w=csv.writer(buf)
            w.writerow(['id','movie','text','label','type','note'])
            for x in queue:
                l=labels.get(x['id'],{})
                row=[x['id'],x['movie'],x['text'],l.get('label',''),l.get('type',''),l.get('note','')]
                w.writerow(["'"+s if s.startswith(('=','+','-','@')) else s for s in row])
            return self.send('\ufeff'+buf.getvalue(),'text/csv')
        self.send_error(404)
    def do_POST(self):
        with lock:self.write_decision()
    def write_decision(self):
        if self.path!='/save' or self.headers.get('Origin') not in (f'http://127.0.0.1:{port}',f'http://localhost:{port}') or self.headers.get_content_type()!='application/json':return self.send_error(403)
        d=json.loads(self.rfile.read(min(5000,int(self.headers['Content-Length']))))
        if d['id'] not in {x['id'] for x in queue} or d['label'] not in ('안전','애매','스포'):return self.send_error(400)
        new={**labels,d['id']:d}
        tmp=save.with_suffix('.tmp')
        tmp.write_text(json.dumps(new,ensure_ascii=False),encoding='utf8')
        tmp.replace(save)
        labels.update(new)
        self.send('{}')
ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
