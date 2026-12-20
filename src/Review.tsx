import {useState} from 'react'
import {Eye,EyeOff} from 'lucide-react'

type Sentence={text:string,score:number,context:number,truncated:boolean,contextTruncated:boolean}
export default function Review({compact=false}:{compact?:boolean}){
 const [text,set]=useState(''),[rows,update]=useState<Sentence[]>([])
 const [busy,wait]=useState(false),[error,warn]=useState(''),[threshold,choose]=useState(40)
 const [open,reveal]=useState<number[]>([])
 function edit(value:string){set(value);update([]);reveal([]);warn('')}
 async function run(){
   wait(true);warn('');reveal([]);update([])
   try{
    const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:text})})
    const data=await res.json()
    if(!res.ok||!data.sentences)throw Error(data.error||'분석 실패')
    update(data.sentences)
   }catch(e){warn(e instanceof Error?e.message:'서버 연결을 확인해 주세요.')}
   finally{wait(false)}
 }
 const cutoff=threshold/100
 return <div className="review">
 {!compact&&<><small>REVIEW CHECK　 /　 XLM-R</small><h1>리뷰에서 어떤 문장을 가릴까?</h1></>}
 <p>한국어 또는 영어 · 2,000자, 최대 12문장 · 문장 구분은 줄바꿈 또는 마침표와 공백</p>
 {!rows.length?<><div className="options">
 <button disabled={busy} onClick={()=>edit('The acting was excellent. In the end, the main character dies and his friend turns out to be the killer. I loved the soundtrack.')}>영어 예문</button>
 <button disabled={busy} onClick={()=>edit('연기가 정말 좋았다. 마지막에 주인공이 죽는다. 음악도 마음에 들었다.')}>한국어 예문</button></div>
 <textarea aria-label="검사할 리뷰" placeholder="리뷰를 입력해 주세요." maxLength={2000} disabled={busy} value={text} onChange={e=>edit(e.target.value)}/>
 <button className="primary" disabled={!text.trim()||busy} onClick={run}>{busy?'XLM-R 분석 중…':'검사하기'}</button>
 <p role="status">{busy?'첫 실행에는 모델을 불러오는 시간이 필요해요.':error}</p></>:
 <><div className="reviewTop"><b aria-live="polite">{rows.length}문장 중 {rows.filter(r=>r.score>=cutoff).length}개 가림 대상</b><button className="link" onClick={()=>edit(text)}>원문 수정</button></div>
 <label>가림 임계값　<strong>{cutoff.toFixed(2)}</strong>
 <input type="range" min="0" max="100" value={threshold} onChange={e=>{choose(+e.target.value);reveal([])}}/></label>
 {rows.map((r,i)=>{
 const hide=r.score>=cutoff,visible=open.includes(i)
 return <div className="sentence" key={i}>
 <small>문장 {i+1}　·　{hide?'가림 대상':'임계값 미만'}</small>
 {!hide||visible?<p>{r.text}</p>:null}
 {hide&&<button className="veil" onClick={()=>reveal(visible?open.filter(x=>x!==i):[...open,i])}>{visible?<EyeOff size={16}/>:<Eye size={16}/>}{visible?'다시 가리기':'가린 문장 보기'}</button>}
 <div className="meters">{[['문장 단독',r.score],...(rows.length>1?[['앞뒤 포함',r.context]]:[])].map(([label,n])=><div key={label}><span>{label}</span><meter min="0" max="1" value={+n}/>{(+n).toFixed(4)}</div>)}</div>
 {(r.truncated||r.contextTruncated)&&<p>256토큰을 초과해 {r.truncated?'문장과 ':''}문맥 뒷부분이 생략됐어요.</p>}
 </div>})}
 <p>가림은 문장 단독 점수로 결정합니다. 앞뒤 포함 점수는 이웃 문장을 한 개씩 붙인 구간 전체의 점수입니다. 어떤 문장이 원인인지는 이 수치만으로 알 수 없습니다.</p>
 <button className="link" onClick={()=>edit('')}>다른 리뷰 검사</button></>}
 <p className="caution">영어 IMDb 리뷰로 학습한 모델입니다. 한국어 검수 자료에서는 임계값 0.50에서 스포일러 14건을 모두 놓쳤습니다. 공개된 문장에도 스포일러가 있을 수 있어요.</p>
 </div>
}
