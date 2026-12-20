import csv,sys,sqlite3
from pathlib import Path
csv.field_size_limit(5000000)
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'AppData/Local/Temp/cineveil_full.csv'
Path('.local').mkdir(exist_ok=True)
db=sqlite3.connect('.local/catalog.db')
db.executescript('drop table if exists films; create table films(imdb_id text primary key,title text,year text,vote_count text,directors text,genre text,plot text);')
with src.open(encoding='utf-8-sig',newline='') as f:
    rows=csv.DictReader(f)
    db.executemany('insert or ignore into films values(?,?,?,?,?,?,?)',([r[k] for k in ['imdb_id','title','year','vote_count','directors','genre','plot']] for r in rows if r['imdb_id'].startswith('tt') and r['title']))
db.commit()
print(db.execute("select count(*),sum(plot!='') from films").fetchone())
