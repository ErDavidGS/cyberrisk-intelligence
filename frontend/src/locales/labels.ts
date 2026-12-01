import type {Language} from './Preferences'

const fields: Record<string, [string, string]> = {
  id: ['ID', 'ID'], user_id: ['ID de usuario', 'User ID'], session_id: ['Sesión', 'Session'],
  created_at: ['Creado', 'Created'], started_at: ['Inicio', 'Started'], finished_at: ['Fin', 'Finished'],
  detected_at: ['Detectado', 'Detected'], evaluated_at: ['Evaluado', 'Evaluated'], date_added: ['Fecha de alta', 'Date added'],
  score_date: ['Fecha de puntuación', 'Score date'], epss_date: ['Fecha EPSS', 'EPSS date'], due_at: ['Vencimiento', 'Due date'],
  asset: ['Activo', 'Asset'], asset_id: ['ID de activo', 'Asset ID'], asset_type: ['Tipo de activo', 'Asset type'],
  vulnerability_id: ['ID de vulnerabilidad', 'Vulnerability ID'], cve_id: ['CVE', 'CVE'], kev: ['KEV', 'KEV'],
  epss: ['EPSS', 'EPSS'], cvss: ['CVSS', 'CVSS'], risk_score: ['Puntuación de riesgo', 'Risk score'],
  score: ['Puntuación', 'Score'], percentile: ['Percentil', 'Percentile'], kev_version: ['Versión KEV', 'KEV version'],
  kev_count: ['Entradas KEV', 'KEV entries'], epss_count: ['Puntuaciones EPSS', 'EPSS scores'], alerts_created: ['Alertas creadas', 'Alerts created'],
  module: ['Módulo', 'Module'], action: ['Acción', 'Action'], resource: ['Recurso', 'Resource'], outcome: ['Resultado', 'Outcome'],
  ip_address: ['Dirección IP', 'IP address'], http_method: ['Método HTTP', 'HTTP method'], status_code: ['Código HTTP', 'HTTP status'],
  correlation_id: ['ID de correlación', 'Correlation ID'], status: ['Estado', 'Status'], severity: ['Severidad', 'Severity'],
  priority: ['Prioridad', 'Priority'], criticality: ['Criticidad', 'Criticality'], active: ['Activo', 'Active'],
  read: ['Leído', 'Read'], role: ['Rol', 'Role'], role_id: ['ID de rol', 'Role ID'], email: ['Correo', 'Email'], full_name: ['Nombre completo', 'Full name'],
  name: ['Nombre', 'Name'], hostname: ['Nombre de host', 'Hostname'], description: ['Descripción', 'Description'], title: ['Título', 'Title'],
  environment: ['Entorno', 'Environment'], notes: ['Notas', 'Notes'], details: ['Detalles', 'Details'], owner: ['Responsable', 'Owner'],
  assignee: ['Asignado a', 'Assignee'], evidence: ['Evidencia', 'Evidence'], remediation: ['Remediación', 'Remediation'],
  message: ['Mensaje', 'Message'], vendor: ['Fabricante', 'Vendor'], product: ['Producto', 'Product'],
  workflow: ['Flujo', 'Workflow'], key: ['Clave', 'Key'], value: ['Valor', 'Value'], error: ['Error', 'Error'],
}

const statuses: Record<string, [string, string]> = {
  critical: ['Crítico', 'Critical'], high: ['Alto', 'High'], medium: ['Medio', 'Medium'], low: ['Bajo', 'Low'],
  unknown: ['Desconocido', 'Unknown'], open: ['Abierto', 'Open'], in_progress: ['En progreso', 'In progress'],
  resolved: ['Resuelto', 'Resolved'], acknowledged: ['Confirmado', 'Acknowledged'], closed: ['Cerrado', 'Closed'],
  investigating: ['En investigación', 'Investigating'], contained: ['Contenido', 'Contained'], active: ['Activo', 'Active'],
  inactive: ['Inactivo', 'Inactive'], retired: ['Retirado', 'Retired'], success: ['Éxito', 'Success'], running: ['En ejecución', 'Running'],
  failed: ['Fallido', 'Failed'], partial: ['Parcial', 'Partial'], ok: ['Éxito', 'Success'], warning: ['Advertencia', 'Warning'],
  denied: ['Denegado', 'Denied'], error: ['Error', 'Error'], server: ['Servidor', 'Server'], workstation: ['Estación', 'Workstation'],
  network: ['Red', 'Network'], application: ['Aplicación', 'Application'], cloud: ['Nube', 'Cloud'], database: ['Base de datos', 'Database'],
  production: ['Producción', 'Production'], staging: ['Preproducción', 'Staging'], development: ['Desarrollo', 'Development'],
}

export const fieldLabel = (language: Language, key: string) => fields[key]?.[language === 'es' ? 0 : 1] ?? key.replaceAll('_', ' ')
export const statusLabel = (language: Language, key: string) => statuses[key]?.[language === 'es' ? 0 : 1] ?? key

export function formatDate(value: unknown, locale: string) {
  if (typeof value !== 'string') return String(value ?? '—')
  const date = new Date(value)
  if (Number.isNaN(date.valueOf())) return value
  return value.length === 10 ? date.toLocaleDateString(locale, {timeZone:'UTC'}) : date.toLocaleString(locale, {timeZone:'UTC', dateStyle:'short', timeStyle:'medium'}) + ' UTC'
}
