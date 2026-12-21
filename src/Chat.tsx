import {useState,useRef} from 'react'

import {ImageFilm,online} from './Cinema'
import {movies} from './data.json'
type Movie=typeof movies[number]
type Card=Movie&{reason:string,ko:string}
type Turn={q:string,answer:string,evidence?:string[],cards?:Card[],generated?:boolean}
export function Assistant({film,open}:{film:Movie,open:(movie:Movie)=>void}){
 const [spoilers,allow]=useState(false),[q,set]=useState(''),[busy,wait]=useState(false)
 const key='cineveil:chat:v2:'+film.imdb_id
 const legacy=()=>[false,true].flatMap(mode=>JSON.parse(localStorage.getItem('cineveil:chat:'+film.imdb_id+mode)||'[]') as Turn[])
 const read=(mode:boolean):Turn[]=>JSON.parse(localStorage.getItem(key+mode)||'[]')
 const [turns,history]=useState<Turn[]>(()=>read(false))
 function save(next:Turn[]){history(next);try{localStorage.setItem(key+spoilers,JSON.stringify(next))}catch{}}
 const log=useRef<HTMLDivElement>(null)
 if(!online)return <p>AI 실험은 로컬 서버에서 이용할 수 있어요.</p>
 async function ask(question:string){
 if(busy||!question.trim())return
 wait(true);set('')
 const skip=turns.flatMap(t=>t.cards?.map(c=>c.imdb_id)||[])
 const previous=turns.at(-1)?.q
 const lastCards=turns.filter(x=>x.cards?.length).at(-1)?.cards||[]
 const order=lastCards.length&&!/인물|캐릭터|사람/.test(question)&&question.match(/^(첫|두|세|1|2|3)\s*(?:번째|번|째)\s*(?:영화|작품)?(?:의|는|은)?\s*/)
 const picked=order?lastCards[['첫두세'.indexOf(order[1]),'123'.indexOf(order[1])].reduce((x,y)=>Math.max(x,y))]:undefined
 if(order&&!picked){save([...turns,{q:question,answer:'해당 번호의 추천 작품이 없어요. 추천 목록에서 작품을 선택해 주세요.'}]);wait(false);return}
 let response
 try{
 const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:picked?.imdb_id||film.imdb_id,q:order?question.slice(order[0].length):question,spoilers,previous,skip})})
 if(!r.ok)throw Error()
 response=await r.json()
 if(picked)response.answer='《'+(picked.ko||picked.title)+'》에 대한 답변입니다. '+response.answer
 }catch{response={answer:'응답을 가져오지 못했습니다. 서버 상태를 확인해 주세요.'}}
 save([...turns,{...response,q:question}]);wait(false)
 requestAnimationFrame(()=>{const el=log.current;if(el){el.scrollIntoView({block:'center'});el.scrollTop=el.scrollHeight}})
 }
 return <section className="ask">
 <div className="reviewTop"><b>이 영화에 관해 물어보세요</b><button disabled={busy} onClick={()=>save([])}>기록 지우기</button></div>
  <label><input type="checkbox" disabled={busy} checked={spoilers} onChange={e=>{allow(e.target.checked);history(read(e.target.checked));set('')}}/> 사건과 결말까지 검색 허용 · 스포일러 주의</label>
 <p>{spoilers?'줄거리에서 근거를 찾습니다. 결말이 포함될 수 있어요.':'보호 모드 · 영화 정보와 검수한 인물·배경만 소개해요. 리뷰는 답변에 쓰지 않아요.'} 작품과 보호 모드별로 이 브라우저에 대화가 저장됩니다.</p>
 <div className="chatlog" ref={log} aria-live="polite">{turns.map((t,i)=><article key={i}>
 <div className="bubble">{t.q}</div><p>{t.answer}</p>
 {t.cards?.map(c=><button className="rec" key={c.imdb_id} onClick={()=>open(c)}><ImageFilm id={c.imdb_id}/><span><b>{c.ko||c.title} · {c.year}</b><br/>{c.reason}<br/>이 작품으로 대화하기 ↗</span></button>)}
 {t.evidence?.length&&<details><summary>검색 근거 보기 · {t.evidence.length}개 항목</summary>{t.evidence.map((s,j)=><p key={j}>{s}</p>)}</details>}
 </article>)}</div>
 {busy&&<p role="status">영화 자료에서 근거를 찾고 있어요…</p>}<div className="chips">{['등장인물은 누구야?','출연진은 누구야?','줄거리를 알려줘',...(film.imdb_id==='tt1375666'?['코브와 아서는 무슨 사이야?']:[]),'제작비와 평점은?','다른 감독의 비슷한 영화는?','감독은 누구야?',turns.some(t=>t.cards)?'다른 영화 추천':'비슷한 영화 추천',spoilers?'결말은 어떻게 돼?':'장르는?'].map(x=><button key={x} disabled={busy} onClick={()=>ask(x)}>{x}</button>)}</div>
 {spoilers&&legacy().length>0&&<details><summary>이전 버전 대화 · 스포일러 및 잘못된 추천 포함 가능</summary>{legacy().map((t,i)=><article key={i}><b>{t.q}</b><p>{t.answer}</p></article>)}</details>}
 <form onSubmit={e=>{e.preventDefault();ask(q)}}><input aria-label="영화 질문" placeholder="영화에 대해 질문하기" maxLength={300} disabled={busy} value={q} onChange={e=>set(e.target.value)}/><button className="primary" disabled={!q.trim()||busy}>{busy?'검색 중…':'질문하기'}</button></form>
 </section>
}
