import {useState,useRef} from 'react'
import Review from './Review'
import {ImageFilm,online} from './Cinema'
import {movies} from './data.json'
type Movie=typeof movies[number]
type Card=Movie&{reason:string}
type Turn={q:string,answer:string,evidence?:string[],cards?:Card[],generated?:boolean}
export function Assistant({film,open}:{film:Movie,open:(movie:Movie)=>void}){
 const [review,mode]=useState(false),[spoilers,allow]=useState(false),[q,set]=useState(''),[busy,wait]=useState(false)
 const [turns,history]=useState<Turn[]>([])
 const log=useRef<HTMLDivElement>(null)
 if(!online)return <p>AI 실험은 로컬 서버에서 이용할 수 있어요.</p>
 async function ask(question:string){
 if(busy||!question.trim())return
 wait(true);set('')
 const skip=turns.flatMap(t=>t.cards?.map(c=>c.imdb_id)||[])
 const previous=turns.filter(t=>t.generated).at(-1)?.q
 let response
 try{
 const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:film.imdb_id,q:question,spoilers,previous,skip})})
 if(!r.ok)throw Error()
 response=await r.json()
 }catch{response={answer:'응답을 가져오지 못했습니다. 서버 상태를 확인해 주세요.'}}
 history([...turns,{...response,q:question}]);wait(false)
 requestAnimationFrame(()=>{const el=log.current;if(el){el.scrollIntoView({block:'center'});el.scrollTop=el.scrollHeight}})
 }
 return <section className="ask"><div className="options">{['영화 대화','리뷰 검사'].map((t,i)=><button key={t} disabled={busy} aria-pressed={review===!!i} onClick={()=>mode(!!i)}>{t}</button>)}</div>
 {review?<Review compact id={film.imdb_id}/>:<>
 <label><input type="checkbox" disabled={busy} checked={spoilers} onChange={e=>{allow(e.target.checked);history([]);set('')}}/> 전체 줄거리 검색 허용 · 스포일러 포함</label>
 <p>{spoilers?'영어 원문을 검색해 Qwen3가 관련 구절을 선택합니다.':'보호 모드 · 영화 정보와 추천만 검색합니다.'} 모드를 바꾸면 대화가 초기화됩니다.</p>
 <div className="chatlog" ref={log} aria-live="polite">{turns.map((t,i)=><article key={i}>
 <div className="bubble">{t.q}</div><p>{t.answer}</p>
 {t.cards?.map(c=><button className="rec" key={c.imdb_id} onClick={()=>open(c)}><ImageFilm id={c.imdb_id}/><span><b>{c.title} · {c.year}</b><br/>{c.reason}<br/>이 작품으로 대화하기 ↗</span></button>)}
 {t.evidence&&<details><summary>검색 근거 · {film.imdb_id}</summary>{t.evidence.map((s,j)=><p key={j}>{s}</p>)}</details>}
 </article>)}</div>
 <div className="chips">{['감독은 누구야?',turns.some(t=>t.cards)?'다른 영화 추천':'비슷한 영화 추천',spoilers?'결말은 어떻게 돼?':'장르는?'].map(x=><button key={x} disabled={busy} onClick={()=>ask(x)}>{x}</button>)}</div>
 <form onSubmit={e=>{e.preventDefault();ask(q)}}><input aria-label="영화 질문" placeholder="영화에 대해 질문하기" maxLength={300} disabled={busy} value={q} onChange={e=>set(e.target.value)}/><button className="primary" disabled={!q.trim()||busy}>{busy?'검색 중…':'질문하기'}</button></form>
 </>}</section>
}
