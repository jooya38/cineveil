import json,sys,requests
sys.stdout.reconfigure(encoding='utf-8')
url='https://rhdwn1804-cineveil-course-live.hf.space/gradio_api/call/cineveil'
for mid,q,flag in [('tt0088763','Where does Marty McFly live in 1985?',True),('tt0120815','미군이 어디에 상륙했어?',True),('tt0120815','어디에 상륙했어?',False),('tt1375666','누가 나와?',False)]:
    payload=dict(task='ask',id=mid,q=q,spoilers=flag)
    rid=requests.post(url,json={'data':[json.dumps(payload)]},timeout=40).json()['event_id']
    lines=requests.get(url+'/'+rid,timeout=140).text.splitlines()
    r=json.loads(next(x[6:] for x in reversed(lines) if x.startswith('data: ')))[0]
    print(q,r['answer'][:95],r.get('evidence',[''])[-1][:100],flush=True)
    if not flag:assert not r.get('evidence')
    if flag:assert ('Omaha Beach' if mid=='tt0120815' else 'Hill Valley') in r['answer']
