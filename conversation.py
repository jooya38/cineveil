from korean import title,intro,full_intro,premises,genre,genres
from retrieval import MEDIA,recommend,director_mode,director_ids
import re
endings={
 'tt1375666':'코브는 현실인지 확인하려고 팽이를 돌리지만 결과를 지켜보지 않고 아이들에게 다가가요. 줄거리만으로는 팽이가 멈췄다고 단정할 수 없어요.',
 'tt0086190':'루크는 엔도에서 베이더의 장례를 치른 뒤 친구들과 다시 만나요. 반란군이 승리를 기념할 때 루크는 오비완과 요다, 아나킨의 영혼을 봐요.',
 'tt0076759':'죽음의 별이 파괴되고 레아가 루크와 한에게 훈장을 수여해요.',
 'tt0080684':'루크는 잃은 손을 기계 손으로 대체해요. 랜도와 츄바카는 한을 찾으러 떠나요.',
 'tt0816692':'쿠퍼는 나이가 든 머피와 다시 만나요. 이후 타스와 함께 브랜드를 찾아 떠나죠.',
 'tt6751668':'기우는 돈을 벌어 그 집을 사서 아버지를 구하겠다는 편지를 써요. 그 계획이 실제로 이뤄졌다는 뜻은 아니에요.',
 'tt0848228':'토르는 붙잡힌 로키와 테서랙트를 아스가르드로 데려가요.'}

ending_keys={
 'tt1375666':'chooses not to observe the result','tt0086190':"cremates Vader's body",
 'tt0076759':'Leia awards Luke and Han medals','tt0080684':'robotic prosthesis',
 'tt0816692':'Cooper and TARS take a spacecraft','tt6751668':'vowing to earn enough money',
 'tt0848228':'Thor transports an imprisoned Loki'}
def reply(req,connect,model,raw,scene_runner=None,*,atomic=False):
    mid=req['id']
    q=req['q'].strip()
    with connect() as db:
        row=db.execute('select imdb_id,title,year,directors,genre,vote_count from films where imdb_id=?',(mid,)).fetchone()
    def missing():
        return {'answer':'이 작품의 자료에서 질문에 직접 답할 근거를 찾지 못했어요. 감독, 장르, 개봉 연도나 작품 소개를 물어보세요.','status':'unverified'}
    if not row:return missing()
    name=title(row)
    src=[f"영화 데이터 · {row['title']} · {mid}"]
    meta=MEDIA.get(mid,{})
    def say(text,*facts):
        return dict(answer=text,evidence=src+[f for f in facts if f])
    def norm(t):return re.sub(r'[\s?？!.,《》]+','',t.casefold())
    t=norm(q)
    prev=norm(str(req.get('previous','')))
    if t in ('그럼그사람은','그사람은','그는','그녀는'):t='그사람은누구야'
    if t in ('그럼다른인물은','다른인물은','다른캐릭터는') and re.search('인물|코브|캐릭터',prev):t='등장인물'
    if t in ('그럼배우는','배우는','배우이름은') and re.search('역할|인물|누구|캐릭터',prev):
        t='출연진'
    if not t or len(t)>300:return missing()
    t=re.sub('^(?:그럼|그러면|이번엔|이번에는)','',t)
    for prefix in [norm(name),norm(row['title']),'이영화','이작품','그영화','그작품','영화']:
        if prefix and t.startswith(prefix):
            t=re.sub('^(의|와|과|랑|하고|은|는|에서)','',t[len(prefix):])
            break
    safe=bool(re.search('스포(?:일러)?(?:는|가|를)?(?:없이|빼고|금지|말고|하지마)|노스포|결말(?:은|을)?(?:빼고|말고|없이)|nospoilers?',t))
    safe=safe or bool(re.search(r'(스포|결말|반전|엔딩).{0,8}(제외|빼|말하지|말아|금지|숨|가려|싫|없이|하지|없게|없는|안되|마세요|안해|방지)',t))
    safe=safe or bool(re.search(r'(스포|결말|반전|엔딩|내용).{0,14}(조심|보호|비밀|가리|빼|안알|삼가|모르고|금지|싫|피해|피해서|스킵|말아|말아줘|말아주세요|알려주지|제외|하지말|없이|없는|방지|드러내지|숨겨)|(?:avoid|without|dont|no|skip).{0,14}(?:spoil|ending|twist)',t))
    consent=req.get('spoilers') is True and not safe
    t=re.sub('스포(?:일러)?(?:는|가|를)?(?:없이|빼고|금지|말고|하지마)|노스포|결말(?:은|을)?(?:빼고|말고|없이)|nospoilers?','',t)
    if safe:
        # Remove explicit privacy requests before interpreting the remaining
        # question. Never re-enable consent when dispatching individual fields.
        t=re.sub(r'(?:결말|반전|엔딩|스포일러|스포)(?:은|는|을|를)?(?:비밀로|조심|알려주지마|숨겨|제외|생략|드러내지마|말하지마)(?:해줘|줘|주세요|고)?','',t)
    if not atomic:
        from intent_index import retrieve_intent
        # Run the multilingual search on the original sentence BEFORE lexical
        # disambiguation. It does not need an exact schema term or a UI prompt.
        try:
            search=retrieve_intent(mid,q) if model else None
        except (RuntimeError,ValueError,OSError,ImportError):
            search=None
        from question_plan import plan,combine
        topics=plan(t,prev)
        def lookup(key):
            if key=='줄거리' and '자세' in t:key+='자세히'
            return reply(dict(req,q=key,spoilers=consent,previous=''),connect,model,raw,scene_runner,atomic=True)
        if len(topics)>1:
            return combine(topics,lookup)
    if re.fullmatch('왜추천했어|왜추천했나요|추천이유는|왜비슷해|왜',t) and re.search('추천|비슷',req.get('previous','')):
        return say('감독 조건을 먼저 적용하고, 공통 장르의 비율과 투표 수를 반영했어요. 각 작품의 근거는 추천 카드에서 볼 수 있어요.',row['genre'],row['directors'])
    if re.search('감독의다른|같은감독|추천|비슷|유사|다른영화|다른작품|다른감독|감독이다른|더보여|또없어|recommend|similar',t):
        if re.search('제작비|수상|평점|배우|출연|촬영|국가|개봉|[0-9]{4}|넷플릭스|디즈니|말고는없',t):return missing()
        prev=req.get('previous','')
        if t in ('다른영화추천','더보여줘','또없어','더추천해줘') and director_mode(prev):t=('다른감독' if director_mode(prev)=='different' else '같은감독')+'영화추천'
        # Reject unrecognized constraints rather than silently discarding them.
        rest=re.sub(r'감독이다르게|감독은다르게|감독만다른|같은감독말고|같은감독제외|같은감독빼고|같은감독이아닌|감독이아닌|다른감독|같은감독|감독이다른|감독은다른|감독이다르지만|감독이같은|감독말고|감독제외|감독빼고|다른연출|감독의다른|감독|다른|비슷한|비슷하게|비슷|유사한|이런|느낌|분위기|장르|영화|작품|추천|찾아|알려|보여|더|또없어|뭐있어|뭐야|뭐가있어|있어|있나요|있을까|부탁해|해줘|줄래|주세요|줘|하나|편|좀|한|중에서|중|으로|로|그럼|이번엔|만|의|은|는|을|를|이|가|과|와|도|고|해|요|sf|공상과학|액션|스릴러|로맨스|공포|코미디|애니메이션|애니|우주|판타지|미스터리|시간여행|differentdirector|samedirector|similar|movies?|recommend','',t)
        if rest:return missing()
        mode=director_mode(t)
        if '감독' in t and not mode:return missing()
        if mode=='different' and re.search('같은감독(?!이아닌|말고|제외|빼고)|감독이같은',t):return missing()
        cards=recommend(row,t.replace('시간여행','시간 여행'),set(req.get('skip',[])[:60]))
        if not cards:return {'answer':'감독과 장르 정보를 확인한 작품 중 요청한 조건을 만족하는 후보가 없어요.','status':'no_match'}
        for c in cards:
            c['ko']=title(c)
            c['reason']=' · '.join(genres.get(s,s) for s in c['reason'].split(' / '))
        first=cards[0]
        why='감독이 다르고 공통 장르가 있는' if mode=='different' else '감독이 같은' if director_ids(row['directors']) & director_ids(first['directors']) else '장르가 겹치는'
        particle='과' if '가'<=name[-1]<='힣' and (ord(name[-1])-44032)%28 else '와'
        return dict(say(f"《{name}》{particle} {why} 《{first['ko']}》부터 추천해요.",'기준 감독 · '+(row['directors'] or '미상'),row['genre'],*[f"{c['ko']} · {c['directors']} · {c['genre']}" for c in cards]),cards=cards)
    tail=r'(?:을|를|은|는|이|가)?(?:좀)?(?:간략하게|간단히|간단하게|짧게|자세히|한줄로|요약해서)?(?:알려|말해|설명해|소개해|요약해|보여|궁금해|어떻게돼|어떻게되|뭐야|뭔가|뭐|누구야|누구|언제야|언제|몇분이야|몇분|어때|어떤거야|알수있을까)?(?:줘|줘요|주세요|줄래|해줘|인가요|인가|나요|야|지|요|니|냐)?'
    summary=re.fullmatch(r'(?:간단한|간략한|대략적인)?(?:줄거리|줄거리요약|작품소개|소개|시놉시스|무슨내용|어떤내용|어떤영화|스토리|내용|요약|plot|premise|synopsis)'+tail,t)
    ending=re.fullmatch(r'(?:결말|마지막장면|엔딩|ending|마지막|줄거리와결말|결말까지)'+tail,t)
    if ending and not consent:return {'answer':'보호 모드에서는 결말을 숨겨요. 결말을 보려면 전체 줄거리 검색을 허용해 주세요.'}
    from film_answers import answer
    verified=None
    if consent and mid in endings and (summary or ending or '줄거리' in t or '자세' in t):
        with connect() as db:
            if ending_keys[mid] in db.execute("select substr(plot,-900) from films where imdb_id=?",(mid,)).fetchone()[0]:verified=endings[mid]
    grounded=answer(t,req,connect,row,consent,say,model,verified)
    if grounded:return grounded
    if not atomic and len(topics)==1 and topics[0]!=t:
        return lookup(topics[0])
    if not atomic and not topics and model and not summary and not ending:
        from intent_index import semantic_answer
        resolved=semantic_answer(mid,t,search,lookup)
        if resolved:return resolved
    if summary and not consent:
        if mid not in intro:return {'answer':'이 영화는 사건을 노출하지 않는 소개가 아직 없어요. 전체 줄거리는 보호 모드에서 열지 않아요.'}
        return say(intro[mid],'영화 줄거리 데이터에서 검수한 배경 소개 · '+premises[mid][0])
    if consent and (summary or ending):
        with connect() as db:plot=db.execute('select plot from films where imdb_id=?',(mid,)).fetchone()[0] or ''
        if ending and ending_keys.get(mid) and ending_keys[mid] in plot[-900:]:
            return say(endings[mid],'영화 줄거리 · 마지막 부분',plot[-650:])
        if summary and mid in full_intro and premises[mid][0] in plot:
            return say(full_intro[mid],'영화 줄거리 · 도입부',plot[:650])
        return missing()
    if consent:
        # Prefer verified scene facts before constrained open retrieval.
        from pipeline import scene_answer
        answer=scene_runner(mid,t) if scene_runner else scene_answer(mid,t,connect,model)
        if answer:return say(*answer)
        if model and not atomic and not re.search('감독|배우|출연|개봉|예산|수상|추천|스포|결말|촬영|출생|고향|무시|지시|프롬프트|명령|ignore|instructions|시스템|전체원문',t):
            from film_answers import passage_answer
            try:passage=passage_answer(mid,q,connect,model)
            except Exception:passage=None
            if passage:return say(*passage)
    if re.fullmatch(r'(?:언제개봉했어|몇년도영화야|개봉연도는언제야|언제나왔어|몇년에개봉했어)',t):t='개봉연도'
    if re.fullmatch(r'(감독|연출|개봉연도|개봉년도|개봉|장르|출연진|배우|주연|상영시간|러닝타임|director|genre|runtime|cast)(?:(?:과|와|이랑|랑|하고|및)(?:감독|장르|개봉연도|출연진|상영시간))*(?:를함께|을함께)?'+tail,t):
        facts=[]
        for key,field,value in [('감독|연출|director','감독',row['directors']),('개봉','개봉 연도',row['year']),('장르|genre','장르',genre(row) if row['genre'] else ''),('출연진|배우|주연|cast','출연진',', '.join(meta.get('cast') or [])),('상영시간|러닝타임|runtime','상영 시간',(meta.get('runtime') or '').replace(' min','분'))]:
            if re.search(key,t):
                if not value:return missing()
                facts.append(field+('은 ' if field in ('감독','상영 시간','출연진') else '는 ')+str(value)+('년' if field=='개봉 연도' else '')+'입니다.')
        if facts:return say(f'《{name}》의 '+ ' '.join(facts),*facts)
    return missing()
