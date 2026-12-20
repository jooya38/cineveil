"""Local Gradio transport and real CPU inference test; no HF credentials required."""
from pathlib import Path
import os,sys,json,subprocess
os.environ.update(GRADIO_ANALYTICS_ENABLED='False',CINEVEIL_THREADS='2',HF_HUB_OFFLINE='1')
sys.path[:0]=['.','.runtime','.local/gradio-test']
from deploy.space_app import interface,run,validate
app=interface(lambda raw:run(*validate(raw)))
try:
    app.queue().launch(server_name='127.0.0.1',server_port=8793,prevent_thread_lock=True,quiet=True)
    adapter=Path('deploy/demo.js').read_text('utf8').split('function liveStatus')[0].replace("const liveEndpoint=''","const liveEndpoint='http://127.0.0.1:8793'")
    js=adapter+Path('scripts/zero_check.js').read_text('utf8')
    subprocess.run(['node','-'],input=js.encode(),check=True,timeout=200)
finally:
    app.close()
