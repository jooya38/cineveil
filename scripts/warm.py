import requests,json
from pathlib import Path
url='http://127.0.0.1:8767/api/'
out=Path('.local/demo')
out.mkdir(exist_ok=True)
def get(name,path):
    res=requests.get(url+path,timeout=140)
    res.raise_for_status()
    v=res.json()
    (out/(name+'.json')).write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
    return v
info=get('info','info')
print(len(info['titles']),len(info['counts']),flush=True)
get('lab','lab')
for i in range(3):
    for mid in ['tt1375666','tt0086190','tt0816692','tt0848228','tt0076759','tt0468569','tt0111161','tt0103064']:
        if info['counts'].get(mid,0)>i:
            a=get(mid+'-'+str(i),'reviews?id='+mid+'&i='+str(i))
            print(mid,i,len(a),sum(r['score']+r['boost']>=.4 for r in a),flush=True)
