from pathlib import Path
from zipfile import ZipFile,is_zipfile
import shutil,json
names=['config.json','tokenizer.json','tokenizer_config.json','model.safetensors']
downloads=Path.home()/'Downloads'
dest=Path('.local/xlmr_spoiler')
dest.mkdir(exist_ok=True,parents=True)
def copy(source):
    for n in names:
        with source(n) as src, (dest/n).open('wb') as dst:
            shutil.copyfileobj(src,dst,1024*1024)
    assert (dest/names[-1]).stat().st_size==1112205008
    print(json.loads((dest/names[0]).read_text('utf8'))['id2label'])
    print('Imported original XLM-R checkpoint')
for path in downloads.glob('*xlmr*'):
    if path.is_dir() and all((path/n).is_file() for n in names):
        copy(lambda n:(path/n).open('rb'))
        break
    if path.suffix=='.zip' and is_zipfile(path):
        with ZipFile(path) as z:
            members={Path(m.filename).name:m for m in z.infolist() if Path(m.filename).name in names}
            if all(n in members for n in names) and members[names[-1]].file_size==1112205008 and sum(m.file_size for m in members.values())<1160000000:
                copy(lambda n:z.open(members[n]))
                break
else:
    raise SystemExit('Place xlmr_spoiler folder or ZIP in Downloads')
