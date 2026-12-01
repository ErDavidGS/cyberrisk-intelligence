import {useEffect, useState} from 'react'
import {api} from '../services/api'
import {DataTable, Err, Loading, Panel} from '../components/Panel'
import {useI18n} from '../locales/Preferences'
import {statusLabel} from '../locales/labels'

const filters = [
  ['search','Buscar evento','search'], ['user_id','ID de usuario','number'], ['module','Módulo','text'],
  ['action','Acción','text'], ['date_from','Desde','date'], ['date_to','Hasta','date'],
] as const
const columns = ['id','created_at','user_id','role','module','action','resource','outcome','http_method','status_code','correlation_id','ip_address']
const pageSize = 30

export default function Audit() {
  const {language, locale, t} = useI18n()
  const [query, setQuery] = useState({page:1, filters:''})
  const [result, setResult] = useState({items:[], total:0})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const abort = new AbortController()
    setLoading(true)
    setError('')
    api(`/api/v1/audit?page=${query.page}&size=${pageSize}&${query.filters}`, {signal:abort.signal})
      .then(data => {if (!abort.signal.aborted) setResult(data)})
      .catch(failure => {if (!abort.signal.aborted) setError((failure as Error).message)})
      .finally(() => {if (!abort.signal.aborted) setLoading(false)})
    return () => abort.abort()
  }, [query])

  return <>
    <div className="page-head"><div><h2>{t('Bitácora de auditoría')}</h2><p>{t('Accesos, operaciones y cambios rastreados en el servidor')}</p></div></div>
    <Err value={error}/>
    <Panel title="Eventos auditados">
      <form className="audit-filters" onSubmit={event => {
        event.preventDefault()
        const parameters = new URLSearchParams()
        for (const [key, input] of new FormData(event.currentTarget)) {
          const value = String(input).trim()
          if (value) parameters.set(key, key === 'date_to' ? value + 'T23:59:59.999999Z' : key === 'date_from' ? value + 'T00:00:00Z' : value)
        }
        setQuery({page:1, filters:parameters.toString()})
      }}>
        {filters.map(([key, label, type]) => <label key={key}>{t(label)}<input name={key} type={type} min={type === 'number' ? 1 : undefined} maxLength={120}/></label>)}
        <label>{t('Resultado')}<select name="outcome">
          <option value="">{t('Todos los resultados')}</option>
          {['ok','warning','denied','error'].map(value => <option key={value} value={value}>{statusLabel(language,value)}</option>)}
        </select></label>
        <button type="submit">{t('Filtrar')}</button>
      </form>
      {loading ? <Loading/> : !error && <>
        <DataTable rows={result.items} columns={columns}/>
        <div className="pagination">
          <button disabled={query.page <= 1} onClick={() => setQuery(previous => ({...previous, page:previous.page-1}))}>{t('Anterior')}</button>
          <span>{t('Página')} {query.page.toLocaleString(locale)} / {Math.max(1, Math.ceil(result.total/pageSize)).toLocaleString(locale)}</span>
          <button disabled={query.page * pageSize >= result.total} onClick={() => setQuery(previous => ({...previous, page:previous.page+1}))}>{t('Siguiente')}</button>
        </div>
      </>}
    </Panel>
  </>
}
