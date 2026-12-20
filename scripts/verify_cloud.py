"""Switch production build input only after genuine remote inference."""
from pathlib import Path
import json,re,subprocess,sys
sys.path.insert(0,'.runtime')
from huggingface_hub import HfApi
repo,space=json.loads(Path('.local/zero-state.json').read_text())
info=HfApi().space_info(space)
url=info.host or ''
if not url.startswith('https://'):url='https://'+url
if not re.fullmatch(r'https://[a-z0-9-]+\.hf\.space',url):raise SystemExit('Missing Space host')
if info.runtime.stage!='RUNNING':raise SystemExit(str(info.runtime.stage))
adapter=Path('deploy/demo.js').read_text('utf8').split('function liveStatus')[0].replace("const liveEndpoint=''","const liveEndpoint='"+url+"'")
test=Path('scripts/zero_check.js').read_text('utf8')
subprocess.run(['node','-'],input=(adapter+test).encode(),check=True,timeout=360)
Path('.local/cloud-url.txt').write_text(url,encoding='utf8')
print('Cloud backend verified',url)
