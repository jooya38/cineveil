import {Assistant} from './Chat'
import Review from './Review'
import React,{useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Bookmark,Search,ArrowUpRight,X,FlaskConical,ArrowRight} from 'lucide-react'
import {ImageFilm,meta,online} from './Cinema'
import {movies,scores} from './data.json'
import './style.css'

const picks=[
 ['tt1375666','인셉션','꿈 현실'],['tt0816692','인터스텔라','우주 시간'],['tt6751668','기생충','계층 가족'],['tt0076759','스타워즈','우주'],['tt0848228','어벤져스','히어로']
]
type Movie=typeof movies[number]
const featured=picks.map(([id])=>movies.find(m=>m.imdb_id===id)!)
const title=(m:Movie)=>picks[featured.findIndex(f=>f.imdb_id===m.imdb_id)]?.[1]||m.title
const norm=(s:string)=>s.toLowerCase().replace(/[^가-힣a-z0-9]/g,'')
function Lab(){
 const [v,set]=useState(40)
 const tp=scores.filter(([s,y])=>s>=v/100&&y).length
 const fp=scores.filter(([s,y])=>s>=v/100&&!y).length
 return <main className="lab">
 <small>LAB　 /　 01　　 INCEPTION</small>
 <h1>감상은 남기고 사건만 가릴 수 있을까?</h1>
 <p>“결말이 슬펐다”는 감상이고, “해피엔딩이라 좋았다”는 결말까지 알려준다. 같은 감상 표현도 담고 있는 정보가 다르다.</p>
 <section><b>리뷰 전체로 학습한 XLM-R을 문장에 적용하면</b>
 <p>인셉션 리뷰 4건에서 나눈 66개 단위 중 14개를 스포일러로 검수했다. 저장된 모델 점수가 임계값 이상이면 가린다.</p>
 <label>가림 임계값　<strong>{(v/100).toFixed(2)}</strong>
 <input type="range" min="0" max="100" value={v} onChange={e=>set(+e.target.value)}/></label>
 <div className="options">{[5,10,40].map(n=><button key={n} aria-pressed={v===n} onClick={()=>set(n)}>{(n/100).toFixed(2)}</button>)}</div>
 <div className="stats" aria-live="polite">{[['잡은 스포일러',tp+' / 14'],['놓친 스포일러',14-tp],['잘못 가린 안전 문장',fp],['남은 문장',66-tp-fp]].map(([l,n])=><div key={l}>{l}<strong>{n}</strong></div>)}</div>
 <div className="grid" aria-hidden>{scores.map(([s,y],i)=><i key={i} className={s>=v/100?y?'hit':'over':y?'miss':''}/>)}</div>
 <div className="legend"><span>탐지</span><span>놓침</span><span>과잉 가림</span><span>안전 공개</span></div>
 <p>재현율 {(100*tp/14).toFixed(1)}%　 정밀도 {tp+fp?(100*tp/(tp+fp)).toFixed(1)+'%':'계산 불가'}</p>
 </section>
 <h2>앞 문장과 영화 지식이 필요한 이유</h2>
 <p>대명사 it이 가리키는 사건은 한 문장 안에 없을 수 있다. 다른 영화의 사건이 섞이면 구체적인 서술만으로 대상 영화의 스포일러인지 알기 어렵다.</p>
 <p>다음 실험에서는 같은 문장에 앞뒤 문맥을 붙이고, 해당 영화의 공개 소개와 전체 줄거리를 검색해 비교한다. 현재 수치는 기존 과제의 저장된 점수로 계산한 예비 결과다.</p>
 </main>
}
function App(){
 const [page,go]=useState('탐색'),[q,query]=useState(''),[m,select]=useState(featured[0])
 const [ids,save]=useState<string[]>(()=>JSON.parse(localStorage.getItem('cv-list')||'[]'))
 const dialog=useRef<HTMLDialogElement>(null)
 const toggle=(id:string)=>{localStorage.setItem('cv-film-'+id,JSON.stringify(m));const next=ids.includes(id)?ids.filter(i=>i!==id):[...ids,id];save(next);localStorage.setItem('cv-list',JSON.stringify(next))}
 const open=(film:Movie)=>{select(film);if(dialog.current){if(!dialog.current.open)dialog.current.showModal();dialog.current.scrollTop=0}}
 const [extra,results]=useState<Movie[]>([])
 React.useEffect(()=>{
  results([])
  if(!online||!q.trim()||page!=='탐색')return
  const ctrl=new AbortController()
  const timer=setTimeout(()=>fetch('/api/search?q='+encodeURIComponent(q),{signal:ctrl.signal}).then(r=>r.json()).then(results).catch(()=>{}),250)
  return ()=>{ctrl.abort();clearTimeout(timer)}
 },[q,page])
 const saved:Movie[]=page==='내 영화'?ids.filter(i=>!movies.some(f=>f.imdb_id===i)).map(i=>JSON.parse(localStorage.getItem('cv-film-'+i)||'null')).filter(Boolean):[]
 const list=movies.concat(saved).filter(f=>page==='내 영화'?ids.includes(f.imdb_id):norm([f.title,f.year,f.imdb_id,...(picks[featured.indexOf(f)]||[])].join(' ')).includes(norm(q))).concat(extra.filter(a=>!movies.some(b=>b.imdb_id===a.imdb_id)))
 return <><header><button className="logo" onClick={()=>{go('탐색');query('')}}>Cine<span>Veil</span></button><nav>{['탐색','내 영화',...(online?['리뷰 검사']:[]),'LAB'].map(t=><button key={t} aria-pressed={t===page} onClick={()=>go(t)}>{t==='LAB'&&<FlaskConical size={16}/>}{t}</button>)}</nav></header>
 {page==='리뷰 검사'?<main className='lab'><Review/></main>:page==='LAB'?<Lab/>:<>
 {page==='탐색'&&<div className="hero"><ImageFilm wide id={featured[0].imdb_id}/><div className="copy"><small>CINEVEIL　 /　 FEATURED FILM</small><h1>인셉션</h1><p>INCEPTION　 ·　 2010</p>
 <button className="primary" onClick={()=>open(featured[0])}>작품 보기 · AI 대화</button><button className="link" onClick={()=>go('LAB')}>문장 가림 실험 <ArrowUpRight size={18}/></button><button className="save" aria-label="인셉션 찜" aria-pressed={ids.includes(featured[0].imdb_id)} onClick={()=>toggle(featured[0].imdb_id)}><Bookmark size={19}/></button></div></div>}
 <main>{page==='탐색'&&<div className="search"><Search/><input type="search" value={q} onChange={e=>query(e.target.value)} placeholder="영화 제목, 연도 또는 IMDb ID 검색" aria-label="영화 검색"/></div>}
 {!q&&page==='탐색'&&<><h2>에디터스 픽</h2><div className="posters">{featured.map((f,i)=><button key={f.imdb_id} onClick={()=>open(f)}><ImageFilm variant={i} id={f.imdb_id}/><b>{title(f)}</b><small>{f.year}</small></button>)}</div></>}
 <h2>{page==='내 영화'?page:q?'검색 결과':'영화 목록'} <em>{list.length}</em></h2>
 {!list.length&&<p>{page==='내 영화'?'영화 상세에서 찜한 작품이 이곳에 표시됩니다.':'일치하는 작품이 없습니다. 영어 제목이나 개봉 연도로 검색해 보세요.'}</p>}
 {list.map(f=><button className="row" key={f.imdb_id} onClick={()=>open(f)}><span>{title(f)}</span>{f.year}<ArrowRight size={17}/></button>)}</main></>}
 <dialog ref={dialog}><div className="detail"><ImageFilm wide key={m.imdb_id} id={m.imdb_id}/></div><button aria-label="닫기" className="close" onClick={()=>dialog.current?.close()}><X/></button><small>{m.imdb_id}　 /　{m.year}</small><h2>{title(m)}</h2><p>{m.title} · 투표 {Number(m.vote_count).toLocaleString()}건</p>
 {meta(m.imdb_id)&&<><p>{meta(m.imdb_id).genres?.join(' · ')}　 {meta(m.imdb_id).runtime}</p><p>감독　{meta(m.imdb_id).director?.join(', ')}<br/>출연　{meta(m.imdb_id).cast?.join(', ')}</p><details><summary>작품 소개 · 영어</summary><p>{meta(m.imdb_id).description}</p></details></>}
 <button className="primary" onClick={()=>toggle(m.imdb_id)}>{ids.includes(m.imdb_id)?'찜 해제':'내 영화에 담기'}</button>
 {m.imdb_id===featured[0].imdb_id&&<button className="link" onClick={()=>{dialog.current?.close();go('LAB');window.scrollTo(0,0)}}>LAB 실험 보기 ↗</button>}<Assistant key={m.imdb_id} film={m} open={open}/><small>Artwork · Cinemeta / MetaHub</small></dialog>
 </>}
createRoot(document.getElementById('root')!).render(<App/>)
