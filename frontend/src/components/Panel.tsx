import type {ReactNode} from 'react'
import {useI18n} from '../locales/Preferences'
import {fieldLabel, formatDate, statusLabel} from '../locales/labels'

export function Panel({title, actions, children}: {title: string; actions?: ReactNode; children: ReactNode}) {
  const {t} = useI18n()
  return <section className="panel"><div className="panel-header"><h3>{t(title)}</h3>{actions}</div>{children}</section>
}

export function Loading() {
  const {t} = useI18n()
  return <div className="empty" role="status">{t('Cargando información de la base de datos…')}</div>
}

export function Empty({text = 'No hay registros disponibles.'}: {text?: string}) {
  const {t} = useI18n()
  return <div className="empty">{t(text)}</div>
}

export function Notice({value}: {value: string}) {
  const {t} = useI18n()
  return value ? <div className="notice" role="status">{t(value)}</div> : null
}

export function Err({value}: {value: string}) {
  const {t} = useI18n()
  return value ? <div className="error" role="alert">{t(value)}</div> : null
}

export function Pill({value}: {value: unknown}) {
  const {language, t} = useI18n()
  const text = String(value ?? '—')
  const tone = ['critical', 'urgent', 'failed', 'denied', 'error'].includes(text) ? 'red' :
    ['high', 'warning', 'open', 'partial'].includes(text) ? 'amber' :
    ['resolved', 'success', 'active', 'done', 'ok', 'true'].includes(text) ? 'green' : 'blue'
  return <span className={'pill ' + tone}>{typeof value === 'boolean' ? t(value ? 'Sí' : 'No') : statusLabel(language, text)}</span>
}

const pills = new Set(['status','priority','severity','outcome','asset_type','environment'])
const dates = new Set(['created_at','started_at','finished_at','detected_at','evaluated_at','date_added','due_at','score_date','epss_date'])

export function DataTable({rows, columns, onEdit}: {rows: any[]; columns: string[]; onEdit?: (row: any) => void}) {
  const {language, locale, t} = useI18n()
  if (!rows.length) return <Empty/>
  function cell(column: string, value: unknown) {
    if (typeof value === 'boolean' || pills.has(column)) return <Pill value={value}/>
    if (dates.has(column)) return formatDate(value, locale)
    if (typeof value === 'number') {
      if (column === 'id' || column.endsWith('_id') || column === 'status_code') return String(value)
      if (column === 'epss' || column === 'percentile') return value.toLocaleString(locale, {style:'percent', maximumFractionDigits:2})
      return value.toLocaleString(locale, {maximumFractionDigits:2})
    }
    return typeof value === 'object' && value !== null ? JSON.stringify(value) : String(value ?? '—').slice(0,110)
  }
  return <div className="table-wrap"><table>
    <thead><tr>{columns.map(column => <th scope="col" key={column}>{fieldLabel(language, column)}</th>)}{onEdit && <th scope="col">{t('Acción')}</th>}</tr></thead>
    <tbody>{rows.map((row, index) => <tr key={row.id ?? index}>
      {columns.map(column => <td key={column}>{cell(column, row[column])}</td>)}
      {onEdit && <td><button className="small" onClick={() => onEdit(row)}>{t('Editar')}</button></td>}
    </tr>)}</tbody>
  </table></div>
}
