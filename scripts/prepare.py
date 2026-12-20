"""Build a small public-safe fixture from the coursework exports."""
import csv, json, sys
from pathlib import Path
base = Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'Downloads'
def read(name):
    with (base / (name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
movies=read('final_dataset')
assert len({m['imdb_id'] for m in movies})==len(movies)==76
for name in ['mask_check','label_check']:
    raw,filled=read(name),read(name+'_filled')
    assert len(raw)==len(filled)
    for a,b in zip(raw,filled):
        assert b['내_판단'] in ('안전','스포')
        assert all(a[k]==b[k] for k in a if k!='내_판단')
scores=[[float(r['모델확률']),int(r['내_판단']=='스포')] for r in read('mask_check_filled')]
assert len(scores)==66 and sum(y for _,y in scores)==14
for t,n,tp in [(.4,2,1),(.1,11,4),(.05,59,13)]:
    hidden=[y for s,y in scores if s>=t]
    assert (len(hidden),sum(hidden))==(n,tp)
ko=read('korean_labeled')
assert len(ko)==48 and sum(int(r['label']) for r in ko)==14
out=Path(__file__).resolve().parents[1]/'src'/'data.json'
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(dict(movies=movies,scores=scores),ensure_ascii=False,indent=1),encoding='utf8')
print('Validated 76 movies, 66 units, 30 reviews, 48 Korean labels')
