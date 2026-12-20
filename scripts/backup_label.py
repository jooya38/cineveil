from pathlib import Path
import json
root=Path('.local')
q=json.loads((root/'queue.json').read_text('utf8'))
d=root/'decisions.json'
rows=[{k:r[k] for k in ('id','text','before','after','movie')} for r in q]
data=json.dumps(dict(rows=rows,labels=json.loads(d.read_text('utf8')) if d.exists() else {})).replace('<','\\u003c')
s=Path('label.html').read_text('utf8').replace('<script type="module">','<script>window.localQueue='+data+'</script><script type="module">')
(root/'CineVeil-60.html').write_text(s,encoding='utf8')
