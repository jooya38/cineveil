import {useEffect,useRef} from 'react'
const palettes=[['#101b25','#67868d','#ffe7c7'],['#120e13','#975538','#ffd495'],['#101d1f','#567563','#e3edba'],['#060c1a','#34516f','#c3dff7'],['#1c1017','#944335','#ffb67d']]
export default function Art({variant=0,wide=false}:{variant?:number,wide?:boolean}){
 const ref=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
 const c=ref.current!.getContext('2d')!,w=c.canvas.width,h=c.canvas.height
 const [dark,mid,light]=palettes[variant%5]
 let seed=312+variant
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 const x=wide?w*.70:w*.5,y=h*.58
 const sky=c.createRadialGradient(x,y,2,x,y,h*.78)
 sky.addColorStop(0,light);sky.addColorStop(.28,mid);sky.addColorStop(1,dark)
 c.fillStyle=sky;c.fillRect(0,0,w,h)
 c.save();c.translate(x,y)
 if(variant===1||variant===3){
 for(let i=0;i<600;i++){c.fillStyle=light;c.globalAlpha=rand();c.fillRect(rand()*w-w/2,rand()*h-h*.6,2,2)}
 c.globalAlpha=1;c.rotate(-.35)
 c.shadowColor=light;c.shadowBlur=28;c.strokeStyle=light;c.lineWidth=4
 for(let j=0;j<18;j++){c.globalAlpha=rand();c.beginPath();c.ellipse(0,-90,120+5*j,118+5*j,0,0,Math.PI*2);c.stroke()}
 c.globalAlpha=1;c.fillStyle=dark;c.beginPath();c.arc(0,-90,118,0,Math.PI*2);c.fill()
 c.fillStyle=light;c.fillRect(-520,-89,1040,5)
 }else if(variant===2){
 for(let i=0;i<22;i++){c.fillStyle=i%2?dark:light;c.fillRect(-420+i*29,285-i*23,700,23)}
 c.fillStyle=dark;c.fillRect(-160,-270,280,89)
 }else{
 for(const sign of [1,-1]){
 c.save();c.scale(1,sign);c.rotate(sign===1?-.06:.21)
 for(let layer=0;layer<4;layer++){
 let pos=-w
 while(pos<w){
 const width=25+rand()*95,top=28+layer*58+rand()*105-Math.min(340,Math.abs(pos)*.41)
 c.globalAlpha=.29+layer*.21;c.fillStyle=dark;c.fillRect(pos,top,width,850)
 c.fillStyle=mid;c.fillRect(pos+width*.69,top,width*.31,850)
 for(let i=pos+4;i<pos+width-6;i+=9)for(let j=top+5;j<top+260;j+=14){
 c.fillStyle=rand()>.92?light:mid;c.globalAlpha=rand()*.56;c.fillRect(i,j,4,8)}
 pos+=width+rand()*9
 }}
 c.restore()}
 c.fillStyle=dark;c.beginPath();c.moveTo(-20,70);c.lineTo(20,70);c.lineTo(650,450);c.lineTo(-650,450);c.fill()
 for(let i=0;i<140;i++){c.globalAlpha=rand()*.35;c.fillStyle=mid;c.fillRect(-600,80+rand()*340,1200,rand()*5)}
 c.globalAlpha=1;c.fillStyle=dark;c.beginPath();c.arc(0,-40,11,0,Math.PI*2);c.fill()
 c.fillRect(-6,-38,12,14)
 c.beginPath();c.moveTo(-17,-26);c.lineTo(17,-26);c.lineTo(24,33);c.lineTo(-24,33);c.fill()
 c.fillRect(-14,30,11,58);c.fillRect(3,30,11,58)
 }
 c.restore()
 const im=c.getImageData(0,0,w,h)
 for(let i=0;i<im.data.length;i+=4){let n=(rand()-.5)*22;for(let j=0;j<3;j++)im.data[i+j]+=n}
 c.putImageData(im,0,0)
 },[variant,wide])
 return <canvas aria-hidden ref={ref} width={wide?1800:520} height={800}/>
}
