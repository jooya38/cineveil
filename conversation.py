from korean import title,intro,genre,genres
from retrieval import MEDIA,recommend
import re
endings={
 'tt1375666':'코브는 현실인지 확인하려고 팽이를 돌리지만 결과를 지켜보지 않고 아이들에게 다가가요. 줄거리만으로는 팽이가 멈췄다고 단정할 수 없어요.',
 'tt0086190':'루크는 엔도에서 베이더의 장례를 치른 뒤 친구들과 다시 만나요. 반란군이 승리를 기념할 때 루크는 오비완과 요다, 아나킨의 영혼을 봐요.',
 'tt0076759':'죽음의 별이 파괴되고 레아가 루크와 한에게 훈장을 수여해요.',
 'tt0080684':'루크는 잃은 손을 기계 손으로 대체해요. 랜도와 츄바카는 한을 찾으러 떠나요.',
 'tt0816692':'쿠퍼는 나이가 든 머피와 다시 만나요. 이후 타스와 함께 브랜드를 찾아 떠나죠.',
 'tt6751668':'기우는 돈을 벌어 그 집을 사서 아버지를 구하겠다는 편지를 써요. 그 계획이 실제로 이뤄졌다는 뜻은 아니에요.',
 'tt0848228':'토르는 붙잡힌 로키와 테서랙트를 아스가르드로 데려가요.'}
def reply(req,connect,model,raw):
    q=req['q'].strip()[:300]
    mid=req['id']
    prev=req.get('previous','')[:200]
    with connect() as db:
        row=db.execute('select imdb_id,title,year,directors,genre,vote_count from films where imdb_id=?',(mid,)).fetchone()
    if not row:return {'answer':'선택한 작품의 정보를 찾지 못했어요.'}
    name=title(row)
    src=[row['title']+' · '+mid]
    meta=MEDIA.get(mid,{})
    def say(text,*facts):
        return dict(answer=text,evidence=src+list(facts))
    if re.search('추천|비슷|유사|recommend|similar|다른 작품|다른 영화|더 보여|또 없어',q,re.I):
        cards=recommend(row,q,set(req.get('skip',[])[:60]))
        if not cards:return say('현재 조건에 맞는 다른 작품을 찾지 못했어요. 장르 조건을 바꿔 볼까요?')
        for c in cards:
            c['ko']=title(c)
            c['reason']=' · '.join(genres.get(s,s) for s in c['reason'].split(' / '))
        first=cards[0]
        shared=set(row['genre'].split(', '))&set(first['genre'].split(', '))
        why='감독이 같아서' if row['directors']==first['directors'] and row['directors'] else '장르가 겹쳐서'
        result=say(f"《{name}》와 {why} 《{first['ko']}》부터 추천해요. 아래에서 작품을 고르면 그 영화에 관해 이어서 이야기할 수 있어요.",row['genre'],row['directors'])
        return dict(result,cards=cards)
    if re.search('왜|이유',q) and re.search('추천|비슷',prev):
        return say('두 영화가 공유하는 장르의 비율과 감독이 같은지, 얼마나 많은 사람이 투표했는지를 반영했어요. 개별 작품의 공통점은 추천 카드에 표시했어요.',row['genre'],row['directors'])
    if re.search('결말|반전|죽|범인|정체|스포|마지막|ending|dies|killer',q,re.I):
        if not req.get('spoilers'):return say('지금은 결말을 숨기고 있어요. 사건의 내용까지 궁금하면 위에서 줄거리 검색을 허용해 주세요.')
        if re.search('결말|마지막|ending',q,re.I) and mid in endings:
            with connect() as db:
                plot=db.execute('select plot from films where imdb_id=?',(mid,)).fetchone()[0]
            return dict(say(endings[mid],plot[-650:]),generated=True)
    elif re.search('소개|어떤 영화|무슨 영화|요약|about|premise|줄거리|무슨 내용|스토리|어떤 내용',q,re.I):
        if mid in intro:return say(intro[mid],meta.get('description') or row['title'])
        return say(f"《{name}》는 {row['year']}년에 나온 {genre(row)} 작품이에요. 스포일러 없이 확인할 수 있는 한국어 줄거리 자료는 아직 없어요.",row['genre'])
    else:
        info=[]
        if re.search('감독|direct|누가 만들',q,re.I) and row['directors']:info.append(f"《{name}》의 연출은 {row['directors']} 감독이 맡았어요.")
        if re.search('개봉|연도|년도|몇 년|언제|year|release',q,re.I):info.append(f"영화 데이터에 기록된 개봉 연도는 {row['year']}년이에요.")
        if re.search('장르|genre',q,re.I):info.append(f"《{name}》의 장르는 {genre(row)}로 분류돼요.")
        if re.search('출연|주연|배우|캐스팅|cast|actor',q,re.I):
            info.append('출연진으로 '+', '.join(meta['cast'])+' 등이 있어요.' if meta.get('cast') else '이 작품의 출연진 자료는 찾지 못했어요.')
        if re.search('상영|러닝|몇 분|길이|runtime',q,re.I) and meta.get('runtime'):info.append('상영 시간은 '+meta['runtime'].replace(' min','분')+'이에요.')
        if info:return say(' '.join(info),row['genre'],row['directors'],row['year'],', '.join(meta.get('cast') or []),meta.get('runtime') or '')
    if not req.get('spoilers'):return say('지금 공개된 정보만으로는 그 질문에 답하기 어려워요. 영화 소개나 출연진, 비슷한 작품을 물어봐 주세요.')
    result=raw(req,connect,model)
    if result.get('generated'):
        result['answer']='관련 장면을 찾았지만 한국어로 정확한 답을 확인하기 어려워요. 아래 검색 근거에서 해당 장면의 원문을 볼 수 있어요.'
    return result
