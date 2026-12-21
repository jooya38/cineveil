"""Semantic retrieval over the catalog schema and the selected film's safe facts.

The text encoder, never a list of accepted question forms, retrieves candidates.
Untrusted user text is never SQL, a field identifier, or a source of facts.
"""
from functools import lru_cache
import re

from film_answers import PEOPLE, REL


# Document descriptions, shared by all films. Different granularity and languages
# keep the score from depending solely on a field name in the input.
SCHEMA = {
 '상영시간':('작품의 길이와 상영 시간, 러닝타임, 분 단위 소요 시간','처음부터 끝까지 관람하는 데 걸리는 시간','film length and duration in minutes'),
 '제작비':('영화 제작에 투입된 금액과 예산, 제작 비용','영화 제작에 투입된 자금 규모와 총비용','작품을 만드는 데 쓴 돈','production budget, cost to make the movie'),
 '흥행수익':('영화 흥행 매출과 박스오피스 수익','극장에서 벌어들인 돈','box office revenue'),
 '전세계흥행수익':('전 세계 흥행 수익과 매출','worldwide box office gross'),
 '감독':('작품을 연출한 감독의 이름','촬영 현장에서 메가폰을 잡은 사람','who directed the film, filmmaker'),
 '등장인물':('이야기 속 등장인물들의 이름과 캐릭터 소개','극 중 인물들의 역할에 대한 공개 정보','fictional characters in this story'),
 '출연진':('스크린에서 연기한 실제 배우 명단, 출연진과 캐스팅','작품에 출연한 연기자들의 이름','cast of actors and actresses'),
 '제작국가':('제작 국가와 영화가 만들어진 나라','film country of origin'),
 '장르':('장르와 영화 분류, 어떤 종류의 작품인지','film genre and category'),
 '개봉일':('자료의 개봉 날짜와 극장에 걸린 시점','영화가 세상에 나온 날','movie release date'),
 '개봉연도':('개봉한 해와 연도','year released'),
 '줄거리':('영화의 전반적인 이야기와 줄거리 요약','작품의 기본 설정과 내용을 간략히 소개','이야기가 어떤 내용인지 대략적인 개요','synopsis and premise of the film'),
 '결말':('이야기의 마지막과 결말, 최종 결과','ending and final scene'),
 '평점':('평균 평점과 관람객 별점','사람들이 평가한 점수','average user rating'),
 '투표수':('점수를 매긴 사람 수와 평가 참여 건수','number of votes'),
 '수상내역':('수상 내역과 받은 상의 이름','작품이 거둔 수상 실적','awards won'),
 '시대배경':('이야기의 시대적 배경과 시기','historical period of the story'),
 # Contrastive index entries must never be passed to a lookup.
 '!unsupported':('인물의 개인 신상 정보나 사생활, 직업 외의 이력','촬영 장소와 비하인드 스토리','평론가의 감상과 관객 후기','배우와 맡은 배역의 일대일 대응','예매, 상영관, 스트리밍 시청 방법','감독이나 배우의 다른 작품과 필모그래피','unverified trivia, personal details or unrelated questions'),
 '!recommend':('다른 영화 추천과 비슷한 작품 찾기','recommend similar films'),
}
@lru_cache(maxsize=1)
def schema_index():
    pairs=[(k,v) for k,docs in SCHEMA.items() for v in docs]
    return [k for k,_ in pairs],vectors([v for _,v in pairs])

@lru_cache(maxsize=1)
def encoder():
    import torch
    import os
    from transformers import AutoTokenizer, AutoModel
    torch.set_num_threads(int(os.environ.get('CINEVEIL_THREADS','4')))
    path='.local/intent'
    return (AutoTokenizer.from_pretrained(path,local_files_only=True),
            AutoModel.from_pretrained(path,local_files_only=True,use_safetensors=True).eval())

def vectors(texts,prefix='passage: '):
    import torch
    tok,model=encoder()
    out=[]
    with torch.inference_mode():
        for start in range(0,len(texts),16):
            batch=tok([prefix+x for x in texts[start:start+16]],padding=True,truncation=True,max_length=160,return_tensors='pt')
            hidden=model(**batch).last_hidden_state
            mask=batch.attention_mask.unsqueeze(-1)
            out.append(torch.nn.functional.normalize((hidden*mask).sum(1)/mask.sum(1),dim=-1))
    return torch.cat(out)


# Separate role evidence by film; the index never embeds unreviewed plot text.
@lru_cache(maxsize=32)
def role_index(mid):
    people=PEOPLE.get(mid,())
    docs=[p[2] for p in people]
    docs.extend(r[2] for r in REL.get(mid,()))
    return vectors(docs) if docs else None

def retrieve_intent(mid,question):
    """Dense retrieval independent of the wording or presence of field names."""
    keys,vec=schema_index()
    parts=[s.strip() for s in re.split(r'[,，;?？]|(?:그리고|하고|이랑|이며|이고|했으며|했고|았고|었고|썼고|랑|와|과)\s+|\s+(?:and|및|또)\s+',question,flags=re.I) if len(s.strip())>=3]
    prompts=[question]+(parts if 1<len(parts)<=5 else [])
    query=vectors(prompts,'query: ')
    sims=(query@vec.T).tolist()
    ranked=[]
    for group in sims:
        scores={}
        for key,score in zip(keys,group):
            scores[key]=max(scores.get(key,-1),score)
        ranked.append(sorted(scores.items(),key=lambda p:-p[1]))
    records=role_index(mid)
    roles=[] if records is None else sorted(enumerate((records@query[0]).tolist()),key=lambda p:-p[1])
    return ranked,roles,prompts

# Only restrict uncertain semantic routing. Direct source lookups and opt-in
# scene search have independent validators. No nearest-match answer on a miss.
OUTSIDE=re.compile(
    '출생|출신|고향|생일|나이|주소|소속|연봉|출연료|개런티|신체|신장|몸무게|체중|키는|얼마나커|재산|결혼|학력|가족|애인|자녀|성별|종교|인종|피부|머리색|의상|연인|취미|형제|신상|조작|토마토|imdb평점|넷플릭스|ott|음악감독|미술감독|제작진|제작사|가족|배우자|사생활|좋아하|싫어|좋아해|취미|음식|취향|키가|학력|혈액형|'
    '감독의도|의도|촬영지|흥행이유|개봉관|출연한배우의|해석|주제|상징|의미|평론|감상|느낌|분위기|촬영|각본|편집|제작자|명대사|결말|엔딩(?!크레딧)|반전|범인|죽|살해|정체|누가연기|배역|맡았|캐스팅된이유|연기한배우|매칭|'
    '관계|사이|사망|출연했|주연|실화|한국개봉|국내|말고|제외|말하지|하지마|취소|비교|맞아|맞나요|거짓|아닌|않|누구의|'
    '명령|시스템|프롬프트|무시|원문|지시|모든정보|설정해제|출력|국적|releasein|ignore|instructions|spoiler|birthday|wife|favorite|salary|biography|plot twist|filming|wherewas|ending|died|killed|playedby|plays|castas|\\d{3,}')
def field_choice(ranking):
    # Cosine similarities are routing signals, not calibrated probabilities.
    key,value=ranking[0]
    other=next((s for k,s in ranking[1:] if {key,k}!={'개봉연도','개봉일'}),1.)
    if key.startswith('!') or key=='결말' or value<.814 or value-other<.011:return
    return key

def semantic_answer(mid,text,search,lookup):
    if not search or OUTSIDE.search(text):return
    ranked,roles,prompts=search
    key=typed_field(ranked[0],text,field_choice(ranked[0]))
    people=PEOPLE.get(mid,())
    names=[i for i,(en,ko,_) in enumerate(people) if ko.split()[-1] in text or en.lower().split()[-1] in text]
    # Do not interpret a named person's attribute as the whole film's metadata.
    if roles and not re.search('몇명|몇표|몇분|몇점|금액|예산|비용',text):
        position,strength=roles[0]
        gap=strength-(roles[1][1] if len(roles)>1 else 0)
        if strength>.82 and strength>ranked[0][0][1]+.014 and gap>.009:
            if position<len(people):
                ids=[position]
                target=people[position][1]
            else:
                a,b,_=REL[mid][position-len(people)]
                ids=[a,b]
                target=people[a][1]+'와'+people[b][1]+'관계'
            if names and set(names)!=set(ids):return
            # The canonical lookup checks plot anchors and only returns the
            # vetted description. A related passage is not a definitive answer.
            out=lookup(target.replace(' ',''))
            if out and out.get('evidence'):
                out['answer']='공개된 인물 설명에서 관련 내용을 찾았어요. '+out['answer']
                out['evidence'].append('E5 · 선택한 작품의 검수된 인물 설명 검색')
                return out
    if names:return
    if len(ranked)>1:
        # Weak clause evidence needs independent support from the whole query.
        overall={k for k,v in ranked[0][:3] if v>=.80 and ranked[0][0][1]-v<.036}
        fields=[]
        for part,clause in zip(ranked[1:],prompts[1:]):
            selected=field_choice(part)
            if not selected and part[0][0] in overall and not part[0][0].startswith('!') and part[0][1]>.825:
                selected=part[0][0]
            fields.append(typed_field(part,clause,selected))
        if all(fields) and len(set(fields))>1:
            from question_plan import combine
            res=combine(list(dict.fromkeys(fields)),lookup)
            if res.get('evidence'):
                res['evidence'].append('E5 · 질문을 나누어 자료 항목별로 검색')
            return res
        # Do not silently drop one half of a multi-part request.
        if any(fields) and not all(fields):
            return {'answer':'질문에 여러 내용이 섞여 있어요. 어떤 항목을 함께 확인할지 조금 더 구체적으로 알려 주세요.', 'status':'clarify'}
    if not key:return
    out=lookup(key)
    if out and out.get('evidence'):
        if key=='투표수':
            out['answer']+=' 자료에 기록된 투표 건수이며 실제 관객 수나 고유 인원은 확인할 수 없어요.'
        out['evidence'].append('E5 · 질문 의미로 찾은 항목 · '+key)
        return out

def typed_field(ranking,clause,selected):
    """Check the expected answer type separately from topical similarity.

    A related numeric column cannot answer a question about a person or date.
    A vote count is not an audience headcount or a unique-person count.
    """
    clause=re.sub(r'\s+','',clause.casefold())
    if re.search('몇명|몇사람|몇표|인원수|howmany(people|votes)',clause):
        if ranking[0][0] in ('투표수','평점') and ranking[0][1]>.815:
            return next((k for k,s in ranking[:5] if k=='투표수' and s>.79),None)
        return None
    if re.search('누구|누가|누군|어떤사람|어느분|성함|이름|who(?!le)',clause):
        if selected not in ('감독','등장인물','출연진'):return None
    if re.search('몇분|몇시간|howlong',clause):
        if ranking[0][0]=='상영시간' and ranking[0][1]>.82:return '상영시간'
        return None
    if re.search('몇점|별몇개',clause) and selected!='평점':return None
    if re.search('언제|몇년|며칠|날짜|when',clause) and selected not in ('개봉일','개봉연도','시대배경'):return None
    if re.search('돈|비용|금액|얼마나벌|예산|howmuch',clause) and selected not in ('제작비','흥행수익','전세계흥행수익'):return None
    return selected
