import {useState,useEffect} from 'react'
import {scores} from './data.json'
type Part={reaction?:boolean,text:string,score:number,boost:number,reason:string,rule?:string}
function Inline({text,hidden,tip}:{text:string,hidden:boolean,tip:string}){
 const [show,set]=useState(false)
 return <span title={tip}>{(!hidden||show)&&text}{hidden&&<button className="inline" aria-expanded={show} onClick={()=>set(!show)}>{show?'다시 가리기':'스포 보기'}</button>}{' '}</span>
}
export function Feed({id,count,ko}:{id:string,count:number,ko:number}){
 const [lang,setLang]=useState('ko')
 const korean=ko>0&&(lang==='ko'||ko===count)
 if(!count)return <p>이 작품에 연결된 리뷰가 없어요. 직접 쓴 리뷰는 리뷰 검사에서 분석할 수 있어요.</p>
 return <><div className="reviewTop"><h3>관객 리뷰 · {count}건</h3><select aria-label="리뷰 언어" value={korean?'ko':'en'} onChange={e=>setLang(e.target.value)}><option value="ko" disabled={!ko}>한국어 ({ko})</option><option value="en" disabled={ko===count}>영어 ({count-ko})</option></select></div>
 <Reviews key={id+String(korean)} id={id} count={korean?ko:count-ko} korean={korean}/></>
}
function Reviews({id,count,korean}:{id:string,count:number,korean:boolean}){
 const [items,store]=useState<Part[][]>([]),[level,change]=useState(1),[amount,more]=useState(5),[error,fail]=useState(false)
 const limit=[.65,.4,.1][level]
 useEffect(()=>{
  let stop=false;const ctrl=new AbortController()
  async function run(){
   for(let i=items.length;i<Math.min(count,amount);i++){
    try{
     const res=await fetch('/api/reviews?id='+id+'&i='+i+(korean?'&lang=ko':''),{signal:ctrl.signal})
     if(!res.ok)throw Error()
     const data=await res.json()
     if(!data.length)throw Error()
     if(!stop)store(existing=>[...existing,data])
    }catch{if(!stop)fail(true);break}
   }
  }
  run()
  return ()=>{stop=true;ctrl.abort()}
 },[id,amount,count])
 if(!count)return <p>이 작품은 현재 IMDb 리뷰 표본에 없어요. 직접 쓴 리뷰는 리뷰 검사에서 분석할 수 있어요.</p>
 const hide=(s:Part)=>Boolean(s.rule)||(!s.reaction&&s.score+s.boost>=limit)||(level===2&&/twist|ending|spoiler|결말|반전|마지막|결국|스포/i.test(s.text))
 return <div className="feed"><div className="reviewTop"><b>{korean?'네이버 한국어 원문':'IMDb 영어 원문'} · {count}건</b><select aria-label="보호 강도" value={level} onChange={e=>change(+e.target.value)}><option value={0}>가볍게</option><option value={1}>일반 보호</option><option value={2}>엄격하게</option></select></div>
 <p>{korean?'한영 혼합 XLM-R + 사건 표현 규칙 · ':''}임계값 {limit.toFixed(2)} · 엄격 모드는 반전·결말 언급도 가려요. 모델이 놓친 내용이 있을 수 있어요.</p>
 {items.map((review,i)=><article key={i+'-'+level}><small>리뷰 {i+1}　·　{review.length}문장　·　{review.filter(hide).length}개 가림</small><div>{review.map((s,j)=><Inline key={j} hidden={hide(s)} text={s.text} tip={s.reason+' · '+s.score.toFixed(2)}/>)}</div></article>)}
 {error?<button onClick={()=>{fail(false);more(amount+1)}}>불러오기 실패 · 다시 시도</button>:items.length<Math.min(count,amount)?<p role="status">실제 리뷰를 문장별로 분석하고 있어요…</p>:items.length<count&&<button className="link" onClick={()=>more(amount+5)}>리뷰 더 보기</button>}
 </div>
}
type LabPart={text:string,group:string,boost:number,adapted:number,reason:string}
export function LabRows({v}:{v:number}){
 const [data,set]=useState<any>(null)
 const [mode,select]=useState(0)
 useEffect(()=>{fetch('/api/lab').then(r=>r.json()).then(set).catch(()=>{})},[])
 if(!data)return null
 const rows:LabPart[]=data.rows
 const adjusted=(idx:number,j:number)=>j===0?scores[idx][0]:j===1?rows[idx].adapted:Math.min(1,scores[idx][0]+rows[idx].boost)
 const modes=['기존 XLM-R','추가 학습','XLM-R + RAG']
 return <><h2>어디를 가렸을까?</h2>
 {rows[0]?.adapted!=null&&<><p>위 그래프는 기존 모델의 기준선입니다. 아래에서 비교할 모델을 선택하세요. 임계값은 두 화면에 함께 적용됩니다.</p>
 <div className="bench">{modes.map((label,j)=>{
 const selected=scores.filter((_,i)=>adjusted(i,j)>=v/100)
 const tp=selected.filter(x=>x[1]).length
 return <button key={label} onClick={()=>select(j)} aria-pressed={mode===j}><b>{label}</b><strong>F1 {(2*tp/(14+selected.length)).toFixed(3)}</strong><span>탐지 {tp}/14 · 과잉 가림 {selected.length-tp}</span></button>})}</div></>}<p>위 임계값을 바꾸면 리뷰별 가림 수가 달라집니다. 검수 라벨과 비교하려면 오류 분석을 펼쳐 보세요. 놓친 스포일러가 원문에 포함되어 있습니다.</p>
 {[...new Set(rows.map(r=>r.group))].map(group=>{
 const entries=rows.map((x,i)=>({...x,s:adjusted(i,mode),y:scores[i][1]})).filter(x=>x.group===group)
 const hidden=entries.filter(e=>e.s>=v/100)
 return <details className="labrow" key={group}><summary>리뷰 {group}　·　{entries.length}개 단위　·　{hidden.length}개 가림　·　{entries.filter(e=>e.y&&e.s<v/100).length}개 놓침</summary>
 <div>{entries.map((e,i)=><Inline key={mode+'-'+v+'-'+i} text={e.text} hidden={e.s>=v/100} tip={e.s.toFixed(3)}/>)}</div>
 <details><summary>오류 분석 · 검수 라벨 및 원문 공개</summary>{entries.map((e,i)=><p key={i}><small>{e.s.toFixed(3)} · {e.s>=v/100?e.y?'탐지':'과잉 가림':e.y?'놓침':'안전 공개'}</small><br/>{e.text}{mode===2&&<small>　{e.reason} +{e.boost.toFixed(2)}</small>}</p>)}</details>
 </details>})}
 {data.prior&&<section><b>추가 학습이 문장 판별에 도움이 됐을까?</b><p>기존 영화 리뷰 30건으로 분류층만 추가 학습했습니다. 가림 임계값은 0.40입니다. 아래는 RAG를 제외한 비교입니다.</p>
 {['inception','ko'].map((k,i)=><div key={k}><b>{i?'한국어 리뷰 48건':'인셉션 66개 단위'}</b>{['baseline','adapted'].map((field,j)=>{const m=data.prior[k][field];return <p key={field}>{j?'추가 학습':'기존 모델'}　탐지 {m.tp}/{m.positive} · 과잉 가림 {m.detected-m.tp} · F1 {m.f1.toFixed(3)}</p>})}</div>)}
 <p>리뷰 전체에 붙인 라벨로 학습해도 문장 단위 탐지가 개선되지 않았습니다. 기존 모델을 기본으로 유지했습니다.</p></section>}
 {data.cross?.new_ko?.mixed&&<section><b>영어와 한국어 120문장 검수 결과</b><p>애매 19건을 제외하고 영화별로 나눴어요. 영어 36건과 한국어 33건으로 분류층을 학습하고 영어 17건과 한국어 15건으로 평가했어요. 기존 한국어 48건도 별도로 비교했어요.</p><p>신규 한국어는 사건 표현 규칙에 걸린 문장을 우선 뽑았어요. 한국어 리뷰에는 혼합 모델과 보완 규칙을 적용해요. 아래 수치는 규칙을 제외한 비교예요.</p></section>}
 {data.cross&&['english','previous_ko','new_ko'].map(key=>data.cross[key]&&<section key={key}><b>{key==='english'?'영어 평가 문장':key==='previous_ko'?'기존 한국어 평가 자료':'신규 한국어 평가 문장'}</b>{['base','english','mixed'].map((k,i)=>{const m=data.cross[key][k];return m&&<p key={k}>{['기존 모델','영어 추가 학습','영어와 한국어 추가 학습'][i]}　평가 {m.n}건 · 탐지 {m.tp}/{m.positive} · 과잉 가림 {m.detected-m.tp} · F1 {m.f1.toFixed(3)}</p>})}<p>문장 단독 판정 · 임계값 0.40 · 검색과 규칙 제외</p></section>)}
 {data.metrics&&!data.cross?.english&&<section><b>신규 문장 검수 실험 · 학습 {data.metrics.train}건</b>{['baseline','adapted'].map((k,i)=><p key={k}>{i?'추가 학습':'기존 모델'} · 탐지 {data.metrics[k].tp}/{data.metrics[k].positive} · F1 {data.metrics[k].f1.toFixed(3)}</p>)}</section>}
 </>
}
