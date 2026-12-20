from pathlib import Path
import shutil,gzip,re
out=Path('.local/public')
out.mkdir(exist_ok=True)
assets=Path('dist/assets')
(out/'assets').mkdir(exist_ok=True)
for file in assets.iterdir():shutil.copyfile(file,out/'assets'/file.name)
source=Path('deploy/demo.js').read_text('utf8').replace("original('/sample.json').then(r=>r.json())","original('/sample.dat').then(r=>new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json())")
(out/'sample.dat').write_bytes(gzip.compress(Path('.local/demo/public.json').read_bytes()))
endpoint=Path('.local/cloud-url.txt')
if not endpoint.exists():endpoint=Path('.local/live-url.txt')
if endpoint.exists():
    url=endpoint.read_text('utf8').strip()
    assert re.fullmatch('https://[a-z0-9-]+[.](hf[.]space|trycloudflare[.]com)',url)
    source=source.replace("const liveEndpoint=''","const liveEndpoint='"+url+"'")
(out/'demo.js').write_text(source,encoding='utf8')
page=Path('dist/index.html').read_text('utf8').replace('<head>','<head><script defer src="/demo.js"></script>').replace('<div id="root">','<div id="live-status" style="color:#a4e2d1;background:#14252c;padding:8px 5%;font-size:13px;text-align:center">CineVeil · 리뷰 324건 사전 분석 · 실시간 연결 시 입력을 서버로 보내요. 개인정보를 입력하지 마세요.</div><div id="root">')
page=page.replace('<script defer','<script')
(out/'index.html').write_text(page,encoding='utf8')
