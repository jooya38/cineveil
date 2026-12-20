import sys,getpass
sys.path.insert(0,'.runtime')
from huggingface_hub import login
if not sys.stdin.isatty():
    raise SystemExit('Use an interactive terminal.')
login(token=getpass.getpass('Paste your Hugging Face token here (hidden), then press Enter: '),add_to_git_credential=False)
print('Connected. Return to CineVeil.')
