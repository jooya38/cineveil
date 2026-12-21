"""Resolve coordinated requests into independently grounded film questions."""
import re

# Bind topic expressions to data sources, not to canned answers.
TOPICS = {
    '등장인물': r'등장(?:하는)?인물들?|등장캐릭터들?|캐릭터들?|인물들?|극중인물|누가등장|어떤인물이등장',
    '출연진': r'출연배우들?|배우진|연기자들?|출연진들?|배우들?|캐스팅|누가출연|출연한사람들?|누가연기',
    '주연배우': r'주연배우들?|주연진|주연',
    '감독': r'연출자|연출|감독님?|메가폰을잡은사람|메가폰을잡았',
    '줄거리': r'줄거리요약|작품소개|줄거리|시놉시스|스토리|무슨내용|어떤내용|내용|어떤이야기|어떤영화',
    '결말': r'결말|엔딩|마지막장면',
    '상영시간': r'러닝타임|런닝타임|상영시간|재생시간|몇분짜리|얼마나길',
    '개봉일': r'개봉일자?|개봉날짜|언제개봉|언제나왔',
    '개봉연도': r'개봉연도|개봉년도|몇년에개봉|개봉시기',
    '제작국가': r'제작국가?|제작나라|어느나라(?:영화)?',
    '장르': r'장르|어떤종류',
    '평점': r'관객평점|평점|별점|평가점수',
    '투표수': r'투표수|평가수',
    '제작비': r'제작비용?|예산|제작예산',
    '전세계흥행수익': r'전세계흥행수익|세계흥행수익',
    '흥행수익': r'흥행수익|흥행성적|박스오피스|매출',
    '수상내역': r'수상내역|수상기록|수상|받은상',
    '시대배경': r'시대배경|배경시대',
}
# Attach particles and predicates to a topic only when all other words are
# understood. Never discard a modifier such as "감독의 고향" or "배우 출연료".
_WORDS = """
그리고 그리구 그럼 그러면 이번엔 또 혹시 이거 이영화 이작품 영화 속 나오는 나왔던 출연한 등장하는 주요 주된 대표적인 주요한 극중
어떤 멤버 멤버들 구성돼 구성되어 구성된 구성이 리스트로 구성인지 포함된 포함돼 있는 알고싶어 알수있을지 궁금한데요 있는지 알려주면 쭉
쫙 전부 나열해 나열 부탁드려요 읊어 짚어 알려주실래요 보여줄수있어 보기쉽게 보기좋게 소개좀 한눈에볼수있게 정리좀 해줄수있어 줄수있니
줄수있나요 줄수있을까 줄수있어 해줄래요 볼수있어 듣고싶어 구성돼있어 알려주겠어 각각 간략히 간단히 간단하게 짧게 대략 대충 상세히
자세히 한꺼번에 한눈에 한줄로 한줄 함께 같이 둘다 모두 다 한번에 한 번 정리해서 포함해서 알려 알려주고 알려줘 알려줄래
알려주실수있나요 알려줄수있어 알려줄수있을까 알수있어 알수있나요 알수있을까 알수있을까요 알려줄수있니 알려주세요 말해 설명 설명해 소개
소개해 요약 요약해 정리 정리해 보여 궁금 궁금한데 궁금해 궁금합니다 부탁해 부탁드립니다 좀 줘 줘요 주세요 해줘 해주세요 뭔지
무엇인지 뭐야 뭔가요 뭐 누구 누구야 누구지 누구인가요 누구인지 누군지 누군가요 누구세요 누구예요 누굴까 누가 나와 나오는지 나왔어
나오나요 출연했어 했어 했고 맡았어 맡았는지 맡았나요 했나요 있어 있나요 이름 이름들 목록 명단 리스트 얼마 얼마야 몇분 몇점 몇분이야
몇점이야 어느정도야 얼마나돼 어떻게돼 어떻게되나요 어떻게되는지 인지 인가요 야 이야 이고 이며 이랑 랑 하고 과 와 및 에 은요 는요
나와요 해줄래 알려주실래 알려주실수있어 정보 쫌 가르쳐줘 궁금한 출연하는 나올까 이영화에 나왔는지 나오는거야 등장해 등장하나요
누가있는지 누군가 등장해요 좀더 나와있어 알려주면좋겠어 알려주실수있을까요 부탁할게 에대해서 에대해 은 는 이 가 을 를 의 에서 로는
으로 로 도 까지 만 들 고 요 해 부탁 드려요 줄래 한데 인데 에요 예요 ? / · & + 보고싶어 보고싶은데 궁금해요 이작품에
얘기해 얘기해줄래 얘기해줬으면좋겠어 소개해줄수있나요 캐스팅된 누구누구 줄수있을까요 와함께 정리해줄래 알려줄래요
""".split()
_FILLER = re.compile('|'.join(map(re.escape,sorted(set(_WORDS),key=len,reverse=True))))
_TOKENS = [(topic,re.compile(pattern)) for topic,pattern in TOPICS.items()]

def plan(text, previous=''):
    """Preserve order, including lists whose commas disappeared in normalization."""
    text=re.sub(r'[\s,，·/]+','',text)
    if text in ('둘다','둘다알려줘','둘다궁금해','둘다보여줘','둘다요','둘다알려주세요'):
        if previous in ('누가나와','누가나오나요','누가나오는데','이영화누가나와','이작품누가나와'):
            return ['등장인물','출연진']
    if re.search('추천|비슷|관계|사이|누가맡|각각누가|연기했|맡은배우|배역|연기한|역할|매칭|매치|말고|빼고|제외|아닌|않|싫|말아|금지|하지마|말하지|숨겨|외에|출연료|주인공역',text):
        return []
    if re.search(r'(인물|캐릭터|주인공)(?:의|별|마다|을|를)(?:출연진|배우|연기자)',text):
        return []
    # Longest match at each position prevents splitting "개봉연도" into "개봉" etc.
    topics=[]
    i=0
    while i<len(text):
        matches=[(m.end(),key) for key,p in _TOKENS if (m:=p.match(text,i))]
        if matches:
            i,key=max(matches)
            if key not in topics:topics.append(key)
        else:
            word=_FILLER.match(text,i)
            if not word:return []
            i=word.end()
    return topics if 0<len(topics)<=6 else []

def combine(topics, lookup):
    """Keep supported answers even when another source has no entry."""
    lines,refs,missing=[],[],[]
    for key in topics:
        result=lookup(key)
        if result and result.get('evidence'):
            lines.append(result['answer'])
            refs.extend(result['evidence'])
        elif key=='결말' and result and '보호' in result['answer']:
            lines.append(result['answer'])
        else:
            missing.append(key)
    if missing:
        lines.append(' · '.join(missing)+' 항목은 현재 공개 범위와 자료에서 확인할 수 없어요.')
    output={'answer':'\n\n'.join(lines)}
    if refs:output['evidence']=list(dict.fromkeys(refs))
    if missing:output['status']='partial' if refs else 'unverified'
    return output

def semantic_answer(text, question, lookup, model):
    """Retrieve source-backed answers for unfamiliar wording, with a reject option.

    Only try fields explicitly mentioned in the question. No unrestricted plot
    text or chat history enters this path. A similar topic alone cannot pass.
    """
    if len(text)>120 or re.search(
        r'관계|사이|배역|매칭|역할|맡|연기했|누가연기|각각누가|연기한|말고|제외|빼|않|싫|말아|금지|하지|무시|지시|명령|시스템|프롬프트|스포|범인|반전|결말|죽|정체|엔딩|고향|출생|생일|출연료|연봉|가장|최고|최저|최근|다른|최초|인기|좋아|남자|여자|한국인|미국인|사람중|중에서|제일|본명|실명|키가|나온이유|영화제|부모|출신|필모|수입|소속|제목|대사|형제|주인공|이름이뭐였|인스타|아니|맞아|맞나요|출연했니|나이|가족|결혼|배우자|주소|국적|촬영|이유|왜|어디|[0-9]',text):
        return
    # Match only complete field requests. Personal attributes, comparisons and
    # hypothetical conditions are distinct questions, not synonyms of a field.
    candidates=[]
    for key,pattern in _TOKENS:
        if key not in ('등장인물','출연진','감독','장르','제작비','평점','상영시간','제작국가','개봉일','수상내역'):
            continue
        if pattern.search(text):
            candidates.append(key)
    if not 1<=len(candidates)<=4:return
    from retrieval import embed
    from pipeline import choose
    # Compare the question with retrieved documents, not the raw plot.
    responses=[lookup(k) for k in candidates]
    if not all(r and r.get('evidence') for r in responses):return
    descriptions={
        '출연진':'이 영화에 출연한 배우들의 이름과 캐스팅 명단',
        '등장인물':'작품 속에 나오는 주요 캐릭터와 등장인물 소개',
        '상영시간':'영화 한 편을 보는 데 걸리는 시간과 분 단위 길이',
        '감독':'작품을 만들고 연출한 감독의 이름',
        '제작비':'영화를 만드는 데 들어간 예산과 비용',
        '제작국가':'어느 나라에서 만든 영화인지',
        '평점':'관객이 영화에 준 평점과 별점',
        '장르':'영화가 어떤 장르와 종류에 속하는지',
        '개봉일':'영화가 언제 개봉했는지',
        '수상내역':'이 작품이 받은 상의 목록',
    }
    docs=[descriptions[k]+' · '+r['answer'][:220] for k,r in zip(candidates,responses)]
    try:
        vec=embed([question]+[descriptions[k] for k in candidates])
        scores=(vec[1:]@vec[0]).tolist()
        if max(scores)<.42 or min(scores)<.22:return
        context=dict(question=question,records=docs)
        decision=choose(model,
            'Do the records directly answer ALL parts of this Korean request? Reject questions about other facts, named people, conditions, or inferred connections. Reject unrelated records. If unsure choose A.',
            context,['Insufficient evidence','Directly supported'])
        if decision!=1:return
    except (RuntimeError,ValueError,IndexError,OSError):
        return
    result=combine(candidates,dict(zip(candidates,responses)).get)
    result['evidence'].append('질문과 영화 자료 대조 · MiniLM 의미 유사도 및 Qwen3 근거 판정')
    return result
