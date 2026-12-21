// Public demo with an optional, restricted inference gateway.
const liveEndpoint=''
const cloud=liveEndpoint.endsWith('.hf.space')
async function inferCloud(path,options){
 const signal=AbortSignal.timeout(180000)
 const payload={...JSON.parse(options.body),task:path.split('/').pop()}
 const api=liveEndpoint+'/gradio_api/call/cineveil'
 const post=await original(api,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data:[JSON.stringify(payload)]}),credentials:'omit',signal})
 if(!post.ok)return post
 const {event_id}=await post.json()
 if(!event_id)throw Error('Missing Gradio request ID')
 const stream=await original(api+'/'+encodeURIComponent(event_id),{signal,credentials:'omit'})
 if(!stream.ok)return stream
 const messages=(await stream.text()).split(/\r?\n\r?\n/)
 for(const block of messages){
  if(!/^event: *complete/m.test(block))continue
  const line=block.match(/^data: *(.*)$/m)
  const [result]=JSON.parse(line[1])
  if(!result||(!result.results&&!result.sentences&&!result.answer&&!result.error))throw Error('Unexpected response')
  return new Response(JSON.stringify(result),{headers:{'Content-Type':'application/json'}})
 }
 throw Error('No inference result')
}
function liveStatus(msg){
 const el=document.getElementById('live-status')
 if(el)el.textContent=msg
}
const offlineNote='저장된 시연 · 리뷰 324건과 인셉션 예문 3개를 이용할 수 있어요. 실시간 서버 연결이 필요해요.'
if(liveEndpoint)window.addEventListener('DOMContentLoaded',async()=>{
 try{
  if(cloud)liveStatus('클라우드 연결 중 · 첫 실행은 서버가 깨어날 때까지 기다려 주세요. 개인정보를 입력하지 마세요.')
  const r=await original(liveEndpoint+(cloud?'/config':'/health'),{signal:AbortSignal.timeout(6000)})
  if(!r.ok)throw Error()
  const info=await r.json()
  if(cloud?!info.dependencies?.some(x=>x.api_name==='cineveil'):!info.live)throw Error()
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
  const query=(args.get('q')||'').trim().slice(0,80)
  if(cloud&&query){
   try{
    const res=await inferCloud('/api/search',{body:JSON.stringify({q:query})})
    if(res.ok){
     const {results}=await res.json()
     if(Array.isArray(results))return send(results)
    }
   }catch{liveStatus('전체 검색 연결 지연 · 저장된 작품에서 검색합니다.')}
  }
  const key=normalize(query)
  return send(rows.filter(m=>[m.title,m.ko,m.year,m.imdb_id,...(info.titles[m.imdb_id]||[])].some(v=>normalize(v).includes(key))).slice(0,40))
 }
 const {id,q,spoilers,skip=[]}=JSON.parse(options.body)
 if(liveEndpoint&&['/api/analyze','/api/ask'].includes(url.pathname)){
  try{
   if(cloud)liveStatus('무료 클라우드에서 분석 중 · GPU를 사용할 수 없으면 CPU로 전환해요.')
   const r=cloud?await inferCloud(url.pathname,options):await original(liveEndpoint+url.pathname,{...options,signal:AbortSignal.timeout(100000),credentials:'omit',referrerPolicy:'no-referrer'})
   if(r.status===429)return send({error:'요청이 몰렸어요. 잠시 뒤 다시 검사해 주세요.',answer:'요청이 몰렸어요. 잠시 뒤 다시 질문해 주세요.'})
   if(!r.ok)throw Error()
   const result=await r.json()
   liveStatus(result.engine==='CPU'?'무료 클라우드 CPU로 실시간 분석 완료 · GPU를 사용할 수 없어 같은 모델로 처리했어요.':cloud?'클라우드 실시간 처리 완료 · 리뷰 목록은 사전 분석 결과예요. 개인정보를 입력하지 마세요.':'실시간 처리 · 리뷰 검사와 영화 질문을 서버로 보내요. 개인정보를 입력하지 마세요. 리뷰 목록은 사전 분석 결과예요.')
   return send(result)
  }catch{
   liveStatus(offlineNote)
   if(cloud&&!(url.pathname==='/api/analyze'&&id==='tt1375666'&&Object.hasOwn(examples,q))){
    const msg='클라우드 응답이 없어요. 서버 준비 또는 무료 사용량 제한일 수 있어요. 잠시 뒤 다시 시도해 주세요.'
    return send({error:msg,answer:msg})
   }
  }
 }
 if(url.pathname==='/api/analyze')return send(id==='tt1375666'&&Object.hasOwn(examples,q)?examples[q]:{error:'실시간 서버에 연결하지 못했어요. 다시 시도하거나 인셉션 예문을 선택해 주세요.'})
 const film=rows.find(x=>x.imdb_id===id)
 if(!film)return send({answer:'이 영화는 공개 시연의 검색 범위에 없어요.'})
 const norm=normalize(q)
 const evidence=[film.title+' · '+id]
 const missing=()=>send({answer:'저장된 자료에서 질문에 직접 답할 근거가 없어요. 실시간 서버 연결 후 다시 시도해 주세요.'})
 if(/^(줄거리|영화소개|소개|요약)(를|을)?(알려줘|해줘|해주세요)?$/.test(norm)){
  if(!info.intro[id])return missing()
  return send({answer:info.intro[id],evidence:[...evidence,'영화 자료에서 검수한 배경 소개']})
 }
 if(/^(감독|감독은누구야|감독알려줘)$/.test(norm)&&film.directors)return send({answer:'감독은 '+film.directors+'입니다.',evidence:[...evidence,film.directors]})
 if(/^(장르|장르는|장르알려줘)$/.test(norm)&&film.category)return send({answer:'장르는 '+film.category+'입니다.',evidence:[...evidence,film.genre]})
 if(/^(비슷한영화추천|다른영화추천|다른감독의비슷한영화는|같은감독의영화추천|이작품과비슷한영화는뭐있어)$/.test(norm)){
  const directors=c=>(c.directors||'').toLowerCase().split(',').map(n=>n.trim()).filter(Boolean)
  const base=directors(film),g=film.genre.split(', ').filter(Boolean)
  const different=norm.includes('다른감독'),same=norm.includes('같은감독')
  const cards=rows.filter(c=>c.imdb_id!==id&&!skip.includes(c.imdb_id)).map(c=>{
   const h=c.genre.split(', '),shared=g.filter(x=>h.includes(x)),d=directors(c)
   const overlap=d.some(x=>base.includes(x))
   if((different||same)&&(!base.length||!d.length||overlap!==same))return null
   if(!shared.length&&!same)return null
   return {...c,score:shared.length/Math.max(1,new Set([...g,...h]).size),reason:(c.directors||'')+' · '+shared.join(', ')}
  }).filter(Boolean).sort((a,b)=>b.score-a.score).slice(0,3)
  if(!cards.length)return missing()
  return send({answer:'저장된 영화 정보에서 조건에 맞는 작품을 찾았어요.',cards,evidence:[...evidence,film.directors,film.genre]})
 }
 return missing()
}
