import {useState} from 'react'
import {Eye,EyeOff} from 'lucide-react'

type Sentence={mixed?:number|null,reaction?:boolean,rule?:string,adapted:number|null,boost:number,reason:string,reference:boolean,hit?:{expanded:boolean,lexical:number,quote:string,similarity:number,public:number|null,position:number},text:string,score:number,context:number,truncated:boolean,contextTruncated:boolean}
export default function Review({compact=false,id,initial=''}:{compact?:boolean,id?:string,initial?:string}){
 const [film,pick]=useState(id||'tt1375666'),[hybrid,combine]=useState(true)
 const [tuned,adapt]=useState('auto')
 const base=(r:Sentence)=>tuned==='auto'?(r.mixed??r.score):tuned==='en'?(r.adapted??r.score):r.score
 const value=(r:Sentence)=>Math.min(1,base(r)+(hybrid?r.boost:0))
 const [engine,device]=useState('')
 const [text,set]=useState(initial),[rows,update]=useState<Sentence[]>([])
 const [busy,wait]=useState(false),[error,warn]=useState(''),[threshold,choose]=useState(40)
 const [open,reveal]=useState<number[]>([])
 function edit(value:string){set(value);update([]);reveal([]);warn('')}
 async function run(){
   wait(true);warn('');reveal([]);update([])
   try{
    const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:text,id:film})})
    const data=await res.json()
    if(!res.ok||!data.sentences)throw Error(data.error||'분석 실패')
    device(data.engine||'');update(data.sentences)
   }catch(e){warn(e instanceof Error?e.message:'서버 연결을 확인해 주세요.')}
   finally{wait(false)}
 }
 const cutoff=threshold/100
 const masked=(r:Sentence)=>Boolean(hybrid&&r.rule)||(!(hybrid&&r.reaction)&&value(r)>=cutoff)
 return <div className="review">
 {!compact&&<><small>REVIEW CHECK　 /　 XLM-R</small><h1>리뷰에서 어떤 문장을 가릴까?</h1></>}
 {!compact&&<label>비교할 영화　<select disabled={busy||!!rows.length} value={film} onChange={e=>pick(e.target.value)}>
 {Object.entries({tt1375666:'인셉션',tt0816692:'인터스텔라',tt6751668:'기생충',tt0076759:'스타워즈 IV',tt0848228:'어벤져스'}).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>}
 <p>한국어 또는 영어 · 2,000자, 최대 12문장 · 문장 구분은 줄바꿈 또는 마침표와 공백</p>
 {!rows.length?<><div className="options">
 <button disabled={busy} onClick={()=>edit('The acting was excellent. In the end, the main character dies and his friend turns out to be the killer. I loved the soundtrack.')}>영어 예문</button>
 <button disabled={busy} onClick={()=>edit('연기가 정말 좋았다. 마지막에 주인공이 죽는다. 음악도 마음에 들었다.')}>한국어 예문</button></div>
 {film==='tt1375666'&&<button className="link" disabled={busy} onClick={()=>edit("The acting was excellent. Cobb fled the U.S., leaving his children behind. I loved the soundtrack.")}>인셉션 근거 비교 예문 · 사건 포함</button>}
 <textarea aria-label="검사할 리뷰" placeholder="리뷰를 입력해 주세요." maxLength={2000} disabled={busy} value={text} onChange={e=>edit(e.target.value)}/>
 <button className="primary" disabled={!text.trim()||busy} onClick={run}>{busy?'모델 분석 중…':'검사하기'}</button>
 <p role="status">{busy?'첫 실행에는 모델을 불러오는 시간이 필요해요.':error}</p></>:
 <><div className="reviewTop"><b aria-live="polite">{rows.length}문장 중 {rows.filter(r=>masked(r)).length}개 가림 대상{engine?' · '+engine+' 실시간':''}</b><button className="link" onClick={()=>edit(text)}>원문 수정</button></div>
 <div className="options">{['XLM-R 단독','XLM-R + RAG'].map((x,i)=><button key={x} aria-pressed={hybrid===!!i} onClick={()=>{combine(!!i);reveal([])}}>{x}</button>)}</div>
 <label>분류 모델　<select value={tuned} onChange={e=>{adapt(e.target.value);reveal([])}}><option value="auto">{rows.some(r=>r.mixed!=null)?'자동 · 한국어 혼합 학습 / 영어 기존':'자동 · 기존 모델'}</option><option value="base">기존 모델</option>{rows[0].adapted!=null&&<option value="en">영어 추가 학습</option>}</select></label>
 <label>가림 임계값　<strong>{cutoff.toFixed(2)}</strong>
 <input type="range" min="0" max="100" value={threshold} onChange={e=>{choose(+e.target.value);reveal([])}}/></label>
 {rows.map((r,i)=>{
 const hide=masked(r),visible=open.includes(i)
 return <div className="sentence" key={i}>
 <small>문장 {i+1}　·　{hide?'가림 대상':hybrid&&r.reaction?'감탄·감상 단독 표현':'임계값 미만'}</small>
 {!hide||visible?<p>{r.text}</p>:null}
 {hide&&<button className="veil" onClick={()=>reveal(visible?open.filter(x=>x!==i):[...open,i])}>{visible?<EyeOff size={16}/>:<Eye size={16}/>}{visible?'다시 가리기':'가린 문장 보기'}</button>}
 <div className="meters">{[['기존 단독',r.score],...(r.adapted!=null?[['영어 학습',r.adapted]]:[]),...(r.mixed!=null?[['한영 혼합',r.mixed]]:[]),['결합 점수',Math.min(1,base(r)+r.boost)],...(rows.length>1?[['기존 문맥',r.context]]:[])].map(([label,n])=><div key={label}><span>{label}</span><meter min="0" max="1" value={+n}/>{(+n).toFixed(4)}</div>)}</div>
 {r.rule&&<p className='rule'>한국어 보호 규칙 · {r.rule} {hybrid?'→ 별도 가림':'· 단독 모드에서는 제외'}</p>}<p>{r.reason}　+{r.boost.toFixed(2)}{r.reference?' · 앞 문장 참조':''}</p>
 {r.hit&&<details key={String(hybrid)+threshold}><summary>검색 근거 보기 · 줄거리 노출 주의</summary><p>{film} · 전체 줄거리 #{r.hit.position} · 의미 {r.hit.similarity.toFixed(3)} · 어휘 {r.hit.lexical.toFixed(3)}{r.hit.expanded?" · 한영 검색어 확장":""}<br/>공개 소개 유사도 {r.hit.public?.toFixed(3)??'자료 없음'}</p><blockquote>{r.hit.quote}</blockquote></details>}
 {(r.truncated||r.contextTruncated)&&<p>256토큰을 초과해 {r.truncated?'문장과 ':''}문맥 뒷부분이 생략됐어요.</p>}
 </div>})}
 <p>결합 점수는 실험용으로 XLM-R 점수에 사건 근거 가중치(0, 0.22, 0.40)를 더한 값입니다. 확률이 아닙니다. 결합 모드에서는 명시적인 죽음·결말 표현도 별도 규칙으로 가립니다. 앞뒤 포함 점수는 이웃 문장을 한 개씩 붙인 구간 전체의 점수입니다. 어떤 문장이 원인인지는 이 수치만으로 알 수 없습니다.</p>
 <button className="link" onClick={()=>edit('')}>다른 리뷰 검사</button></>}
 <p className="caution">기본 설정은 한국어 문장에 한영 혼합 분류층을 적용해요. 결합 모드에서는 단독 감탄 표현을 예외 처리해요. 공개된 문장에도 스포일러가 있을 수 있어요.</p>
 </div>
}
