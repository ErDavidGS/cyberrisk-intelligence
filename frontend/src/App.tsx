import {PreferencesControls, useI18n} from './locales/Preferences'
import {lazy,Suspense,useEffect,useState} from 'react'
import {LayoutDashboard,Server,ShieldAlert,ChartNoAxesCombined,AlertTriangle,Ticket,Activity,Workflow,Bot,GitBranch,BookOpen,Users,Settings,LogOut,Bell,FileText,LockKeyhole,ShieldCheck,Menu,RefreshCw,Layers,Database,ClipboardList,ArrowLeft,FlaskConical} from 'lucide-react'
import type {LucideIcon} from 'lucide-react'
import {useAuth} from './contexts/AuthContext'
import Login from './components/Login'
import ResourcePage from './pages/Resources'
import RadarPage from './pages/Radar'
import Reports from './pages/Reports'
import Audit from './pages/Audit'
import {UsersPage,RolesPage} from './pages/Access'
import AutomationPage from './pages/Automations'
import AIPage from './pages/AI'
import {api,jsonBody} from './services/api'

const DashboardPage = lazy(() => import('./pages/Dashboard'))
const Assistant = lazy(() => import('./components/Assistant'))
const scienceUrl = import.meta.env.VITE_STREAMLIT_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8501' : '')

type MenuItem={key:string;label:string;icon:LucideIcon;code?:string}
const categories:{name:string;items:MenuItem[]}[]=[
 {name:'VISIÓN GENERAL',items:[{key:'dashboard',label:'Dashboard ejecutivo',icon:LayoutDashboard,code:'dashboard:read'},{key:'operations',label:'Dashboard operacional',icon:ChartNoAxesCombined,code:'dashboard:read'},{key:'radar',label:'Radar KEV / EPSS',icon:ShieldAlert,code:'radar:read'}]},
 {name:'GESTIÓN DE SEGURIDAD',items:[{key:'assets',label:'Activos tecnológicos',icon:Server,code:'assets:read'},{key:'vulnerabilities',label:'Vulnerabilidades CVE',icon:Activity,code:'vulnerabilities:read'},{key:'asset_vulnerabilities',label:'Asociaciones CVE',icon:Layers,code:'asset_vulnerabilities:read'},{key:'kev_entries',label:'Catálogo KEV',icon:ShieldCheck,code:'kev_entries:read'},{key:'epss_scores',label:'Histórico EPSS',icon:Database,code:'epss_scores:read'},{key:'risk_evaluations',label:'Evolución del riesgo',icon:ChartNoAxesCombined,code:'risk_evaluations:read'},{key:'alerts',label:'Alertas',icon:AlertTriangle,code:'alerts:read'},{key:'incidents',label:'Incidentes',icon:ClipboardList,code:'incidents:read'},{key:'tickets',label:'Tickets',icon:Ticket,code:'tickets:read'},{key:'notifications',label:'Notificaciones',icon:Bell,code:'notifications:read'}]},
 {name:'INTELIGENCIA Y PROCESOS',items:[{key:'langchain',label:'LangChain + Ollama',icon:Bot,code:'ai:create'},{key:'langflow',label:'LangFlow',icon:GitBranch,code:'ai:create'},{key:'automation',label:'Automatizaciones',icon:Workflow,code:'automation_runs:read'},{key:'n8n',label:'n8n Workflows',icon:Workflow,code:'automation_runs:read'},{key:'sync_runs',label:'Historial de fuentes',icon:RefreshCw,code:'sync_runs:read'},{key:'reports',label:'Reportes y descargas',icon:FileText,code:'reports:export'}]},
 {name:'ADMINISTRACIÓN',items:[{key:'audit',label:'Auditoría y bitácora',icon:BookOpen,code:'audit:read'},{key:'users',label:'Usuarios',icon:Users,code:'users:read'},{key:'roles',label:'Roles y permisos',icon:LockKeyhole,code:'roles:read'},{key:'integrations',label:'Salud de integraciones',icon:Activity,code:'settings:read'},{key:'settings',label:'Configuración',icon:Settings,code:'settings:read'}]}
]
function pageFromLocation() {
 return window.location.hash.slice(1) || 'dashboard'
}

export default function App() {
 const {t, locale} = useI18n()
 const {user, loading, signOut, can} = useAuth()
 const [page, setPage] = useState(pageFromLocation)
 const [mobileOpen, setMobileOpen] = useState(false)
 const [now, setNow] = useState(new Date())
 const [apiOnline, setApiOnline] = useState(false)
 const visible = categories.flatMap(group => group.items).filter(item => !item.code || can(item.code))
 const selected = visible.find(item => item.key === page) ?? visible[0]
 const view = selected?.key

 useEffect(() => {
   const timer = window.setInterval(() => setNow(new Date()), 60000)
   const updatePage = () => setPage(pageFromLocation())
   window.addEventListener('hashchange', updatePage)
   return () => {
     window.clearInterval(timer)
     window.removeEventListener('hashchange', updatePage)
   }
 }, [])
 useEffect(() => {
   if (!user) return
   const poll = async () => {
     try {setApiOnline((await api('/health')).status === 'ok')}
     catch {setApiOnline(false)}
   }
   void poll()
   const timer = window.setInterval(poll, 30000)
   return () => window.clearInterval(timer)
 }, [user?.id])
 useEffect(() => {
   if (!user || !view) return
   const record = (action: 'enter' | 'leave') => {
     void api('/api/v1/navigation', {method:'POST', body:jsonBody({module:view, action})}).catch(() => {})
   }
   record('enter')
   return () => record('leave')
 }, [view, user?.id])

 const boot = <div className="empty" role="status">{t('Cargando CyberRisk Intelligence...')}</div>
 if (loading) return <div className="boot">{boot}</div>
 if (!user) return <Login/>

 function move(destination: string) {
   window.location.hash = destination
   setPage(destination)
   setMobileOpen(false)
 }

 let content
 switch (view) {
   case 'dashboard':
   case 'operations': content = <DashboardPage key={view} operational={view === 'operations'}/>; break
   case 'radar': content = <RadarPage/>; break
   case 'reports': content = <Reports/>; break
   case 'audit': content = <Audit/>; break
   case 'users': content = <UsersPage/>; break
   case 'roles': content = <RolesPage/>; break
   case 'automation':
   case 'n8n':
   case 'integrations': content = <AutomationPage key={view} view={view}/>; break
   case 'langchain':
   case 'langflow': content = <AIPage key={view} mode={view}/>; break
   default: if (view) content = <ResourcePage key={view} resource={view}/>
 }

 return <div className="app-shell">
   <aside className={'sidebar ' + (mobileOpen ? 'open' : '')}>
     <div className="brand">
       <div className="brand-mark"><ShieldCheck size={25}/></div>
       <div><b>CYBERRISK</b><small>INTELLIGENCE PLATFORM</small></div>
       <button aria-label={t('Cerrar menú')} className="close-mobile" onClick={() => setMobileOpen(false)}><ArrowLeft size={18}/></button>
     </div>
     <nav className="sidebar-scroll" id="primary-navigation">
       {categories.map(group => {
         const items = group.items.filter(item => !item.code || can(item.code))
         if (!items.length) return null
         return <div className="nav-group" key={group.name}>
           <div className="nav-label">{t(group.name)}</div>
           {items.map(({key, label, icon: Icon}) =>
             <button key={key} aria-current={view === key ? 'page' : undefined}
               className={'nav-link ' + (view === key ? 'active' : '')} onClick={() => move(key)}>
               <Icon size={16}/><span>{t(label)}</span>{view === key && <i/>}
             </button>)}
         </div>
       })}
     </nav>
     <div className="sidebar-footer">
       <div className="avatar">{user.full_name?.slice(0,1).toUpperCase() || 'U'}</div>
       <div className="identity"><b>{user.full_name}</b><small>{user.role} · {user.email}</small></div>
       <button onClick={signOut} title={t('Cerrar sesión')} aria-label={t('Cerrar sesión')} className="signout"><LogOut size={17}/></button>
     </div>
   </aside>
   {mobileOpen && <div className="mobile-shade" onClick={() => setMobileOpen(false)}/>}
   <div className="workspace">
     <header className="topbar">
       <div className="breadcrumb">
         <button aria-label={t('Abrir menú')} aria-expanded={mobileOpen} aria-controls="primary-navigation"
           className="menu-btn" onClick={() => setMobileOpen(true)}><Menu size={20}/></button>
         <ShieldCheck size={17}/><span>CyberRisk</span><b>/</b><strong>{t(selected?.label || 'Centro de control')}</strong>
       </div>
       <div className="top-actions">
         <span className="system-dot" data-online={apiOnline}/>
         <span className="top-status">{t(apiOnline ? 'API conectada' : 'API sin conexión')}</span>
         <span className="date-label">{now.toLocaleDateString(locale, {day:'2-digit', month:'short', year:'numeric'})}</span>
         {scienceUrl && <a className="science-link" href={scienceUrl} target="_blank" rel="noreferrer" aria-label={t('Motor Científico')}>
           <FlaskConical size={17}/><span>{t('Motor Científico')}</span>
         </a>}
         <PreferencesControls/>
         {can('notifications:read') && <button aria-label={t('Notificaciones')} onClick={() => move('notifications')} title={t('Notificaciones')}><Bell size={18}/></button>}
       </div>
     </header>
     <main className="content">
       <Suspense fallback={boot}>{content}</Suspense>
       <footer className="footer-note">{t('CyberRisk Intelligence · CISA KEV / FIRST EPSS · Datos persistidos · API protegida por RBAC')}</footer>
     </main>
   </div>
   {can('ai:create') && <Suspense><Assistant key={user.id}/></Suspense>}
 </div>
}
