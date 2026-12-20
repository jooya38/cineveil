
import {useState} from 'react'
import media from './media.json'
import Art from './Art'
export const online=location.protocol!=='file:'||'cineDemo' in window
export function meta(id:string){return media[id as keyof typeof media]}
export function ImageFilm({id,wide=false,variant=0}:{id:string,wide?:boolean,variant?:number}){
 const [error,fail]=useState(false)
 const key=wide?'background':'poster'
 return error?<Art wide={wide} variant={variant}/>:<img alt="" referrerPolicy="no-referrer" src={meta(id)?.[key]||'https://images.metahub.space/'+key+'/'+(wide?'medium':'small')+'/'+id+'/img'} onError={()=>fail(true)}/>
}
