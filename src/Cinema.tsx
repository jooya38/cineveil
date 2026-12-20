import {useState} from 'react'
import media from './media.json'
import Art from './Art'
export const online=location.protocol!=='file:'
export function meta(id:string){return media[id as keyof typeof media]}
export function ImageFilm({id,wide=false,variant=0}:{id:string,wide?:boolean,variant?:number}){
 const [error,fail]=useState(false)
 const key=wide?'background':'poster'
 return error?<Art wide={wide} variant={variant}/>:<img alt="" referrerPolicy="no-referrer" src={meta(id)?.[key]||'https://images.metahub.space/'+key+'/'+(wide?'medium':'small')+'/'+id+'/img'} onError={()=>fail(true)}/>
}
type Result={error?:string,answer?:string,evidence?:string[],sentences?:{text:string,score:number}[]}
export function Assistant({id}:{id:string}){
 const [review,mode]=useState(false),[spoilers,allow]=useState(false),[q,set]=useState(''),[busy,wait]=useState(false),[result,show]=useState<Result>({})
 if(!online)return <p>전체 영화 검색과 AI 실험은 로컬 서버에서 이용할 수 있어요.</p>
 async function ask(){
 wait(true);show({})
 try{const r=await fetch('/api/'+(review?'analyze':'ask'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,q,spoilers})});show(await r.json())}
 catch{show({error:'로컬 AI 서버가 응답하지 않습니다.'})}
 finally{wait(false)}
 }
 return <section className="ask"><div className="options">{['영화 질문','리뷰 검사'].map((t,i)=><button key={t} disabled={busy} aria-pressed={review===!!i} onClick={()=>{mode(!!i);set('');show({})}}>{t}</button>)}</div>
 {!review&&<label><input type="checkbox" disabled={busy} checked={spoilers} onChange={e=>{allow(e.target.checked);show({})}}/> 전체 줄거리 검색 허용 · 스포일러 포함</label>}
 <p>{review?'XLM-R · 문장별 진단용 점수 (최대 12문장)':'Qwen3 · '+(spoilers?'영어 줄거리 어휘 검색':'제목, 연도, 감독, 장르만 검색')}</p>
 <textarea disabled={busy} maxLength={review?2000:300} placeholder={review?'리뷰를 입력하세요':'이 영화의 감독은 누구야?'} value={q} onChange={e=>set(e.target.value)}/>
 <button className="primary" disabled={!q.trim()||busy} onClick={ask}>{busy?'분석 중…':review?'검사하기':'질문하기'}</button>
 <p aria-live="polite">{result.error||result.answer}</p>
 {result.evidence&&<details open><summary>검색 근거 · {id}</summary>{result.evidence.map((s,i)=><p key={i}>{s}</p>)}</details>}
 {result.sentences?.map((s,i)=><p key={i}>{s.score.toFixed(3)}　{s.text}</p>)}</section>
}
