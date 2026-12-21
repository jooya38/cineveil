import csv,sys,sqlite3
from pathlib import Path
csv.field_size_limit(5000000)
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'AppData/Local/Temp/cineveil_full.csv'
Path('.local').mkdir(exist_ok=True)
db=sqlite3.connect('.local/catalog.db')
db.executescript('drop table if exists films; create table films(imdb_id text primary key,title text,year text,vote_count text,directors text,genre text,plot text);')
columns='country duration actors release_date awards budget budget_currency box_office box_office_currency box_office_worldwide box_office_worldwide_currency vote_average set_in_period wikipedia_link'.split()
db.execute('drop table if exists facts')
db.execute('create table facts(imdb_id text primary key,'+', '.join(k+' text' for k in columns)+')')
with src.open(encoding='utf-8-sig',newline='') as f:
    rows=csv.DictReader(f)
    db.executemany('insert or ignore into films values(?,?,?,?,?,?,?)',([r[k] for k in ['imdb_id','title','year','vote_count','directors','genre','plot']] for r in rows if r['imdb_id'].startswith('tt') and r['title']))
with src.open(encoding='utf-8-sig',newline='') as f:
    db.executemany('insert or ignore into facts values('+','.join('?' for _ in range(len(columns)+1))+')',
        ([r['imdb_id']]+[r.get(k,'').strip() for k in columns] for r in csv.DictReader(f) if r['imdb_id'].startswith('tt') and r['title']))
db.commit()
print(db.execute("select count(*),sum(plot!='') from films").fetchone())
