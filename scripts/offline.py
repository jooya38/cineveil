from pathlib import Path
import re
d=Path('dist')
s=(d/'index.html').read_text('utf8')
s=re.sub(r'<script type="module".*?</script>', '',s)
s=re.sub(r'<link rel="stylesheet".*?>',lambda m:'<style>'+next((d/'assets').glob('*.css')).read_text('utf8')+'</style>',s)
js=next((d/'assets').glob('*.js')).read_text('utf8')
(d/'CineVeil.html').write_text(s.replace('</body>','<script type="module">'+js+'</script></body>'),encoding='utf8')
