"""Build Korean feed from local movie140reviewcorpus raw files (Naver movie IDs)."""
import sys,json,re
from pathlib import Path
sys.path.insert(0,'.')
from server import analyze,risk,reaction
root=Path('.local')
mapping={'parasite':'tt6751668','52515':'tt1375666','45290':'tt0816692','72363':'tt0848228','62586':'tt0468569','17421':'tt0111161','10200':'tt0103064','10005':'tt0076759','10007':'tt0086190','10006':'tt0080684'}
def select(code):
    seen=set()
    raw=(root/(code+'.txt')).read_text('utf8')
    if code=='parasite':
        # In this export the label and the next identifier share a field.
        for text in raw.split('\t')[3::2]:
            text=text.strip()
            if 14<=len(text)<=94 and text not in seen and not re.search('http|@|[<>]|씨발|병신|새끼|존나|다송|지하|기택|죽|칼|살인',text):
                seen.add(text)
                yield text
                if len(seen)==30:return
        return
    for line in raw.splitlines():
        fields=line.split(',',5)
        if len(fields)!=6 or fields[1]!=code:continue
        text=fields[-1][1:-2].strip()
        if not 14<=len(text)<=94 or not re.search('[가-힣]{2}',text):continue
        if re.search(r'http|@|www|[<>\\]|\d{5}|시발|씨발|병신|새끼|존나|ㅅㅂ|좆|개같|지랄|ㅂㅅ',text):continue
        if text in seen:continue
        seen.add(text)
        yield text
        if len(seen)==30:return

def build():
    out=json.loads((root/'ko_feed.json').read_text('utf8')) if (root/'ko_feed.json').exists() else {}
    for code,mid in mapping.items():
        if mid in out:continue
        batch=list(select(code))
        assert len(batch)==30
        out[mid]=[]
        for text in batch:
            parts=[]
            for row in analyze(text,True)['sentences']:
                s=row['text']
                rule=risk(s)
                if not rule and re.search('결말|엔딩|마지막|반전|스포|죽음|죽는|죽인|죽고|정체|최후|흑막|범인|죽어|희생|사실은',s):
                    rule='결말·사건 언급 예방 가림'
                parts.append(dict(text=s,reaction=reaction(s),score=round(row['mixed'] if row.get('mixed') is not None else row['score'],4),boost=0,rule=rule,reason=rule or 'XLM-R 문장 점수'))
            out[mid].append(parts)
        print(mid,len(out[mid]),flush=True)
    for rows in out.values():
        for review in rows:
            for part in review:
                if re.search('결국|패배시킨|아버지였다|애비다|아빠입|가면.{0,3}벗|영이 되어|패대기|팽이가',part['text']):
                    part['reason']=part['rule']='사건 결과·관계 노출 예방 가림'
    (root/'ko_feed.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':build()
