"""Import exported decisions after matching stable IDs and original text."""
from pathlib import Path
import json,sys,csv
root=Path('.local/ko' if '--ko' in sys.argv else '.local')
rows={x['id']:x for x in json.loads((root/'queue.json').read_text('utf8'))}
dest=root/'decisions.json'
records=json.loads(dest.read_text('utf8')) if dest.exists() else {}
with Path(sys.argv[1]).open(encoding='utf-8-sig',newline='') as f:
    items=list(csv.DictReader(f))
if len(items)!=len(rows) or {r['id'] for r in items}!=set(rows):
    raise ValueError('IDs do not match this annotation batch')
for r in items:
    k=r['id']
    if r['movie']!=rows[k]['movie'] or r['text'] not in (rows[k]['text'],"'"+rows[k]['text']):
        raise ValueError('Changed source row '+k)
    if not r['label']:continue
    if r['label'] not in ('스포','안전','애매'):raise ValueError('Unknown label')
    if k in records and records[k]['label']!=r['label']:raise ValueError('Conflicting label '+k)
    records[k]={a:r[a] for a in ('id','label','note','type')}
if not records:raise ValueError('No saved labels')
temp=dest.with_suffix('.import')
temp.write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
temp.replace(dest)
print('Verified',len(records),'labels. Restart annotation server before editing.')
