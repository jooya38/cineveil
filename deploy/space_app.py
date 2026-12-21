"""Public Gradio endpoint. Only review inference and film questions are accepted."""
import os,json,re,subprocess,sys
from pathlib import Path
if __name__=="__main__":import spaces
import gradio as gr
import torch
from huggingface_hub import hf_hub_download
from server import process,model,mixed_head,connect,chat,reply
from retrieval import encoder,engine
os.environ['CINEVEIL_THREADS']='2'

def prepare():
    root=Path('.local')
    token=os.environ.pop('CINEVEIL_MODEL_READ',None)
    if not token:raise RuntimeError('Set the private model read secret in Space settings.')
    for filename in ['config.json','tokenizer.json','tokenizer_config.json','model.safetensors','ko/mixed.safetensors','adapted_head.safetensors','ko.json']:
        hf_hub_download(os.environ['CINEVEIL_MODEL_REPO'],filename,token=token,
            local_dir=root/'xlmr_spoiler' if '/' not in filename and filename not in ('ko.json','adapted_head.safetensors') else root)
    base=['config.json','tokenizer.json','tokenizer_config.json','model.safetensors']
    for repo,revision,folder,extra in [
        ('intfloat/multilingual-e5-small','614241f622f53c4eeff9890bdc4f31cfecc418b3','intent',['special_tokens_map.json']),
        ('Qwen/Qwen3-0.6B','c1899de289a04d12100db370d81485cdf75e47ca','qwen',['generation_config.json']),
        ('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2','e8f8c211226b894fcb81acc59f3b34ba3efd5f42','encoder',['special_tokens_map.json'])]:
        for f in base+extra:hf_hub_download(repo,f,revision=revision,local_dir=root/folder,token=False)
    csv=hf_hub_download('NiklasAbraham/MoviePlotEmbeddingsDataset','final_dataset.csv',repo_type='dataset',revision='3300dbea0b3c5891c48eb7c468116c1062ccb8a9',token=False)
    subprocess.run([sys.executable,'scripts/catalog.py',csv],check=True)
    with_device('cuda',lambda: (model('xlmr_spoiler'),mixed_head(),model('qwen'),encoder()))

def with_device(device,fn,*args):
    token=engine.set(device)
    try:
        return fn(*args)
    finally:
        engine.reset(token)

def review_request(gpu,task,d):
    try:
        result=gpu(task,d)
        return dict(result,engine='GPU')
    except Exception as exc:
        reason=type(exc).__name__
        print('GPU unavailable, using CPU:',reason,flush=True)
        result=with_device('cpu',run,task,d)
        return dict(result,engine='CPU',fallback='quota' if 'quota' in reason.lower() else 'unavailable')

def validate(raw):
    if not isinstance(raw,str) or len(raw)>12000:raise ValueError('Invalid request')
    d=json.loads(raw)
    if isinstance(d,dict) and d.get('task')=='search':
        if not isinstance(d.get('q'),str) or not 1<=len(d['q'].strip())<=80:raise ValueError('Invalid title')
        return 'search',dict(q=d['q'].strip())
    if not isinstance(d,dict) or d.get('task') not in ('analyze','ask'):raise ValueError('Invalid task')
    mid=d.get('id')
    if not isinstance(mid,str) or not re.fullmatch('tt[0-9]{7,10}',mid):raise ValueError('Invalid movie')
    if not isinstance(d.get('q'),str) or not 0<len(d['q'].strip())<=2000:raise ValueError('Invalid text')
    skip=d.get('skip',[])
    if not isinstance(skip,list):raise ValueError('Invalid exclusions')
    return d['task'],dict(id=mid,q=d['q'],previous=str(d.get('previous',''))[:200],skip=[x for x in skip[:60] if isinstance(x,str)],spoilers=d.get('spoilers') is True)

def run(task,d):
    if task=='analyze':return process(d)
    return reply(d,connect,model,chat)

def interface(request):
    return gr.Interface(fn=request,inputs=gr.Textbox(label='JSON'),outputs=gr.JSON(),api_name='cineveil',
        title='CineVeil',description='[한국어 서비스 열기](https://cineveil-lab.vercel.app/) · 개인정보를 입력하지 마세요.',flagging_mode='never',analytics_enabled=False)

if __name__=='__main__':
    prepare()
    @spaces.GPU(duration=25)
    def infer(task,d):
        return with_device('cuda',run,task,d)
    from pipeline import scene_request,scene_answer,verified_passage
    @spaces.GPU(duration=12)
    def infer_scene(mid,t):
        return with_device('cuda',scene_answer,mid,t,connect,model)
    def checked_scene(mid,t):
        if not scene_request(mid,t):return
        try:
            return infer_scene(mid,t)
        except Exception as exc:
            print('Scene inference unavailable:',type(exc).__name__,flush=True)
            try:
                return with_device('cpu',scene_answer,mid,t,connect,model)
            except Exception:
                return verified_passage(mid,t,connect)
    def request(raw):
        task,d=validate(raw)
        if task=='search':
            from korean import search
            with connect() as db:return dict(results=search(db,d['q']))
        if task=='ask':return reply(d,connect,model,chat,scene_runner=checked_scene)
        return review_request(infer,task,d)
    app=interface(request)
    app.queue(max_size=8,default_concurrency_limit=1).launch(blocked_paths=[str(Path('.local').resolve())],show_error=False)
