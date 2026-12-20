"""Only forward validated film questions and review checks. No file serving."""
import json,re,time,threading,http.client
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from collections import deque
origin='https://cineveil-lab.vercel.app'
paths={'/api/analyze','/api/ask'}
slots=threading.BoundedSemaphore(2)
recent=deque()
mutex=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(12)
    def log_message(self,*args):pass
    def emit(self,status,data=b'{}'):
        self.send_response(status)
        self.send_header('Access-Control-Allow-Origin',origin)
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS')
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_OPTIONS(self):self.emit(204 if self.path in paths else 404,b'')
    def do_GET(self):
        if self.path!='/health':return self.emit(404)
        c=http.client.HTTPConnection('127.0.0.1',8767,timeout=3)
        try:
            c.request('GET','/api/lab')
            self.emit(200 if c.getresponse().status==200 else 503,b'{"live":true}')
        except OSError:self.emit(503)
        finally:c.close()
    def do_POST(self):
        if self.path not in paths or self.headers.get('Origin')!=origin:return self.emit(403)
        if self.headers.get_content_type()!='application/json':return self.emit(415)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=10000:return self.emit(413)
            d=json.loads(self.rfile.read(n))
            if not isinstance(d,dict) or not isinstance(d.get('q'),str) or not 0<len(d['q'].strip())<=2000 or not re.fullmatch('tt[0-9]{7,10}',str(d.get('id',''))):return self.emit(400)
            payload=dict(id=str(d['id']),q=d['q'],spoilers=d.get('spoilers') is True,previous=str(d.get('previous',''))[:200],skip=[s for s in (d.get('skip') or [])[:60] if isinstance(s,str)])
        except (ValueError,TypeError,RecursionError,KeyError):return self.emit(400)
        with mutex:
            now=time.monotonic()
            while recent and recent[0]<now-60:recent.popleft()
            if len(recent)>=24 or not slots.acquire(False):return self.emit(429)
            recent.append(now)
        c=http.client.HTTPConnection('127.0.0.1',8767,timeout=105)
        try:
            c.request('POST',self.path,json.dumps(payload,ensure_ascii=False).encode(),{'Content-Type':'application/json'})
            r=c.getresponse()
            self.emit(r.status,r.read() if r.status==200 else b'{}')
        except (OSError,http.client.HTTPException):self.emit(503)
        finally:c.close();slots.release()
ThreadingHTTPServer(('127.0.0.1',8785),Handler).serve_forever()
