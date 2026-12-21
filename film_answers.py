"""Movie-scoped evidence. Only vetted Korean renderings may cross the spoiler boundary."""
import re
from korean import intro,full_intro,premises,genre

# Public character names and initial roles, keyed by literal plot anchors.
PEOPLE={
'tt0114709':[('Woody','우디','장난감들을 이끄는 보안관 인형이에요.'),('Buzz Lightyear','버즈 라이트이어','우주 특공대원 모습을 한 장난감이에요.'),('Andy Davis','앤디','장난감들의 주인이에요.')],
'tt0120338':[('Rose','로즈','가족과 함께 타이타닉호에 오른 승객이에요.'),('Jack Dawson','잭 도슨','타이타닉호에 탄 승객이에요.')],
'tt0133093':[('Neo','네오','토머스 앤더슨이 해커로 활동할 때 쓰는 이름이에요.'),('Trinity','트리니티','해커예요.'),('Morpheus','모피어스','네오가 답을 찾기 위해 만나려는 사람이에요.')],
'tt0068646':[('Vito Corleone','비토 코를레오네','가문을 이끄는 인물이에요.'),('Michael','마이클','비토의 막내아들이에요.')],
'tt0245429':[('Chihiro','치히로','부모님과 이사를 가는 열 살 아이예요.'),('Haku','하쿠','치히로가 낯선 곳에서 만나는 소년이에요.')],
'tt0109830':[('Forrest Gump','포레스트 검프','정류장에서 자기 이야기를 들려주는 인물이에요.'),('Jenny Curran','제니','포레스트의 어린 시절 친구예요.')],
'tt0120737':[('Bilbo','빌보','샤이어에 사는 호빗이에요.'),('Frodo','프로도','빌보의 조카예요.'),('Gandalf','간달프','빌보의 오랜 친구예요.')],
'tt0137523':[('Tyler Durden','타일러 더든','비누 판매원이에요.'),('Marla Singer','말라 싱어','주인공이 모임에서 만나는 인물이에요.')],
'tt1375666': [('Dom Cobb','돔 코브','꿈을 이용한 산업 스파이 활동을 하는 추출자예요.'),('Arthur','아서','코브와 함께 꿈에서 정보를 빼내는 동료예요.'),('Ariadne','아리아드네','꿈속 공간을 설계하는 학생이에요.'),('Saito','사이토','코브의 꿈 공유 기술에 관심을 보이는 인물이에요.'),('Eames','임스','팀에서 위조를 담당해요.'),('Yusuf','유서프','팀의 화학자예요.')],
'tt0816692':[('Joseph Cooper','조셉 쿠퍼','농사를 짓는 전직 NASA 시험 비행사예요.'),('Murph','머피','쿠퍼의 딸이에요.'),('Tom','톰','쿠퍼의 아들이에요.')],
'tt6751668':[('Ki-taek','기택','기우와 기정의 아버지예요.'),('Chung-sook','충숙','기우와 기정의 어머니예요.'),('Ki-woo','기우','기택과 충숙의 아들이에요.'),('Ki-jung','기정','기택과 충숙의 딸이에요.')],
'tt0076759':[('Luke','루크','농장에서 생활하는 청년이에요.'),('Leia','레아','얼데란의 공주예요.'),('Darth Vader','다스 베이더','제국군을 지휘하는 인물이에요.')],
'tt0080684':[('Luke','루크','제다이의 길을 걷는 인물이에요.'),('Darth Vader','다스 베이더','제국 함대를 지휘해요.')],
'tt0086190':[('Luke','루크','제다이의 길을 걷는 인물이에요.'),('Jabba','자바','범죄 조직의 우두머리예요.')],
'tt0848228':[('Nick Fury','닉 퓨리','쉴드를 이끄는 인물이에요.'),('Loki','로키','아스가르드에서 온 인물이에요.'),('Erik Selvig','에릭 셀빅','천체물리학자예요.'),('Tony Stark','토니 스타크','아이언맨으로 활동하는 인물이에요.'),('Thor','토르','아스가르드의 전사예요.')],
'tt0468569':[('Batman','배트맨','고담에서 범죄와 맞서는 인물이에요.'),('Joker','조커','고담의 범죄자예요.'),('Harvey Dent','하비 덴트','고담의 검사예요.')],
'tt0103064':[('John Connor','존 코너','사라 코너의 아들이에요.'),('Sarah','사라','존 코너의 어머니예요.')],
'tt0111161':[('Andy Dufresne','앤디 듀프레인','은행원 출신이에요.'),('Red','레드','쇼생크 교도소의 수감자예요.')],
'tt0371746':[('Tony Stark','토니 스타크','스타크 인더스트리를 물려받은 인물이에요.')],
'tt3783958':[('Mia','미아','배우를 꿈꿔요.'),('Sebastian','세바스찬','재즈 피아니스트예요.')],
'tt0499549':[('Jake','제이크','해병대 출신이에요.'),('Neytiri','네이티리','판도라의 나비족이에요.')],
'tt0099785':[('Kevin','케빈','맥콜리스터 가족의 아이예요.'),('Kate','케이트','케빈의 어머니예요.')]
}
REL={
'tt0114709':[(0,1,'우디와 버즈는 모두 앤디의 장난감이에요.')],
'tt0068646':[(0,1,'비토는 마이클의 아버지예요.')],
'tt0120737':[(0,1,'프로도는 빌보의 조카예요.')],
'tt1375666':[(0,1,'코브와 아서는 같은 팀에서 꿈을 공유하며 정보를 빼내는 동료예요.'),(0,2,'코브는 정보를 추출하고 아리아드네는 꿈속 공간을 설계해요. 두 사람은 같은 팀에서 일해요.'),(0,3,'사이토는 코브가 여러 겹의 꿈을 만드는 능력에 관심을 보이는 인물이에요.')],
'tt0816692':[(0,1,'쿠퍼는 머피의 아버지예요.'),(0,2,'쿠퍼는 톰의 아버지예요.')],
'tt6751668':[(2,3,'기우와 기정은 남매예요.'),(0,2,'기택은 기우의 아버지예요.'),(0,3,'기택은 기정의 아버지예요.')]
}
# Detailed plot facts require explicit consent and matching text.
DETAIL={
'tt1375666':[('implanting an idea','사이토는 코브에게 로버트 피셔의 마음에 생각을 심어 달라고 의뢰해요.'),('clear Cobb','그 대가로 코브가 아이들에게 돌아갈 수 있도록 해 주겠다고 약속하죠.'),('three-layer shared dream','코브 일행은 비행기 안에서 피셔와 세 겹의 꿈을 공유해요.')],
'tt0816692':[('gravitational anomaly','머피의 방에 생긴 먼지 무늬가 중력 이상과 관련 있다는 사실이 드러나요.'),('geographic coordinates','쿠퍼와 머피는 그 무늬를 좌표로 해석해요.'),('secret NASA facility','그 좌표는 두 사람을 NASA의 비밀 시설로 이끌어요.')],
'tt6751668':[("English tutor",'유학을 떠나는 민혁은 기우에게 영어 과외를 대신 맡아 보라고 제안해요.'),('Da-hye','과외를 받을 학생은 다혜예요.')],
'tt0076759':[('blueprints','반란군은 죽음의 별 설계도를 손에 넣어요.'),('taken prisoner','제국군은 레아를 붙잡아요.')],
'tt0848228':[('Tesseract','로키는 테서랙트를 넘기는 조건으로 군대를 제공받기로 해요.'),('Avengers Initiative','닉 퓨리는 어벤져스 계획을 다시 가동해요.')]
}
FIELDS={
'actors':'출연진|출연배우|배우들?|캐스팅|누가출연해?|누가나와|누출연|출연|cast','directors':'감독|연출|director','genre':'장르|genre',
'country':'제작국가?|제작나라|어느나라영화|어느나라|국가|국적','duration':'상영시간|러닝타임|몇분|런닝타임|runtime',
'release_date':'개봉일자?|개봉날짜|언제개봉했어','year':'개봉연도|개봉년도|개봉|몇년도영화','awards':'수상내역|수상기록|수상|받은상|어떤상을받았어',
'budget':'제작비|예산','box_office_worldwide':'세계흥행수익|전세계흥행수익','box_office':'흥행수익|매출|흥행성적|박스오피스',
'vote_average':'평점|관객평점|별점','vote_count':'투표수|평가수','set_in_period':'시대배경|배경시대'}
LABEL=dict(zip(FIELDS,'출연진 감독 장르 제작국 상영시간 개봉일 개봉연도 수상기록 제작비 세계흥행수익 흥행수익 평점 투표수 시대배경'.split()))
TR={'United States':'미국','United Kingdom':'영국','South Korea':'한국','France':'프랑스','Japan':'일본','Canada':'캐나다','China':'중국','Germany':'독일','Italy':'이탈리아','India':'인도','United States dollar':'미국 달러','South Korean won':'원','euro':'유로','Academy Award for Best Cinematography':'아카데미 촬영상','Academy Award for Best Visual Effects':'아카데미 시각효과상','Academy Award for Best Sound Editing':'아카데미 음향편집상','Academy Award for Best Sound Mixing':'아카데미 음향믹싱상'}
def show(k,r):
    v=r.get(k,'')
    if not v or v.lower() in ('nan','none','unknown','null','n/a'):return ''
    if k=='genre':return genre(r)
    if k=='release_date':return v.split('T')[0]+' (자료에 기록된 날짜)'
    if k=='year':return v+'년'
    if k in ('actors','country','awards','directors'):
        items=v.split(', ')
        return ', '.join(TR.get(t,t) for t in items[:12])+(' 외' if len(items)>12 else '')
    if k=='set_in_period':return v
    try:num=float(v)
    except ValueError:return ''
    if not 0<num<1e18:return ''
    amount=f'{num:,.2f}'.rstrip('0').rstrip('.')
    if k=='duration':return amount+'분'
    if k=='vote_average':return amount+'점 (데이터 수집 시점)'
    if k=='vote_count':return amount+'표'
    currency=r.get(k+'_currency')
    if currency:return amount+' '+TR.get(currency,currency)
    return ''

def trim(t):
    t=re.sub(r'^(?:혹시|그럼|그러면|그리고|그런데|좀|주요|주된|대략적인|간략한|자세한|전체|간단한|간단히|자세히|주요인물중에서|영화속)+','',t)
    t=re.sub('^그둘','둘',t)
    t=t.replace('얼마나돼','').replace('얼마나되나요','').replace('내용이야','내용').replace('몇점이야','')
    t=t.replace('사이야','관계').replace('사이인가요','관계')
    t=t.replace('누가출연하나요','출연진').replace('누가나오나요','누가나와').replace('몇점이야','').replace('몇분이야','')
    t=re.sub(r'^(?:몇분|몇점)$',lambda m:'상영시간' if m[0]=='몇분' else '평점',t) if t else t
    while True:
        clean=re.sub(r'(?:을|를|이|가|은|는|도|에대해|에대해서|좀|자세히|자세하게|더|조금|간략하게|간단하게|간단히|짧게|요약해서|함께|같이|알려|설명해|가르쳐|소개해|말해|요약해|정리해|보여|궁금해|줄래|줄수있어|줄수있을까|주세요|줘|줘요|해줘|해|얼마야|몇점이야|몇분이야|어떻게돼|어떻게되나요|뭐야|뭔가|뭐|누구야|누구지|누구인가요|누구예요|누구|누가있어|누가있나요|언제야|어때|어떤거야|야|이야|인가요|있어|인지|나요|요)$','',t)
        if clean==t:return t
        t=clean

def connect_cast(connect,mid):
    with connect() as db:return db.execute('select actors from facts where imdb_id=?',(mid,)).fetchone() or {}

def answer(t,req,connect,row,consent,say,model,ending):
    mid=row['imdb_id']
    prev=re.sub(r'[\s?？!.,]+','',str(req.get('previous','')).lower())
    key=trim(t)
    if t in ('더자세히','더자세히알려줘','조금더자세히','좀더자세히','더알려줘','더자세하게알려줘') and re.search('줄거리|내용|스토리|시놉시스|소개',prev):
        key='줄거리'
    if key in ('누가나와','누가나오는데','누가나오나요'):
        return {'answer':'극 중 등장인물이 궁금하신가요, 아니면 출연한 배우가 궁금하신가요?'}
    parts=re.split('그리고|이랑|하고|및|와|과|랑|,',key)
    keys=[next((k for k,v in FIELDS.items() if re.fullmatch(v,p)),None) for p in parts]
    if all(keys) and len(keys)<=6:
        with connect() as db:
            extra=db.execute('select * from facts where imdb_id=?',(mid,)).fetchone()
        r={**dict(row),**dict(extra or {})}
        lines=[];ev=[]
        for k in dict.fromkeys(keys):
            v=show(k,r)
            if not v:
                lines.append(LABEL[k]+' 정보는 이 자료에서 확인되지 않아요.')
                continue
            particle='은' if (ord(LABEL[k][-1])-44032)%28 else '는'
            lines.append(LABEL[k]+particle+' '+v+'입니다.')
            ev.append('MoviePlotEmbeddingsDataset · '+k+' · '+str(r[k])[:420])
        if not ev:return {'answer':' '.join(lines),'status':'unverified'}
        return say(' '.join(lines),*ev)
    if key in ('주연','주연배우','주연진'):
        cast=show('actors',dict(connect_cast(connect,mid)))
        if cast:return say('이 자료에는 주연과 조연이 구분돼 있지 않아요. 출연진에는 '+cast+' 등이 있어요.','영화 원본 표 · actors · '+cast)
        return {'answer':'주연을 확인할 근거가 없어요.','status':'unverified'}
    key=re.sub(r'^(등장인물들?|등장인물|캐릭터|인물|주인공)(?:소개|설명|목록|정리)$',r'\1',key)
    group=key in ('등장인물','등장인물들','캐릭터','캐릭터들','인물','인물들','등장하는인물','주인공','주인공들','누가등장','누가등장하')
    summary=key in ('줄거리','줄거리요약','작품소개','소개','시놉시스','무슨내용','어떤내용','어떤영화','스토리','내용','요약','plot','premise','synopsis','무슨영화','어떤이야기')
    finish=key in ('결말','마지막장면','엔딩','ending')
    def names(s):
        result=[]
        for i,(en,ko,_) in enumerate(PEOPLE.get(mid,[])):
            for alias in (ko.replace(' ',''),ko.split()[-1],ko.split()[0],en.lower().replace(' ',''),en.lower().split()[-1]):
                if alias in s and (len(alias)>1 or alias==ko):
                    s=s.replace(alias,'@');result.append(i);break
        return s,result
    person,ids=names(t)
    if not ids and re.fullmatch(r'(?:그사람|그인물|그캐릭터|그|그녀)(?:은|는|의|가)?(?:어떤사람이야|누구야|무슨역할이야|역할은|뭐하는사람이야)',t):
        ids=names(prev)[1]
        if len(ids)!=1:return {'answer':'어느 인물을 말씀하시는지 이름을 알려 주세요.'}
        person='@'
    if not ids and re.search('등장인물|캐릭터|주요인물',prev):
        order=re.fullmatch(r'(첫|두|세|1|2|3)번째(?:인물|캐릭터|사람)?(?:은|는|이|가)?(?:누구야|어떤사람이야|뭐하는사람이야)?',t)
        if order:
            ids=[{'첫':0,'두':1,'세':2,'1':0,'2':1,'3':2}[order[1]]];person='@'
    single=len(ids)==1 and re.fullmatch(r'@(?:은|는|이|가|의|에대해|에대해서)?(?:어떤인물|어떤사람|어떤캐릭터|무슨역할|어떤역할|역할|뭐하는사람|뭐하는인물|하는일|무슨일을|무슨일|직업|소개)?',trim(person))
    pair=len(ids)==2 and re.fullmatch(r'@(?:와|과|하고|이랑|랑)@(?:의|은|는|이|가)?(?:어떤|무슨)?(?:사이|관계)',trim(person))
    if key in ('둘은어떤관계','둘은뭔관계','그둘의관계','둘의관계','둘은무슨관계','둘은무슨사이','둘은무슨관계야','둘은어떤관계','둘의사이','둘은어떤사이'):
        ids=names(prev)[1]
        if len(ids)!=2:return {'answer':'어떤 두 인물인지 이름을 함께 알려 주세요.'}
        pair=True
    if not (single or pair or group or summary or finish):return
    if finish and not consent:return {'answer':'결말은 보호 중이에요. 확인하려면 사건과 결말 검색을 허용해 주세요.'}
    with connect() as db:
        plot=db.execute('select plot from films where imdb_id=?',(mid,)).fetchone()[0]
    if not plot:return
    people={i:p for i,p in enumerate(PEOPLE.get(mid,[])) if re.search(r'(?<!\w)'+re.escape(p[0])+r'(?!\w)',plot)}
    def cite(i):return '영화 줄거리 · '+people[i][0]+' · '+people[i][1]+' (공개 설정)'
    if single and ids[0] in people:
        i=ids[0];return say(people[i][1]+'의 역할을 소개할게요. '+people[i][2],cite(i))
    if pair:
        for a,b,line in REL.get(mid,[]):
            if set(ids)=={a,b} and a in people and b in people:return say(line,cite(a),cite(b))
        return {'answer':'두 사람의 관계를 공개 가능한 자료에서 확인하지 못했어요.','status':'unverified'}
    if group and people:
        candidates=[0] if key.startswith('주인공') and mid in ('tt1375666','tt0816692','tt0371746','tt0099785','tt0111161','tt0499549') else list(people)
        chosen=[i for i in candidates if i in people]
        if chosen:return say('줄거리에서 확인한 인물은 '+', '.join(people[i][1] for i in chosen)+'입니다. '+' '.join(people[i][1]+('은 ' if (ord(people[i][1][-1])-44032)%28 else '는 ')+people[i][2] for i in chosen[:2]),*[cite(i) for i in chosen])
    if summary and mid in intro and premises[mid][0] in plot:
        text=intro[mid]
        ev=['검수한 공개 설정 · '+premises[mid][0]]
        if consent:
            if mid not in DETAIL or mid=='tt0848228':text+=' '+full_intro[mid]
            ev.append('영화 줄거리 도입부 · '+plot[:310])
            for anchor,line in DETAIL.get(mid,[]):
                if anchor in plot:
                    text+=' '+line
                    ev.append('영화 줄거리 · '+anchor)
            if ending and ('자세' in t or '전체' in t):
                text+=' '+ending
                ev.append('영화 줄거리 마지막 대목 · '+plot[-500:])
        elif '짧게' not in t and '한줄' not in t:
            for i in list(people)[:2]:
                if mid=='tt1375666' and i==1:
                    text+=' 동료 아서와 함께 다른 사람의 꿈에 들어가 상대가 감춘 정보를 찾아요.'
                    ev.append(cite(i))
                    continue
                _,ko,role=people[i]
                text+=' '+ko+('은 ' if (ord(ko[-1])-44032)%28 else '는 ')+role
                ev.append(cite(i))
            if len(people)<2 and row['directors']:text+=' 연출은 '+row['directors']+' 감독이 맡았어요.'
        return say(text,*ev)
    if finish and ending:return # Hand off to the verified ending response.
    if not consent:
        return {'answer':'이 작품은 스포일러 없이 공개할 인물·줄거리 정보가 아직 검수되지 않았어요. 출연 배우나 장르를 물어보시거나 사건과 결말 검색을 허용해 주세요.','status':'unverified'}
    if not (summary or finish or group):return
    # Only opt-in. Quote source sentences verbatim, no inferred names or identities.
    pieces=[s for s in re.split(r'(?<=[.!?])\s+|\n+',plot) if len(s)>16 and len(s)<520]
    if not pieces:return
    if group:
        # Limit to explicit introductions. Never turn cast order into roles.
        explicit=[]
        for line in pieces:
            for match in re.finditer(r'\b(?:boy|girl|man|woman|child|detective|student|officer|soldier|teacher|doctor|lawyer|dog|cat|artist|writer|girl|prince|princess|orphan) named ([A-Z][a-z]+(?: [A-Z][a-z]+)?)\b',line):
                explicit.append((match[1],line))
        if explicit:
            return say('줄거리에서 이름이 명시된 인물은 '+', '.join(dict.fromkeys(x[0] for x in explicit[:5]))+'입니다. 배역과 배우의 연결은 추정하지 않았어요.',*[x[1] for x in explicit[:5]])
        matches=list(dict.fromkeys(re.findall(r'\b[A-Z][a-z]+(?: [A-Z][a-z]+){1,2}\b',plot)))
        matches=[x for x in matches if not x.startswith(('The ','In ','At ','New ','Los ','San ','After ','United ','During ','Meanwhile ')) and plot.count(x)>1]
        if not matches:return {'answer':'배우와 배역을 혼동하지 않도록, 인물 이름을 확인하기 어려운 경우에는 답을 보류해요.','status':'unverified'}
        excerpts=[x for x in pieces if any(v in x for v in matches[:4])][:2]
        if not excerpts:return
        return say('인물과 지명을 확실히 구분할 수 없어 이름을 단정하기 어려워요. 검색 근거에서 반복되는 고유명이 나온 원문을 확인할 수 있어요.',*excerpts)
    if finish:
        return say('별도 해석 없이 자료의 마지막 대목을 인용할게요. “'+' '.join(pieces[-2:])+'”',*pieces[-2:])
    positions=sorted(set([0,len(pieces)//3,2*len(pieces)//3,len(pieces)-1]))
    return say('이 작품은 검수된 한국어 요약이 없어 도입부터 마지막까지 줄거리 원문을 순서대로 발췌했어요. 검색 근거에서 확인할 수 있어요.',*[pieces[i] for i in positions])

def passage_answer(mid,question,connect,model):
    """Opt-in only. Rank within one plot and let the model choose a supported citation or abstain."""
    from retrieval import retrieve
    from pipeline import choose
    with connect() as db:
        row=db.execute('select imdb_id,plot from films where imdb_id=?',(mid,)).fetchone()
    if not row or not row['plot']:return
    slot=extract_slot(question,row['plot'])
    if slot:
        return slot[0],'주체·서술어·장소가 일치하는 원문 구절',slot[1]
    hits=retrieve(row,[question])[0]
    eligible=[h for h in hits if h['similarity']>=.50 or (h['lexical']>=.26 and h['similarity']>=.34)]
    if not eligible:return
    labels=['No direct answer']+[h['quote'] for h in eligible]
    pick=choose(model,'Choose a passage only if it explicitly answers the entire question, including names and premises. Reject unrelated or incomplete matches. If unsure choose A.',{'question':question},labels)
    if not pick:return
    hit=eligible[pick-1]
    if choose(model,'Does the passage explicitly answer the question without assumptions? If uncertain choose B.',dict(question=question,passage=hit['quote']),['Direct answer','Insufficient'])!=0:return
    return '줄거리에서 질문과 관련된 대목을 찾았어요. 원문에 없는 이유나 관계는 추측하지 않을게요.',f"MiniLM + TF-IDF · Qwen3 근거 선택 · 구간 {hit['position']}",hit['quote']

# Slot extraction accepts only a matching subject + predicate in one source sentence.
PLACE_ACTIONS=[
 (r'(?:미군|미국군|미국군인들?)(?:은|이|가|들은)?(?:어디에?상륙(?:했어|했나요|했지|했습니까)|상륙한(?:곳|해변|장소)(?:은|이야|이어디야)?)',
  r'(?:soldiers of the U\.S\. Army|American (?:troops|soldiers)|U\.S\. (?:soldiers|troops|Army)) (?:land|landed) (?:at|on|in) ','미군이 상륙한 곳은 '),
 (r'(?:미군|미국군)(?:은|이|가)?(?:언제상륙했어|상륙한날은)',
  r'(?:soldiers of the U\.S\. Army|American (?:troops|soldiers)|U\.S\. (?:troops|Army)) (?:land|landed) (?:at|on|in) ','미군이 상륙한 날짜는 ')
]

def extract_slot(question,plot):
    q=re.sub(r'[\s?？!.]','',question.casefold())
    place=r"([A-Z][a-zA-Z'-]+(?: [A-Z][a-zA-Z'-]+){0,4})(?=[.,;]| (?:during|with|where|and|in|to|on|as|before|after)\b)"
    for idx,(pattern,action,prefix) in enumerate(PLACE_ACTIONS):
        if not re.fullmatch(pattern,q):continue
        matches=list(re.finditer(action+place,plot))
        if len(matches)!=1:return
        m=matches[0]
        evidence=plot[max(0,m.start()-30):m.end()+90]
        value=m[1]
        if idx:
            d=re.search(r'On ([A-Z][a-z]+ \d{1,2}, \d{4}), $',plot[:m.start()])
            if not d:return
            value=d[1]
        return prefix+value+'입니다.',evidence
    action=re.fullmatch(r'([a-z]{3,32})(?:은|는|이|가)?(?:어디에?서?)(태어났어|살아|살았어|일해|자랐어|공부해|죽었어|사망했어|상륙했어|도착했어|만났어|만나|살고있어|있어|살지|살았지|일했어|갔어|떠났어|숨었어|숨어있어|살아요|사나요|거주해)',q)
    actions={'태어났어':('was born in','태어난 곳'),'살아':('lives in','거주지'),'살았어':('lived in','거주지'),'일해':('works at','일하는 곳'),'자랐어':('grew up in','자란 곳'),'공부해':('studies at','공부하는 곳'),'죽었어':('dies in','사망 장소'),'사망했어':('dies in','사망 장소'),'상륙했어':('lands at','상륙 지점'),'도착했어':('arrives in','도착지'),'갔어':('travels to','여행지')}
    if action and action[2] in actions:
        verb,noun=actions[action[2]]
        slots=[m for m in re.finditer(r'\b([A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)?) '+verb+' '+place,plot) if action[1]==m[1].lower().replace(' ','')]
        if len(slots)==1:
            m=slots[0]
            return m[1]+'의 '+noun+' · '+m[2]+'입니다.',m[0]
    who=re.fullmatch(r'(?:where(?:does|did))([a-z]{3,32})live(?:in(\d{4}))?',q)
    if who:
        for m in re.finditer(r'(?:In (\d{4}), )?(?:teenager )?([A-Z][a-z]+(?: [A-Z][A-Za-z]+)?) (?:lives|lived) in '+place,plot):
            if who[1]!=m[2].replace(' ','').lower() or (who[2] and who[2]!=m[1]):continue
            if re.search(r'\b(?:not|never)\s*$',plot[:m.start()],re.I):return
            return m[2]+'의 거주지는 '+m[3]+'입니다.',plot[m.start():m.end()+90]
