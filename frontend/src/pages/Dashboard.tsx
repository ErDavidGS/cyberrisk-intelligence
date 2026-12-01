import {useI18n} from '../locales/Preferences'
import {useEffect,useState} from 'react'
import {AlertTriangle,Server,ShieldAlert,Ticket,RefreshCw,Activity} from 'lucide-react'
import {ResponsiveContainer,PieChart,Pie,Cell,Tooltip,BarChart,Bar,XAxis,YAxis,CartesianGrid,LineChart,Line} from 'recharts'
import type {Dashboard} from '../types/domain'
import {api} from '../services/api'
import {statusLabel, formatDate} from '../locales/labels'
import {Panel,Loading,Err,DataTable} from '../components/Panel'
const colors=['#fb607b','#ffbd63','#46a8ec','#35c6a4']
export default function DashboardPage({operational=false}:{operational?:boolean}){
 const {t, locale, language} = useI18n()

 const [data,setData]=useState<Dashboard|null>(null),[trend,setTrend]=useState<any[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const load=async()=>{setBusy(true);try{setData(await api('/api/v1/dashboard'));if(operational){const t=await api('/api/v1/analytics/trends?days=30');setTrend(t.data)}setError('')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 useEffect(()=>{load()},[])
 const cards=[[t("Activos"),data?.assets,Server],[t("Activos expuestos"),data?.assets_affected,Activity],[t("CVE en inventario"),data?.vulnerabilities,ShieldAlert],[t("Alertas abiertas"),data?.alerts_open,AlertTriangle],[t("Tickets abiertos"),data?.tickets_open,Ticket]] as const
 const pie=Object.entries(data?.priorities||{}).map(([name,value])=>({name:statusLabel(language,name),value}))
 return <><div className="page-head"><div><h2>{operational?t("Panel operacional"):t("Centro de inteligencia de riesgos")}</h2><p>{t("Indicadores obtenidos de registros persistidos en la plataforma")}</p></div><button onClick={load} disabled={busy}><RefreshCw size={16}/>{busy?t("Actualizando..."):t("Actualizar datos")}</button></div><Err value={error}/>{!data?(busy || !error ? <Loading/> : null):<>
 <div className="kpis">{cards.map(([label,value,Icon])=><article className="kpi" key={label}><div className="kpi-top"><span>{label}</span><Icon size={20}/></div><strong>{value?.toLocaleString(locale)??'—'}</strong><div className="kpi-note">{t("Valor registrado")}</div></article>)}</div>
 <div className="dashboard-grid"><Panel title={t("Distribución por prioridad")}><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={pie} dataKey="value" nameKey="name" innerRadius={62} outerRadius={95} paddingAngle={3}>{pie.map((_,i)=><Cell key={i} fill={colors[i%colors.length]}/>)}</Pie><Tooltip formatter={(x:number) => x.toLocaleString(locale)}/></PieChart></ResponsiveContainer></div><div className="legend">{pie.map((x,i)=><span key={x.name}><i style={{backgroundColor:colors[i]}}/>{x.name} <b>{x.value.toLocaleString(locale)}</b></span>)}</div></Panel>
 <Panel title={t("Seguimiento de tickets")}><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><BarChart data={Object.entries(data.ticket_states||{}).map(([name,value])=>({name:statusLabel(language,name),value}))}><CartesianGrid stroke="#203047" strokeDasharray="3 3"/><XAxis dataKey="name" stroke="#93a6bd"/><YAxis stroke="#93a6bd" allowDecimals={false}/><Tooltip formatter={(x:number) => x.toLocaleString(locale)}/><Bar dataKey="value" fill="#39bce2" radius={[7,7,0,0]}/></BarChart></ResponsiveContainer></div></Panel></div>
 {operational&&<Panel title={t("Tendencia del riesgo registrado (últimos 30 días)")}><div className="chart-area">{trend.length?<ResponsiveContainer width="100%" height="100%"><LineChart data={trend}><CartesianGrid stroke="#203047" strokeDasharray="3 3"/><XAxis dataKey="day" tickFormatter={value => formatDate(value,locale)} stroke="#93a6bd"/><YAxis stroke="#93a6bd"/><Tooltip formatter={(x:number) => x.toLocaleString(locale)}/><Line type="monotone" dataKey="mean_score" stroke="#39c7ce" strokeWidth={3} dot={{r:3}}/></LineChart></ResponsiveContainer>:<div className="empty">{t("Sin evaluaciones históricas suficientes. Ejecuta una sincronización para empezar a registrar datos.")}</div>}</div></Panel>}
 <Panel title={t("Hallazgos de mayor riesgo")} actions={<span className="subtle-text">{t("KEV ≠ EPSS · Prioridad calculada por política local")}</span>}><DataTable rows={data.top_risks||[]} columns={['asset','cve_id','kev','epss','priority','risk_score']}/></Panel>
 <Panel title={t("Última sincronización")}><p className="muted">{data.last_sync?`${statusLabel(language,data.last_sync.status)} · ${formatDate(data.last_sync.started_at,locale)} · ${data.last_sync.kev_version||t("Sin versión")}`:t("Sin sincronizaciones. Ejecute el radar para descargar los datos de CISA y FIRST.")}</p></Panel>
 </>}</>
}
