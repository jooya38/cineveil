import requests, json, concurrent.futures
from pathlib import Path
def lookup(m):
    i=m['imdb_id']
    try:
        r=requests.get('https://v3-cinemeta.strem.io/meta/movie/'+i+'.json',timeout=10).json()['meta']
        return i,{k:r.get(k) for k in ['poster','background','director','genres','runtime','cast','description']}
    except Exception:
        return i,None
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    data={i:m for i,m in pool.map(lookup,json.loads(Path('src/data.json').read_text('utf8'))['movies']) if m}
print(len(data),data.get('tt1375666'))
Path('src/media.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
