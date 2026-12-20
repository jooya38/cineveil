
const original=fetch
async function request(task,q){
 const res=await inferCloud('/api/'+task,{body:JSON.stringify({id:'tt1375666',q})})
 if(!res.ok)throw Error(String(res.status))
 return res.json()
}
async function main(){
 const info=await request('ask','감독은 누구야?')
 console.log(info.answer)
 if(!info.evidence?.length)throw Error('metadata')
 const result=await request('analyze','코브는 팽이를 돌리고 아이들을 만나러 간다. 마지막에 주인공이 죽는다.')
 console.log(result.engine,result.fallback,result.sentences.map(x=>[x.mixed,x.hit?.position,x.reason]))
 if(!result.sentences.some(x=>x.hit&&x.mixed&&x.reason.includes('Qwen3')))throw Error('Inference failed')
}
main().catch(e=>{console.error(e);process.exitCode=1})
