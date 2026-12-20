from pathlib import Path
import shutil,gzip
out=Path('.local/public')
out.mkdir(exist_ok=True)
assets=Path('dist/assets')
(out/'assets').mkdir(exist_ok=True)
for file in assets.iterdir():shutil.copyfile(file,out/'assets'/file.name)
source=Path('deploy/demo.js').read_text('utf8').replace("original('/sample.json').then(r=>r.json())","original('/sample.dat').then(r=>new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json())")
(out/'sample.dat').write_bytes(gzip.compress(Path('.local/demo/public.json').read_bytes()))
(out/'demo.js').write_text(source,encoding='utf8')
page=Path('dist/index.html').read_text('utf8').replace('<head>','<head><script defer src="/demo.js"></script>').replace('<div id="root">','<div style="color:#a4e2d1;background:#14252c;padding:8px 5%;font-size:13px;text-align:center">공개 시연 · 실제 모델로 미리 분석한 영화 10편의 한국어 리뷰 300건과 영어 리뷰 24건과 인셉션 예문 3개를 제공합니다. 자유 입력 추론은 로컬 앱에서만 지원합니다.</div><div id="root">')
page=page.replace('<script defer','<script')
(out/'index.html').write_text(page,encoding='utf8')
