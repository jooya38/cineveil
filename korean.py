import re,json
from pathlib import Path
from functools import lru_cache
def load(name,default):
    p=Path('.local')/(name+'.json')
    return json.loads(p.read_text('utf8')) if p.exists() else default

# Curated short search aliases, distinct from IMDb's localized release titles.
aliases='''아이언맨|맨 인 블랙|오즈의 마법사|위플래쉬|어벤져스|아이언맨|블랙 위도우|스타워즈 4 새로운 희망|스타워즈 5 제국의 역습|인디아나 존스 레이더스|이티|패러사이트|오즈의 마법사|스타워즈 6 제다이의 귀환|고스트버스터즈|터미네이터|인디아나 존스 마궁의 사원|백 투 더 퓨처|죽은 시인의 사회|인디아나 존스 최후의 성전|나 홀로 집에|터미네이터 2 심판의 날|쥬라기 공원|포레스트 검프|쇼생크 탈출|맨 인 블랙|어벤져스|캐리비안의 해적 블랙펄의 저주|아바타|블랙 위도우|블랙 위도우|다크 나이트|인디아나 존스 크리스탈 해골의 왕국|아이언맨|인크레더블 헐크|아바타|아이언맨 2|슈퍼배드|인셉션|블랙 위도우|토르 천둥의 신|퍼스트 어벤져|어벤져스|아이언맨 3|토르 다크 월드|월드워 Z|나우 유 씨 미|어바웃 타임|위플래쉬|캡틴 아메리카 윈터 솔져|가디언즈 오브 갤럭시|인터스텔라|위플래쉬|앤트맨|어벤져스 에이지 오브 울트론|마션|닥터 스트레인지|캡틴 아메리카 시빌 워|라라랜드|히든 피겨스|고스트버스터즈|가디언즈 오브 갤럭시 2|토르 라그나로크|스파이더맨 홈커밍|앤트맨과 와스프|블랙 팬서|어벤져스 인피니티 워|키싱 부스|캡틴 마블|어벤져스 엔드게임|스파이더맨 파 프롬 홈|기생충|블랙 위도우|이터널스|샹치와 텐 링즈의 전설|스파이더맨 노 웨이 홈'''.split('|')
def norm(s):return re.sub('[^가-힣a-z0-9]','',s.lower())
@lru_cache(maxsize=1)
def titles():
    d=load('ko',{})
    ids=json.loads(Path('src/data.json').read_text('utf8'))['movies']
    for x,alias in zip(ids,aliases,strict=True):
        d.setdefault(x['imdb_id'],[]).append(alias)
    return {i:list(dict.fromkeys(v)) for i,v in d.items()}
def title(r):return titles().get(r['imdb_id'],[r['title']])[0]
@lru_cache(maxsize=1)
def lookup():
    return {k:[norm(n) for n in names] for k,names in titles().items()}
def search(db,q):
    k=norm(q)
    if not k:return []
    matches=[(k not in names,i) for i,names in lookup().items() if any(k in x for x in names)]
    matches.sort()
    ids=[m[1] for m in matches[:500]]
    fields='imdb_id,title,year,vote_count,directors,genre'
    rows=db.execute(f"select {fields} from films where imdb_id in ({','.join('?' for _ in ids)}) or instr(lower(title),lower(?)) or year=? or imdb_id=? order by cast(vote_count as integer) desc limit 80",ids+[q,q,q])
    return sorted([dict(r,ko=title(r)) for r in rows],key=lambda x:k!=norm(x['ko']))[:40]
full_intro={
'tt0086190':'반란군은 제국이 새롭게 건설하는 두 번째 죽음의 별에 맞설 계획을 세워요. 한편 루크는 제다이로서 자신의 길을 고민하죠.',
'tt0076759':'농장에서 살던 루크가 동료들과 힘을 모아 은하계를 위협하는 제국의 거대한 무기에 맞서는 모험이에요.',
'tt0080684':'제국의 추격을 받는 반란군과 제다이 수련에 나선 루크의 이야기가 교차해요.',
'tt1375666':'다른 사람의 꿈에 들어가 비밀을 훔치는 코브가 이번에는 누군가의 머릿속에 생각을 심어 달라는 의뢰를 받아요.',
'tt0816692':'지구에서 인류가 살아가기 어려워진 미래, 우주비행사들이 새로운 터전을 찾아 떠나요.',
'tt6751668':'형편이 다른 두 가족이 일자리를 계기로 가까워지면서, 생활 속 계층 차이가 서서히 드러나는 이야기예요.',
'tt0848228':'서로 다른 방식으로 싸우던 영웅들이 지구에 닥친 위협을 막기 위해 한 팀이 돼요.',
'tt0468569':'조커가 고담에 혼란을 일으키자 배트맨과 고든, 하비 덴트가 힘을 모아 대응해요.',
'tt0103064':'미래에서 온 사이보그가 사라 코너의 어린 아들을 지켜야 하는 임무를 맡아요.',
'tt0111161':'은행원 앤디가 쇼생크 교도소에 수감된 뒤 동료 레드와 우정을 쌓아 가는 이야기예요.',
'tt0371746':'무기 개발자 토니 스타크가 납치된 뒤 탈출을 위해 직접 특수 슈트를 만들어요.',
'tt3783958':'로스앤젤레스에서 배우를 꿈꾸는 미아와 재즈 피아니스트 세바스찬이 만나 서로의 꿈을 응원해요.',
'tt0499549':'해병 출신 제이크가 판도라에서 아바타를 통해 나비족의 세계를 경험해요.',
'tt0099785':'가족이 크리스마스 여행을 떠난 뒤 혼자 남은 케빈이 집을 노리는 도둑들에게 맞서는 이야기예요.'}
genres={'drama film':'드라마','action film':'액션','thriller film':'스릴러','adventure film':'모험','fantasy film':'판타지','science fiction film':'SF','romance film':'로맨스','comedy film':'코미디','space opera':'스페이스 오페라','mystery film':'미스터리','crime film':'범죄','black comedy':'블랙 코미디','comedy drama':'코미디 드라마','superhero film':'슈퍼히어로','horror film':'공포','heist film':'범죄','musical film':'뮤지컬'}
# Reviewed, non-event descriptions. Never expose raw plot text in protected mode.
premises={
'tt1375666':('dream-sharing technology','꿈을 공유하는 기술이 존재하는 세계를 배경으로, 꿈과 현실의 경계를 다루는 영화예요.'),
'tt0816692':('crop blights','농작물과 환경 문제로 인류의 미래가 불투명해진 지구를 배경으로 해요.'),
'tt6751668':('semi-basement','서울의 반지하에 사는 가족의 일상을 통해 계층 차이를 들여다보는 영화예요.'),
'tt0076759':('galactic civil war','은하계에서 내전이 벌어지던 시기를 배경으로 한 우주 모험이에요.'),
'tt0080684':('Imperial fleet','은하 제국과 반란군의 대립을 그리는 스타워즈 시리즈의 한 편이에요.'),
'tt0086190':('rebel fleet','은하계를 무대로 제국과 반란군의 대립을 그린 우주 모험이에요.'),
'tt0848228':('extraterrestrial','지구와 외계 세계를 배경으로 여러 영웅이 등장하는 영화예요.'),
'tt0468569':('Gotham City','고담시를 배경으로 범죄와 정의의 경계를 다루는 영화예요.'),
'tt0103064':('artificial intelligence','인간과 인공지능이 대립하는 미래를 배경으로 한 SF 영화예요.'),
'tt0111161':('Shawshank State Prison','쇼생크 교도소를 무대로 자유와 희망을 다루는 영화예요.'),
'tt0371746':('Stark Industries','스타크 인더스트리의 토니 스타크를 중심으로 펼쳐지는 히어로 영화예요.'),
'tt3783958':('Los Angeles','로스앤젤레스에서 예술가를 꿈꾸는 사람들의 이야기예요.'),
'tt0499549':('Pandora','미래의 위성 판도라를 배경으로 한 SF 영화예요.'),
'tt0099785':('Christmas','크리스마스를 앞둔 맥콜리스터 가족을 그린 코미디예요.')}
# Additional spoiler-safe public premises aligned with the source plot.
for _id,_key,_summary,_detail in [
('tt0114709','sentient toys','사람이 볼 때만 꼼짝하지 않는 장난감들의 세계를 그린 영화예요.','앤디가 생일에 버즈를 선물로 받자 우디는 사랑받는 자리를 빼앗길까 봐 불안해해요.'),
('tt0120338','RMS Titanic','1912년 타이타닉호를 배경으로 한 이야기예요.','탐사팀이 난파선에서 그림을 발견하고, 로즈가 당시의 기억을 들려줘요.'),
('tt0133093','computer programmer','컴퓨터 프로그래머가 매트릭스의 정체를 궁금해하면서 시작되는 이야기예요.','트리니티는 모피어스가 네오의 질문에 답할 수 있다고 알려 줘요.'),
('tt0068646','Corleone family','1945년 뉴욕의 코를레오네 가문을 중심으로 펼쳐지는 영화예요.','딸의 결혼식 날 비토는 여러 사람의 부탁을 받아요. 마이클은 가족에게 연인 케이를 소개하죠.'),
('tt0245429','new home','이사를 가는 가족의 여정에서 시작되는 이야기예요.','가족은 터널을 지나 낯선 마을에 도착해요. 치히로는 커다란 목욕탕 근처에서 하쿠를 만나요.'),
('tt0109830','bus stop','미국 조지아주의 버스 정류장을 배경으로 한 남자가 삶을 돌아보는 이야기예요.','포레스트는 버스를 기다리는 사람들에게 자기 인생을 들려줘요. 어린 시절 앨라배마의 기억도 등장해요.'),
('tt0120737','Middle-earth','여러 종족이 살아가는 가운데땅과 힘의 반지를 둘러싼 판타지 영화예요.','빌보는 샤이어를 떠나며 조카 프로도에게 반지를 물려줘요. 간달프는 그 반지의 정체를 조사합니다.'),
('tt0137523','insomniac','직장과 일상에 만족하지 못하는 한 남자의 이야기예요.','주인공은 여러 자조 모임에 참석하다 말라를 만나고, 출장 중 비누 판매원 타일러를 만나요.')]:
    premises[_id]=(_key,_summary)
    full_intro[_id]=_detail
intro={mid:v[1] for mid,v in premises.items()}
def genre(r):
    return '·'.join(dict.fromkeys(genres[x.strip()] for x in r['genre'].split(',') if x.strip() in genres)) or r['genre'].split(',')[0]
def reaction(text):
    return bool(re.fullmatch(r'(?:와+|우와+|헐+|아+|오+|대박|소름|감탄|미쳤다|최고|재밌다|재미있다|감동이다|재밌어요|재밌었어요|재밌었다|최고다|진짜|정말|너무|[ㅋㅎㅠㅜ])+',re.sub(r'[\W_]+','',text)))

def risk(text):
    s=re.sub(r'\s+','',text)
    if re.search('죽을것같|죽을까|죽으면|죽는다면|죽을지|죽을뻔|죽을정도|죽을만큼|죽도록|죽이는연기',s) and not re.search('결국|사실|살아남|아니었',s):return ''
    if re.search('죽고.{0,20}(만남|살아남|생존)|만살아남|이살아있었다|가살아있었다|죽은줄알았는데살아|범인은.{1,15}(였다|이다|이야|이었다)|으로밝혀진다|인것으로드러|임이밝혀|정체가.{1,15}(였다|이다|였다니)',s):return '생존·정체 등 사건 결과'
    if re.search('죽는다|죽었다|죽게된다|죽습니다|죽어요|죽었어|죽어버|사망|살해당|죽지않|살아남|죽을줄알았는데아니|죽는사람|목숨을잃|죽는장면|숨을거|죽음을맞|죽임을당',s):return '인물의 죽음·생존 서술'
    if re.search('반전이?(있|나온|드러|기다|존재|숨겨)|해피엔딩|새드엔딩|배드엔딩|모든게뒤집|모든것이뒤집|이어지지않|범인이었다|범인이었|사실범인|정체는',s):return '반전·결말 정보'
    return ''
