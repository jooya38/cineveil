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
        assert ask('줄거리를 알려줘',False,mid)['answer'].startswith(text)
    for mid,anchor in ending_keys.items():
        assert anchor in str(ask('결말은 어떻게 돼?',True,mid)),mid
from pipeline import verified_passage
assert verified_passage('tt1375666','팽이를왜돌려',connect)
assert not verified_passage('tt1375666','팽이를왜화성에서돌려',connect)
assert not verified_passage('tt6751668','팽이를왜돌려',connect)
from film_answers import PEOPLE
for mid in PEOPLE:
    assert ask('등장인물은 누구야?',mid=mid).get('evidence'),mid
    assert '의뢰' not in ask('스포 없이 줄거리 알려줘',True,mid)['answer']
for q in ('코브와 아서는 무슨 사이야?', '코브랑 아서의 관계는?'):
    assert '동료' in ask(q)['answer']
assert '코브' in ask('그는 무슨 역할이야?',previous='코브는 누구야?')['answer']
assert 'Leonardo' in ask('출연진은 누구야?')['answer']
assert 'Leonardo' not in ask('등장인물은 누구야?')['answer']
assert 'Omaha Beach' in ask('미군이 어디에 상륙했어?',True,'tt0120815')['answer']
assert 'Omaha Beach' not in str(ask('미군이 어디에 상륙했어?',False,'tt0120815'))
assert 'Omaha Beach' not in str(ask('스포 없이 미군이 어디에 상륙했어?',True,'tt0120815'))
assert '148분' in ask('상영 시간은 얼마나 돼?')['answer']
assert '확인' in ask('기우와 코브는 무슨 관계야?')['answer'] or ask('기우와 코브는 무슨 관계야?').get('status')=='unverified'
for question in ('영화의 캐릭터랑 출연진 둘 다 보고 싶어', '등장인물이랑 출연진은 누구야?', '출연진과 등장인물 모두 알려줘',
                 '등장인물, 배우, 장르 알려줘', '캐릭터들하고 배우 명단 좀 알려주실 수 있나요?',
                 '인셉션에 등장하는 인물이랑 출연 배우를 각각 알려줘'):
    combined=ask(question)
    assert '코브' in combined['answer'] and 'Leonardo' in combined['answer'],question
    assert len(set(combined['evidence']))==len(combined['evidence'])
    assert any('actors' in x for x in combined['evidence'])
    assert any('Dom Cobb' in x for x in combined['evidence'])
    assert '의뢰' not in str(combined)
assert '코브' in ask('극 중 주요 인물들이 어떤 멤버로 구성돼 있는지 궁금해')['answer']
assert 'Leonardo' in ask('출연 배우 목록을 쭉 읊어줄 수 있니?')['answer']
assert 'Leonardo' in ask('둘 다 알려줘',previous='누가 나와?')['answer']
assert '의뢰' not in str(ask('스포 없이 줄거리랑 등장인물이랑 배우도 알려줘',True))
assert 'Christopher Nolan' in ask('이거 누가 연출했고 배우로는 누가 나와?')['answer']
for q in ['등장인물과 출연진을 매칭해줘','배우 출연료랑 감독 고향도 알려줘','감독의 배우자는 누구야?']:
    assert not ask(q).get('evidence'),q
partial=ask('등장인물이랑 출연진은 누구야?',mid='tt0120815')
assert partial['status']=='partial' and 'Tom Hanks' in partial['answer'],partial
print('Grounding checks passed')
