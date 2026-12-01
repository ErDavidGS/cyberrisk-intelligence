import {useI18n} from '../locales/Preferences'
import {useEffect,useState} from 'react'
import {RefreshCcw,ShieldAlert,Activity} from 'lucide-react'
import {api} from '../services/api'
import {useAuth} from '../contexts/AuthContext'
import {DataTable,Panel,Err,Loading,Notice} from '../components/Panel'
import type {AnyRecord} from '../types/domain'
export default function RadarPage(){
 const {t, language, locale} = useI18n()

 const {can}=useAuth(),[rows,setRows]=useState<AnyRecord[]>([]),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true),[error,setError]=useState(''),[message,setMessage]=useState(''),[filter,setFilter]=useState('all')
 const load=async()=>{setLoading(true);try{const result=await api('/api/v1/radar?limit=1500');setRows(result.items);setError('')}catch(e){setError((e as Error).message)}finally{setLoading(false)}}
 useEffect(()=>{load()},[])
 const sync=async()=>{if(!window.confirm(t("¿Consultar ahora el catálogo oficial CISA KEV y la API FIRST EPSS?")))return;setBusy(true);setError('');setMessage('');try{const d=await api('/api/v1/radar/sync',{method:'POST'});const num=(value:number)=>value.toLocaleString(locale);setMessage(language === "es" ? `Sincronización: ${num(d.kev_count)} entradas KEV, ${num(d.epss_count)} valores EPSS, ${num(d.alerts_created)} alertas y ${num(d.tickets_created)} tickets nuevos.` : `Synchronization: ${num(d.kev_count)} KEV entries, ${num(d.epss_count)} EPSS scores, ${num(d.alerts_created)} new alerts and ${num(d.tickets_created)} new tickets.`);await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const shown=rows.filter(row=>filter==='all'||(filter==='kev'&&row.kev)||(filter===row.priority))
 return <><div className="page-head"><div><h2>Radar KEV / EPSS</h2><p>{t("Correlación entre inventario organizacional y los registros oficiales de explotación")}</p></div>{can('radar:create')&&<button disabled={busy} className="primary" onClick={sync}><RefreshCcw size={16}/>{busy?t("Sincronizando fuentes..."):t("Sincronizar CISA + FIRST")}</button>}</div><Err value={error}/><Notice value={message}/><div className="info-strip"><div><ShieldAlert size={19}/><b>CISA KEV</b><span>{t("Vulnerabilidades con explotación observada e incorporadas al catálogo oficial.")}</span></div><div><Activity size={19}/><b>FIRST EPSS</b><span>{t("Estimación probabilística de explotación durante los próximos 30 días, no evidencia de explotación activa.")}</span></div></div><Panel title={t("Prioridades calculadas")} actions={<select aria-label={t("Prioridades calculadas")} value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">{t("Todos")}</option><option value="kev">{t("Solo KEV")}</option><option value="critical">{t("Críticos")}</option><option value="high">{t("Altos")}</option><option value="medium">{t("Medios")}</option><option value="low">{t("Bajos")}</option></select>}>{loading?<Loading/>:<DataTable rows={shown} columns={['asset','cve_id','criticality','cvss','kev','epss','epss_date','risk_score','priority','status']}/>}</Panel></>
}
