"""Populate an isolated Space without bundling label data or private model weights."""
import os,sys,subprocess
from pathlib import Path
from huggingface_hub import hf_hub_download
def get(repo,dest,files,token=False):
    for file in files:
        hf_hub_download(repo,file,local_dir='.local/'+dest,token=token)
core=['config.json','tokenizer.json','tokenizer_config.json','model.safetensors']
if sys.argv[1]=='public':
    get('Qwen/Qwen3-0.6B','qwen',core+['generation_config.json'])
    get('intfloat/multilingual-e5-small','intent',core+['special_tokens_map.json'])
    get('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2','encoder',core+['special_tokens_map.json'])
    csv=hf_hub_download('NiklasAbraham/MoviePlotEmbeddingsDataset','final_dataset.csv',repo_type='dataset',revision='3300dbea0b3c5891c48eb7c468116c1062ccb8a9',token=False)
    subprocess.run([sys.executable,'scripts/catalog.py',csv],check=True)
else:
    get(os.environ['CINEVEIL_MODEL_REPO'],'xlmr_spoiler',core,os.environ['CINEVEIL_MODEL_READ'])
    get(os.environ['CINEVEIL_MODEL_REPO'],'',['ko.json','lab.json','prior_metrics.json','prior_head.safetensors','reviews.json'],os.environ['CINEVEIL_MODEL_READ'])
    if os.getenv('CINEVEIL_USE_HEAD')=='1':
        get(os.environ['CINEVEIL_MODEL_REPO'],'',['adapted_head.safetensors'],os.environ['CINEVEIL_MODEL_READ'])
