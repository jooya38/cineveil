"""Provision only a free ZeroGPU Space. Never send write credentials to runtime."""
import sys,json
from pathlib import Path
sys.path.insert(0,'.runtime')
from huggingface_hub import HfApi,SpaceHardware,CommitOperationAdd,get_token
from huggingface_hub.errors import RepositoryNotFoundError
api=HfApi()
if not get_token():raise SystemExit('Sign in locally with CineVeil-login.cmd')
owner=api.whoami()['name']
repo=owner+'/cineveil-course-weights'
space=owner+'/cineveil-course-live'
state=Path('.local/zero-state.json')
def upload(target,kind,files):
    ops=[CommitOperationAdd(path_in_repo=k,path_or_fileobj=str(v)) for k,v in files.items()]
    api.create_commit(repo_id=target,repo_type=kind,operations=ops,commit_message='Deploy CineVeil course inference')
if '--status' in sys.argv:
    info=api.space_info(space)
    print(info.host,info.runtime.stage,info.runtime.hardware)
    sys.exit()
if not state.exists():
    for target,kind in [(space,'space'),(repo,'model')]:
        try:api.repo_info(target,repo_type=kind)
        except RepositoryNotFoundError:continue
        raise SystemExit('Existing repository, choose another name: '+target)
    api.create_repo(space,repo_type='space',space_sdk='gradio',space_hardware=SpaceHardware.ZERO_A10G,
                    space_variables=[dict(key='CINEVEIL_MODEL_REPO',value=repo)])
    state.write_text(json.dumps([repo,space]))
if json.loads(state.read_text())!=[repo,space]:raise SystemExit('Account mismatch')
if '--code' not in sys.argv:
    api.create_repo(repo,private=True,exist_ok=True)
    if not api.model_info(repo).private:raise SystemExit('Private repository required')
    files={x:Path('.local/xlmr_spoiler')/x for x in ('config.json','model.safetensors','tokenizer.json','tokenizer_config.json')}
    files.update({x:Path('.local')/x for x in ('ko/mixed.safetensors','adapted_head.safetensors','ko.json')})
    upload(repo,'model',files)
print('Private model:',repo)
if '--code' not in sys.argv:
    raise SystemExit('Set CINEVEIL_MODEL_READ to a fine-grained read token for this model only at https://huggingface.co/spaces/'+space+'/settings then rerun with --code')
files={f:f for f in ['server.py','pipeline.py','retrieval.py','conversation.py','film_answers.py','question_plan.py','intent_index.py','korean.py','scripts/catalog.py','src/media.json','src/data.json']}
files.update({'app.py':'deploy/space_app.py','requirements.txt':'deploy/zero-requirements.txt','README.md':'deploy/ZERO.md'})
upload(space,'space',files)
print('Check build at https://huggingface.co/spaces/'+space)
