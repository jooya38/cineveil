import {Feed,LabRows} from './Feed'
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
 <LabRows v={v}/>
 <h2>앞 문장과 영화 지식이 필요한 이유</h2>
 <p>대명사 it이 가리키는 사건은 한 문장 안에 없을 수 있다. 다른 영화의 사건이 섞이면 구체적인 서술만으로 대상 영화의 스포일러인지 알기 어렵다.</p>
 <p>리뷰 검사에서는 같은 문장에 앞뒤 문맥을 붙이고, 해당 영화의 공개 소개와 전체 줄거리를 검색해 비교한다. 현재 수치는 기존 과제의 저장된 점수로 계산한 예비 결과다.</p>
 </main>
}
const demo=new URLSearchParams(location.search).get('demo')
function App(){
 const [page,go]=useState('탐색'),[q,query]=useState(''),[m,select]=useState(featured[0])
 const [ids,save]=useState<string[]>(()=>JSON.parse(localStorage.getItem('cv-list')||'[]'))
 const [tab,view]=useState(0)
 const [info,metadata]=useState<{titles:Record<string,string[]>,koCounts?:Record<string,number>,counts:Record<string,number>,intro:Record<string,string>}>({titles:{},counts:{},intro:{}})
 React.useEffect(()=>{if(online)fetch('/api/info').then(r=>r.json()).then(metadata).catch(()=>{})},[])
 const name=(x:Movie)=>info.titles[x.imdb_id]?.[0]||(x as Movie & {ko?:string}).ko||title(x)
 const [seen,mark]=useState<string[]>(()=>JSON.parse(localStorage.getItem('cv-seen')||'[]'))
 const dialog=useRef<HTMLDialogElement>(null)
 const toggle=(movie:Movie)=>{const id=movie.imdb_id;localStorage.setItem('cv-film-'+id,JSON.stringify(movie));const next=ids.includes(id)?ids.filter(i=>i!==id):[...ids,id];save(next);localStorage.setItem('cv-list',JSON.stringify(next))}
 const open=(film:Movie,to=0)=>{view(to);select(film);if(dialog.current){if(!dialog.current.open)dialog.current.showModal();dialog.current.scrollTop=0}}
 const [library,librarySet]=useState(false)
 const collection=library?seen:ids
 const [extra,results]=useState<Movie[]>([])
 React.useEffect(()=>{
  results([])
  if(!online||!q.trim()||page!=='탐색')return
  const ctrl=new AbortController()
  const timer=setTimeout(()=>fetch('/api/search?q='+encodeURIComponent(q),{signal:ctrl.signal}).then(r=>r.json()).then(items=>{if(!ctrl.signal.aborted)results(items)}).catch(()=>{}),250)
  return ()=>{ctrl.abort();clearTimeout(timer)}
 },[q,page])
 const saved:Movie[]=page==='내 영화'?collection.filter(i=>!movies.some(f=>f.imdb_id===i)).map(i=>JSON.parse(localStorage.getItem('cv-film-'+i)||'null')).filter(Boolean):[]
 const list=movies.concat(saved).filter(f=>page==='내 영화'?collection.includes(f.imdb_id):norm([...(info.titles[f.imdb_id]||[]),f.title,f.year,f.imdb_id,...(picks[featured.indexOf(f)]||[])].join(' ')).includes(norm(q))).concat(extra.filter(a=>!movies.some(b=>b.imdb_id===a.imdb_id)))
 const demos=[['reviews','06  리뷰'],['ko','07  한국어 검사'],['rag','08  RAG 근거'],['chat','09  영화 대화'],['lab','14  LAB']]
 if(demos.some(([key])=>key===demo))return <div className="present">
 <nav aria-label="시연 화면"><a href="/">CineVeil</a>{demos.map(([key,label])=><a key={key} href={'?demo='+key} aria-current={key===demo?'page':undefined}>{label}</a>)}</nav>
 {demo==='lab'?<Lab/>:<main className="lab"><h2>{name(m)} · {m.year}</h2>
 {demo==='reviews'?(info.counts[m.imdb_id]?<Feed ko={info.koCounts?.[m.imdb_id]||0} id={m.imdb_id} count={info.counts[m.imdb_id]}/>:<p>리뷰를 불러오는 중입니다.</p>):
 demo==='chat'?<Assistant key={m.imdb_id} film={m} open={f=>select(f)}/>:
 <Review key={demo} compact id={m.imdb_id} initial={demo==='ko'?'연기가 정말 좋았다. 마지막에 주인공이 죽는다. 음악도 마음에 들었다.':'코브는 팽이를 돌리고 아이들을 만나러 간다. 마지막에 주인공이 죽는다.'}/>}</main>}
 </div>
 return <><header><button className="logo" onClick={()=>{go('탐색');query('')}}>Cine<span>Veil</span><small>06</small></button><nav>{['탐색','내 영화',...(online?['리뷰 검사']:[]),'LAB'].map(t=><button key={t} aria-pressed={t===page} onClick={()=>go(t)}>{t==='LAB'&&<FlaskConical size={16}/>}{t}</button>)}</nav></header>
 {page==='리뷰 검사'?<main className='lab'><Review/></main>:page==='LAB'?<Lab/>:<>
 {page==='탐색'&&<div className="hero"><ImageFilm wide id={featured[0].imdb_id}/><div className="copy"><small>CINEVEIL　 /　 FEATURED FILM</small><h1>인셉션</h1><p>INCEPTION　 ·　 2010</p>
 <button className="primary" onClick={()=>open(featured[0])}>작품 보기</button><button className="link" onClick={()=>go('LAB')}>문장 가림 실험 <ArrowUpRight size={18}/></button><button className="save" aria-label="인셉션 찜" aria-pressed={ids.includes(featured[0].imdb_id)} onClick={()=>toggle(featured[0])}><Bookmark size={19}/></button></div></div>}
 <main>{page==='탐색'&&<div className="search"><Search/><input type="search" value={q} onChange={e=>query(e.target.value)} placeholder="한글·영문 제목, 연도, IMDb ID 검색" aria-label="영화 검색"/></div>}
 {!q&&page==='탐색'&&<><h2>에디터스 픽</h2><div className="posters">{featured.map((f,i)=><button key={f.imdb_id} onClick={()=>open(f)}><ImageFilm variant={i} id={f.imdb_id}/><b>{name(f)}</b><small>{f.year}</small></button>)}</div></>}
 {page==='내 영화'&&<div className="chips"><button aria-pressed={!library} onClick={()=>librarySet(false)}>찜한 영화</button><button aria-pressed={library} onClick={()=>librarySet(true)}>본 영화</button></div>}<h2>{page==='내 영화'?page:q?'검색 결과':'영화 목록'} <em>{list.length}</em></h2>
 {!list.length&&<p>{page==='내 영화'?'영화 상세에서 작품을 추가하면 이곳에 표시됩니다.':'검색 결과가 없어요. 한글 별칭이 없는 작품은 영어 제목이나 연도로 찾아보세요.'}</p>}
 {list.map(f=><button className="row" key={f.imdb_id} onClick={()=>open(f)}><span>{name(f)}</span>{info.counts[f.imdb_id]&&<small>리뷰 {info.counts[f.imdb_id]}</small>}{f.year}<ArrowRight size={17}/></button>)}</main></>}
 <dialog ref={dialog} className="filmDialog">
 <div className="detail"><ImageFilm wide key={m.imdb_id} id={m.imdb_id}/></div>
 <button aria-label="닫기" className="close" onClick={()=>dialog.current?.close()}><X/></button>
 <div className="reviewTop"><h2>{name(m)}</h2><button className="primary" aria-pressed={ids.includes(m.imdb_id)} onClick={()=>toggle(m)}><Bookmark size={17}/>{ids.includes(m.imdb_id)?'찜 해제':'찜하기'}</button></div>
 <p>{m.title}　·　{m.year}　·　{m.imdb_id}</p>
 <div className="chips"><button onClick={()=>{const id=m.imdb_id;const a=seen.includes(id)?seen.filter(x=>x!==id):[...seen,id];localStorage.setItem('cv-film-'+id,JSON.stringify(m));localStorage.setItem('cv-seen',JSON.stringify(a));mark(a)}}>{seen.includes(m.imdb_id)?'✓ 관람 완료':'본 영화에 추가'}</button>
 {m.imdb_id===featured[0].imdb_id&&<button onClick={()=>{dialog.current?.close();go('LAB');window.scrollTo(0,0)}}>LAB 실험 보기 ↗</button>}</div>
 {info.intro[m.imdb_id]&&<p>{info.intro[m.imdb_id]}</p>}
 {meta(m.imdb_id)&&<details key={m.imdb_id}><summary>상세 정보</summary><p>{meta(m.imdb_id).genres?.join(' · ')}　 {meta(m.imdb_id).runtime}<br/>감독　{meta(m.imdb_id).director?.join(', ')}<br/>출연　{meta(m.imdb_id).cast?.join(', ')}</p></details>}
 <nav className="tabs">{['리뷰','영화 대화','리뷰 검사'].map((x,i)=><button key={x} aria-pressed={tab===i} onClick={()=>view(i)}>{x}</button>)}</nav>
 <div key={m.imdb_id}><div hidden={tab!==0}><Feed ko={info.koCounts?.[m.imdb_id]||0} id={m.imdb_id} count={info.counts[m.imdb_id]||0}/></div>
 <div hidden={tab!==1}><Assistant film={m} open={f=>open(f,1)}/></div>
 <div hidden={tab!==2}><Review compact id={m.imdb_id}/></div></div>
 <small>Artwork · Cinemeta / MetaHub</small></dialog>
 </>}
createRoot(document.getElementById('root')!).render(<App/>)
