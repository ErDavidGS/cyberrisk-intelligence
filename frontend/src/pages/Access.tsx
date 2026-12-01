import {useI18n} from '../locales/Preferences'
import {useEffect,useState} from 'react'
import {Plus,Save} from 'lucide-react'
import {api,jsonBody} from '../services/api'
import {DataTable,Err,Notice,Panel} from '../components/Panel'
import {useAuth} from '../contexts/AuthContext'
export function UsersPage(){
 const {t} = useI18n()

 const {can}=useAuth(),[users,setUsers]=useState<any[]>([]),[roles,setRoles]=useState<any[]>([]),[error,setError]=useState(''),[message,setMessage]=useState(''),[show,setShow]=useState(false),[form,setForm]=useState({email:'',full_name:'',password:'',role_id:1,active:true})
 const load=async()=>{try{setUsers(await api('/api/v1/access/users'));setRoles(await api('/api/v1/access/roles'))}catch(e){setError((e as Error).message)}}
 useEffect(()=>{load()},[])
 const create=async(e:React.FormEvent)=>{e.preventDefault();try{await api('/api/v1/access/users',{method:'POST',body:jsonBody(form)});setMessage(t("Usuario creado"));setShow(false);load()}catch(e){setError((e as Error).message)}}
 const edit=(u:any)=>{const name=window.prompt(t("Nombre completo"),u.full_name);if(name===null)return;api(`/api/v1/access/users/${u.id}`,{method:'PATCH',body:jsonBody({full_name:name})}).then(()=>{setMessage(t("Perfil actualizado"));load()}).catch(e=>setError(e.message))}
 return <><div className="page-head"><div><h2>{t("Usuarios y perfiles")}</h2><p>{t("Administración de identidad y acceso con roles persistentes")}</p></div>{can('users:create')&&<button className="primary" onClick={()=>setShow(!show)}><Plus size={16}/>{t("Nuevo usuario")}</button>}</div><Err value={error}/><Notice value={message}/>{show&&<Panel title={t("Alta de usuario")}><form className="form-grid" onSubmit={create}><label>{t("Nombre")}<input required value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})}/></label><label>{t("Correo")}<input type="email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label><label>{t("Contraseña (≥12 caracteres)")}<input type="password" minLength={12} required value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label><label>{t("Rol")}<select value={form.role_id} onChange={e=>setForm({...form,role_id:Number(e.target.value)})}>{roles.map(r=><option value={r.id} key={r.id}>{r.name}</option>)}</select></label><div className="modal-actions"><button className="primary" type="submit"><Save size={15}/>{t("Guardar usuario")}</button></div></form></Panel>}<Panel title={t("Directorio")}><DataTable rows={users} columns={['id','full_name','email','role','active']} onEdit={can('users:update')?edit:undefined}/></Panel></>
}
export function RolesPage(){
 const {t} = useI18n()
const {can}=useAuth(),[roles,setRoles]=useState<any[]>([]),[chosen,setChosen]=useState<any|null>(null),[checked,setChecked]=useState<string[]>([]),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const load=()=>api('/api/v1/access/roles').then(setRoles).catch(e=>setError(e.message))
 useEffect(()=>{load()},[])
 const edit=(r:any)=>{setChosen(r);setChecked(r.permissions)}
 const save=async()=>{try{await api(`/api/v1/access/roles/${chosen.id}/permissions`,{method:'PUT',body:jsonBody({codes:checked})});setChosen(null);setNotice(t("Permisos actualizados"));load()}catch(e){setError((e as Error).message)}}
 return <><div className="page-head"><div><h2>{t("Roles y permisos")}</h2><p>{t("Permisos por operación; el backend verifica cada solicitud")}</p></div></div><Err value={error}/><Notice value={notice}/><Panel title={t("Matriz de roles")}><DataTable rows={roles.map(x=>({id:x.id,name:x.name,description:x.description,granted:x.permissions?.length}))} columns={['id','name','description','granted']} onEdit={can('roles:manage')?r=>{const original=roles.find(x=>x.id===r.id);edit(original)}:undefined}/></Panel>{chosen&&<Panel title={`${t("Permisos de")} ${chosen.name}`}><div className="permission-grid">{[...new Set(roles.flatMap(x=>x.permissions))].filter(c=>!c.startsWith('roles:manage')).sort().map(code=><label key={code}><input type="checkbox" checked={checked.includes(code)} onChange={e=>setChecked(e.target.checked?[...checked,code]:checked.filter(x=>x!==code))}/>{code}</label>)}</div><div className="form-footer"><button onClick={()=>setChosen(null)}>{t("Cancelar")}</button><button className="primary" onClick={save}>{t("Guardar permisos")}</button></div></Panel>}</>}
