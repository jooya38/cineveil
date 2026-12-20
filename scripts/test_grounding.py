import sys
sys.path.insert(0,'.')
from server import connect,model
from conversation import reply,ending_keys,premises
from retrieval import director_ids,recommend
from unittest.mock import patch
def ask(q,spoilers=False,mid='tt1375666',previous=''):
    return reply(dict(id=mid,q=q,spoilers=spoilers,previous=previous),connect,model,None)
for q in ['다른 감독의 비슷한 영화는?','다른 감독의 비슷한 영화를 찾아줘','감독이 다른 영화 추천','같은 감독 말고 비슷한 영화 추천','감독은 다른 영화 추천','더 보여줘']:
    r=ask(q,previous='다른 감독의 비슷한 영화는?')
    assert r.get('cards'),(q,r)
    assert all(c['directors'] and 'Christopher Nolan' not in c['directors'] for c in r['cards'])
assert all('Christopher Nolan' in c['directors'] for c in ask('감독의 다른 작품 추천해줘')['cards'])
with patch('retrieval.catalog',return_value=[(dict(imdb_id=str(i),directors=d,genre='action',vote_count=15),{'action'}) for i,d in enumerate(['A, B','B','C',''])]):
    assert [x['directors'] for x in recommend(dict(imdb_id='x',directors='A, B',genre='action'),'다른 감독의 비슷한 영화는?',set())]==['C']
for flag in (False,True):
    for q in ['코브가 달에 가서 만난 외계인의 이름은?','감독의 생일은 언제야?','마지막에 코브의 강아지가 죽어?','감독의 출생지는?','코브가 대통령이 되는 결말을 알려줘','9999년에 개봉한 영화 추천','없는 배우의 출연료는 얼마야?','감독 영화 추천 말고 촬영지 알려줘']:
        x=ask(q,flag)
        assert x.get('status')=='unverified' and not x.get('evidence'),(q,x)
assert 'Christopher Nolan' in ask('감독과 장르를 함께 알려줘')['answer']
assert '의뢰' not in str(ask('줄거리를 알려줘'))
assert '의뢰' not in str(ask('스포 없이 줄거리를 알려줘',True))
assert '의뢰' in ask('줄거리를 알려줘',True)['answer']
assert 'evidence' not in ask('결말은 어떻게 돼?')
assert 'evidence' not in ask('줄거리를 알려줘',False,'tt0816711')
with connect() as db:
    for mid,(anchor,text) in premises.items():
        assert anchor in db.execute('select plot from films where imdb_id=?',(mid,)).fetchone()[0]
        assert ask('줄거리를 알려줘',False,mid)['answer']==text
    for mid,anchor in ending_keys.items():
        assert anchor in str(ask('결말은 어떻게 돼?',True,mid)),mid
from pipeline import verified_passage
assert verified_passage('tt1375666','팽이를왜돌려',connect)
assert not verified_passage('tt1375666','팽이를왜화성에서돌려',connect)
assert not verified_passage('tt6751668','팽이를왜돌려',connect)
print('Grounding checks passed')
