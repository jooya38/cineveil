from pathlib import Path
import re
d=Path('dist')
s=(d/'index.html').read_text('utf8')
s=re.sub(r'<script type="module".*?</script>', '',s)
s=re.sub(r'<link rel="stylesheet".*?>',lambda m:'<style>'+next((d/'assets').glob('*.css')).read_text('utf8')+'</style>',s)
js=next((d/'assets').glob('*.js')).read_text('utf8')
preview=Path('.local/demo/public.json')
if preview.exists():
    import base64
    encoded=base64.b64encode(preview.read_bytes()).decode('ascii')
    adapter=Path('deploy/demo.js').read_text('utf8').replace("original('/sample.json').then(r=>r.json())","Promise.resolve(JSON.parse(new TextDecoder().decode(Uint8Array.from(atob('"+encoded+"'),c=>c.charCodeAt(0)))))")
    s=s.replace('<div id="root">','<script>window.cineDemo=true;'+adapter+'</script><div style="padding:10px;color:white;text-align:center">저장된 모델 결과 시연 · 리뷰 검사는 인셉션 예문 3개만 지원</div><div id="root">')
(d/'CineVeil.html').write_text(s.replace('</body>','<script type="module">'+js+'</script></body>'),encoding='utf8')
