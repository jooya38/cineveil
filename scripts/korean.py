from pathlib import Path
import gzip,sqlite3,json,re
db=sqlite3.connect('.local/catalog.db')
ids={r[0] for r in db.execute('select imdb_id from films')}
ko={}
with gzip.open('.local/aka.gz') as f:
    for line in f:
        if b'\tKR\t' not in line and b'\tko\t' not in line:continue
        a=line.decode().split('\t')
        if a[0] in ids and re.search('[가-힣]',a[2]):ko.setdefault(a[0],[]).append(a[2])
print(len(ko))
Path('.local/ko.json').write_text(json.dumps(ko,ensure_ascii=False),encoding='utf8')
