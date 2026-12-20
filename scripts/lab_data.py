import csv,json
from pathlib import Path
d=Path.home()/'Downloads'
rows=list(csv.DictReader((d/'mask_check_filled.csv').open(encoding='utf-8-sig')))
assert len(rows)==66
assert [[float(x['모델확률']),int(x['내_판단']=='스포')] for x in rows]==json.loads(Path('src/data.json').read_text('utf8'))['scores']
Path('.local/lab.json').write_text(json.dumps([dict(text=x['문장'],group=x['리뷰']) for x in rows],ensure_ascii=False),encoding='utf8')
