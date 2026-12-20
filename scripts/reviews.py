import json,zipfile,re,sqlite3
from collections import defaultdict
from pathlib import Path
pool=defaultdict(list)
with zipfile.ZipFile('.local/imdb.zip').open('IMDB_reviews.json') as f:
    for line in f:
        mid=line.split(b'"movie_id": "',1)[-1][:9].decode('ascii','ignore')
        if len(pool[mid])>=6:continue
        row=json.loads(line)
        if row['movie_id']!=mid:continue
        text=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',row['review_text'])).strip()
        if not 180<=len(text)<=1050 or re.search(r'http|www\.|@',text):continue
        parts=re.split(r'(?<=[.!?])\s+(?=[A-Z"])',text)
        if not 3<=len(parts)<=12:continue
        group=bool(row['is_spoiler'])
        if sum(x[0]==group for x in pool[mid])>=3:continue
        pool[mid].append((group,parts))
data={mid:[p for _,p in sorted(v,key=lambda x:-x[0])] for mid,v in pool.items() if v}
Path('.local/reviews.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
print(len(data),sum(map(len,data.values())))
