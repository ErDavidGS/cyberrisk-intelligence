import type {User} from '../types/domain'
const BASE = import.meta.env.VITE_API_URL || ''
let accessToken: string | null = null
let refreshing: Promise<User | null> | null = null
export function setToken(token: string | null) {accessToken = token}
export function getToken() {return accessToken}

async function rotate(): Promise<User | null> {
  const r=await fetch(`${BASE}/api/v1/auth/refresh?optional=true`,{method:'POST',credentials:'include'})
  if(!r.ok || r.status===204){accessToken=null;return null}
  const data=await r.json();accessToken=data.access_token;return data.user as User
}
function refresh() {
  refreshing ??= rotate().catch(() => null).finally(() => {refreshing = null})
  return refreshing
}
export async function restore():Promise<User|null>{try{return await refresh()}catch{return null}}
export async function api(path:string,init:RequestInit={},retry=true):Promise<any>{
  const token=accessToken
  const headers=new Headers(init.headers);if(token)headers.set('Authorization',`Bearer ${token}`)
  if(init.body && !(init.body instanceof FormData) && !headers.has('Content-Type'))headers.set('Content-Type','application/json')
  let r:Response
  try{r=await fetch(`${BASE}${path}`,{...init,headers,credentials:'include'})}
  catch(error){if(init.signal?.aborted)throw error;throw new Error('No se pudo contactar con FastAPI. Si el servicio estaba inactivo, espera unos segundos y reintenta.')}
  if(r.status===401 && retry && token){
    if(accessToken && accessToken !== token)return api(path,init,false)
    const user=await refresh();if(user)return api(path,init,false)
  }
  if(!r.ok){
    const errors: Record<number,string> = {400:'Datos no válidos. Revisa los campos del formulario.',
      401:path.endsWith('/login')?'Credenciales inválidas.':'Se requiere iniciar sesión.',403:'Tu rol no tiene permiso para esta operación.',
      404:'No se encontró el registro.',409:'El registro ya existe o está en uso.',422:'Datos no válidos. Revisa los campos del formulario.',
      429:'Demasiadas solicitudes. Reintenta en un minuto.',500:'Ocurrió un error en el servidor.',
      502:'El servicio no está disponible. Reintenta en unos segundos.',503:'El servicio no está disponible. Reintenta en unos segundos.',
      504:'El servicio no está disponible. Reintenta en unos segundos.'}
    throw new Error(errors[r.status] || 'HTTP '+r.status)
  }
  const ct=r.headers.get('content-type')||''
  if(ct.includes('application/json'))return r.json()
  return r
}
export const jsonBody=(data:unknown)=>JSON.stringify(data)
export async function login(email:string,password:string){const x=await api('/api/v1/auth/login',{method:'POST',body:jsonBody({email,password})},false);setToken(x.access_token);return x.user as User}
export async function logout(){try{await api('/api/v1/auth/logout',{method:'POST'})}catch{}setToken(null)}
export async function downloadReport(data:unknown,filename:string){
  const res=await api('/api/v1/reports/generate',{method:'POST',body:jsonBody(data)}) as Response
  const blob=await res.blob();const link=document.createElement('a');const href=URL.createObjectURL(blob)
  link.href=href;link.download=filename;document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(href),1500)
}
