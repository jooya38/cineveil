import requests,time
url='http://127.0.0.1:8767/api/'
def call(q,route='ask',mid='tt1375666',**extra):
    t=time.time()
    res=requests.post(url+route,json=dict(id=mid,q=q,**extra),timeout=180)
    print(res.status_code,round(time.time()-t,1),res.text[:120] if not res.ok else '',flush=True)
    res.raise_for_status()
    return res.json()
if __name__=='__main__':
    rec=call('비슷한 영화 추천')['cards']
    print([c['title'] for c in rec])
    assert len({c['imdb_id'] for c in rec})==3 and not any(c['imdb_id']=='tt1375666' for c in rec)
    assert 'Christopher Nolan' in call('감독은 누구야?')['answer']
    assert '보호 모드' in call('결말은?')['answer']
    print(call('What does Cobb do with the spinning top at the end?',spoilers=True)['answer'][:100])
    for s in call('The acting was excellent. Cobb fled the U.S., leaving his children behind. Cobb spins the top and walks away. 코브는 마지막에 팽이를 돌린다. 음악이 좋았다.', 'analyze')['sentences']:
        print(s['text'][:18],round(s['score'],3),s['boost'],s['hit']['similarity'],s['reason'])
