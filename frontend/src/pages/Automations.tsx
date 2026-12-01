import {useI18n} from '../locales/Preferences'
import {useEffect,useState} from 'react'
import {Activity,Play,RefreshCw} from 'lucide-react'
import {api} from '../services/api'
import {useAuth} from '../contexts/AuthContext'
import {Panel,Err,Notice,DataTable} from '../components/Panel'
export default function AutomationPage({view='automation'}:{view?:'automation'|'n8n'|'integrations'}){
 const {t, language, locale} = useI18n()

 const {can}=useAuth(),[history,setHistory]=useState<any[]>([]),[statuses,setStatuses]=useState<any>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const load=async()=>{try{setHistory((await api('/api/v1/resources/automation_runs?size=50')).items);if(view!=='automation')setStatuses(await api('/api/v1/integrations/health'))}catch(e){setError((e as Error).message)}}
 useEffect(()=>{load()},[view])
 const run=async()=>{if(!window.confirm(t("¿Ejecutar correlación real CISA KEV / FIRST EPSS?")))return;setBusy(true);setError('');try{const r=await api('/api/v1/automation/execute',{method:'POST'});const num=(value:number)=>value.toLocaleString(locale);setNotice(language === "es" ? `Flujo #${r.workflow_run_id} completado: ${num(r.alerts_created)} alertas y ${num(r.tickets_created)} tickets nuevos.` : `Workflow #${r.workflow_run_id} completed: ${num(r.alerts_created)} alerts and ${num(r.tickets_created)} new tickets.`);await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <><div className="page-head"><div><h2>{view==='n8n'?t("Motor de automatización n8n"):view==='integrations'?t("Salud de las integraciones"):t("Centro de automatizaciones")}</h2><p>{t("Supervisión de procesos, ejecuciones y servicios externos")}</p></div><button onClick={load}><RefreshCw size={16}/>{t("Actualizar")}</button></div><Err value={error}/><Notice value={notice}/>{view!=='integrations'&&<Panel title={t("Pipeline de inteligencia de amenazas")}><div className="pipeline"><span>{t("Disparador diario")}</span><b>→</b><span>CISA KEV</span><b>→</b><span>FIRST EPSS</span><b>→</b><span>{t("Correlación SQL")}</span><b>→</b><span>{t("Alertas / tickets")}</span><b>→</b><span>{t("Bitácora")}</span></div><p className="muted">{t("El backend ejecuta consultas HTTP reales y transacciones idempotentes; los workflows n8n se importan desde la carpeta n8n del proyecto.")}</p>{can('automation:create')&&<button className="primary" onClick={run} disabled={busy}><Play size={16}/>{busy?t("Ejecutando..."):t("Ejecutar ahora")}</button>}</Panel>}
 {view!=='automation'&&<Panel title={t("Estado de servicios")}><div className="status-grid">{Object.entries(statuses||{}).filter(([k])=>k!=='langflow_flow_configured').map(([key,value])=><div className="status-card" key={key}><Activity size={19}/><b>{key.toUpperCase()}</b><span className={'service-status '+((value as any).available?'on':'off')}>{(value as any).available?t("Disponible"):t("No disponible")}</span></div>)}</div><p className="muted">{t("LangFlow requiere importar el flujo y configurar su identificador. La indisponibilidad de IA no detiene el radar.")}</p></Panel>}
 <Panel title={t("Histórico de ejecuciones")}><DataTable rows={history} columns={['id','workflow','status','started_at','finished_at']}/></Panel></>
}
