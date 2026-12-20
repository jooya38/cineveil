// Public demo with an optional, restricted inference gateway.
const liveEndpoint=''
function liveStatus(msg){
 const el=document.getElementById('live-status')
 if(el)el.textContent=msg
}
const offlineNote='저장된 시연 · 리뷰 324건과 인셉션 예문 3개를 이용할 수 있어요. 실시간 서버 연결이 필요해요.'
if(liveEndpoint)window.addEventListener('DOMContentLoaded',async()=>{
 try{
  const r=await original(liveEndpoint+'/health',{signal:AbortSignal.timeout(6000)})
  if(!r.ok||!(await r.json()).live)throw Error()
  liveStatus('실시간 서버 연결됨 · 리뷰 검사와 영화 질문을 서버로 보내요. 개인정보를 입력하지 마세요. 리뷰 목록은 사전 분석 결과예요.')
 }catch{liveStatus(offlineNote)}
})
const original=window.fetch.bind(window)
const ready=original('/sample.json').then(r=>r.json())
const normalize=s=>s.toLowerCase().replace(/[^가-힣a-z0-9]/g,'')
window.fetch=async function(input,options={}){
 if(typeof input!=='string'||!input.startsWith('/api/'))return original(input,options)
 const data=await ready
 const {rows,examples,lab,info,reviews,endings}=data
 const url=new URL(input,'http://localhost'),args=url.searchParams
 const send=x=>new Response(JSON.stringify(x),{headers:{'Content-Type':'application/json'}})
 if(url.pathname==='/api/info')return send(info)
 if(url.pathname==='/api/lab')return send(lab)
 if(url.pathname==='/api/reviews')return send(args.get('lang')==='ko'?data.koFeed[args.get('id')]?.[args.get('i')]||[]:reviews[args.get('id')+'-'+args.get('i')]||[])
 if(url.pathname==='/api/search'){
  const key=normalize(args.get('q')||'')
  return send(rows.filter(m=>[m.title,m.ko,m.year,m.imdb_id,...(info.titles[m.imdb_id]||[])].some(v=>normalize(v).includes(key))).slice(0,40))
 }
 const {id,q,spoilers,skip=[]}=JSON.parse(options.body)
 if(liveEndpoint&&['/api/analyze','/api/ask'].includes(url.pathname)){
  try{
   const r=await original(liveEndpoint+url.pathname,{...options,signal:AbortSignal.timeout(100000),credentials:'omit',referrerPolicy:'no-referrer'})
   if(r.status===429)return send({error:'요청이 몰렸어요. 잠시 뒤 다시 검사해 주세요.',answer:'요청이 몰렸어요. 잠시 뒤 다시 질문해 주세요.'})
   if(!r.ok)throw Error()
   const result=await r.json()
   liveStatus('실시간 처리 · 리뷰 검사와 영화 질문을 서버로 보내요. 개인정보를 입력하지 마세요. 리뷰 목록은 사전 분석 결과예요.')
   return send(result)
  }catch{liveStatus(offlineNote)}
 }
 if(url.pathname==='/api/analyze')return send(id==='tt1375666'&&Object.hasOwn(examples,q)?examples[q]:{error:'실시간 서버에 연결하지 못했어요. 다시 시도하거나 인셉션 예문을 선택해 주세요.'})
 const film=rows.find(x=>x.imdb_id===id)
 if(!film)return send({answer:'이 영화는 공개 시연의 검색 범위에 없어요.'})
 const {ko,genre,directors,category,year}=film
 const evidence=[film.title+' · '+id,directors,genre,year]
 function answer(s){return send({answer:s,evidence})}
 if(/추천|비슷|다른 영화|유사|더 보여/.test(q)){
  const g=genre.split(', ').filter(Boolean)
  const cards=rows.filter(c=>c.imdb_id!==id&&!skip.includes(c.imdb_id)).map(c=>{
   const h=c.genre.split(', '),shared=g.filter(x=>h.includes(x))
   const same=Boolean(directors&&c.directors===directors)
   const score=shared.length/new Set([...g,...h]).size+(same?.42:0)+Math.log1p(Number(c.vote_count)||0)*.027
   return {...c,score,match:shared.length||same,reason:same?'같은 감독 · '+directors:'공통 장르 · '+shared.slice(0,2).join(', ')}
  }).filter(c=>c.match).sort((a,b)=>b.score-a.score).slice(0,3)
  return send({answer:cards.length?'《'+ko+'》와 장르나 감독이 겹치는 영화 중 《'+cards[0].ko+'》부터 추천해요. 카드에서 다른 작품도 살펴보세요.':'다른 추천 후보가 없어요.',cards,evidence})
 }
 if(/결말|반전|죽|범인|정체|마지막/.test(q))return answer(spoilers?(endings[id]||'이 작품은 확인한 결말 자료가 없어요.'):'보호 모드에서는 결말을 알려드리지 않아요.')
 if(/감독|연출/.test(q)&&directors)return answer('《'+ko+'》의 연출은 '+directors+' 감독이 맡았어요.')
 if(/장르/.test(q))return answer('이 영화는 '+category+' 장르로 분류돼요.')
 if(/언제|개봉|년도|몇 년/.test(q))return answer('개봉 연도는 '+year+'년이에요.')
 if(/줄거리|소개|어떤 영화|요약|내용/.test(q))return answer(info.intro[id]||'《'+ko+'》는 '+year+'년에 나온 '+category+' 영화예요. 확인한 한국어 소개는 아직 없어요.')
 return answer('시연 자료에서 답을 찾기 어려워요. 감독이나 개봉 연도, 비슷한 작품을 물어봐 주세요.')
}
