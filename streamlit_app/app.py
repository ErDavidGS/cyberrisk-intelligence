"""Independent Streamlit interface to the shared policy and authorized FastAPI data."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.risk import FORMULA, PRIORITIES, contributions, evaluate


st.set_page_config(page_title='CyberRisk | Scientific Engine', layout='wide')
lang = st.sidebar.radio('Idioma / Language', ('Español', 'English'), horizontal=True)


def t(es, en):
    return es if lang == 'Español' else en


def api_base():
    configured = os.getenv('CYBERRISK_API_URL')
    if not configured:
        try:
            configured = st.secrets.get('CYBERRISK_API_URL', '')
        except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
            return ''
    base = urlsplit(configured)
    if base.username or base.password or base.query or base.fragment or base.path.strip('/'):
        return ''
    if base.hostname and (base.scheme == 'https' or (base.scheme == 'http' and base.hostname in {'127.0.0.1', 'localhost'})):
        return configured.rstrip('/')
    return ''


def request(method, path, **kwargs):
    token = st.session_state.get('access_token')
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    response = httpx.request(method, api_base() + path, headers=headers, timeout=20, **kwargs)
    response.raise_for_status()
    return response


def status_error(exc):
    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 401:
        st.session_state.pop('access_token', None)
        st.error(t('Credenciales inválidas o sesión vencida.', 'Invalid credentials or expired session.'))
    elif isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 403:
        st.error(t('Tu rol no tiene acceso al Radar.', 'Your role cannot access the Radar.'))
    else:
        st.error(t('La API no está disponible. Reintenta en unos segundos.', 'The API is unavailable. Retry in a few seconds.'))


def inventory():
    if not api_base():
        st.info(t('Configura CYBERRISK_API_URL para consultar inventario.', 'Set CYBERRISK_API_URL to query inventory.'))
        return
    if not st.session_state.get('access_token'):
        with st.form('api_login', clear_on_submit=True):
            email = st.text_input(t('Correo electrónico', 'Email'))
            password = st.text_input(t('Contraseña', 'Password'), type='password')
            if st.form_submit_button(t('Iniciar sesión en CyberRisk', 'Sign in to CyberRisk')):
                try:
                    res = request('POST', '/api/v1/auth/login', json={'email': email, 'password': password})
                    st.session_state.access_token = res.json()['access_token']
                    st.rerun()
                except httpx.HTTPError as exc:
                    status_error(exc)
        return
    if st.button(t('Cerrar sesión', 'Sign out'), key='logout'):
        try:
            request('POST', '/api/v1/auth/logout')
        except httpx.HTTPError:
            pass
        st.session_state.pop('access_token', None)
        st.session_state.pop('query_filters', None)
        st.rerun()
    with st.form('finding_filters'):
        cve_field, asset_field, priority_field = st.columns(3)
        cve = cve_field.text_input('CVE', key='inventory_cve').upper().strip()
        asset = asset_field.number_input(t('ID del activo (0 = todos)', 'Asset ID (0 = all)'), min_value=0, step=1, key='inventory_asset')
        names = dict(zip(PRIORITIES, t(('Crítico', 'Alto', 'Medio', 'Bajo'), ('Critical', 'High', 'Medium', 'Low'))))
        priority = priority_field.selectbox(t('Prioridad', 'Priority'), ('', *PRIORITIES), key='inventory_priority',
                                            format_func=lambda value: names.get(value, t('Todas', 'All')))
        if st.form_submit_button(t('Consultar', 'Load findings')):
            st.session_state.query_filters = {key: value for key, value in {'cve': cve, 'asset_id': asset, 'priority': priority}.items() if value}
    filters = st.session_state.get('query_filters', {})
    try:
        with st.spinner(t('Consultando a CyberRisk…', 'Loading CyberRisk data…')):
            result = request('GET', '/api/v1/science/findings', params=filters).json()
        if result['bounded']:
            st.warning(t('Ventana de 1 500 asociaciones. Filtra por activo o CVE para acotar la consulta.', 'Window of 1,500 associations. Filter by asset or CVE to narrow the query.'))
        provenance = result['provenance']
        st.caption(f"{t('Fuente: Inventario autorizado', 'Source: Authorized inventory')} · CISA KEV {provenance['kev_version'] or '—'} · {provenance['synchronized_at'] or '—'} · FIRST EPSS")
        rows = pd.DataFrame(result['items'])
        if rows.empty:
            st.info(t('La consulta no devolvió hallazgos.', 'No findings matched the query.'))
            return
        n, kev, epss = st.columns(3)
        n.metric(t('Asociaciones', 'Associations'), len(rows))
        kev.metric(t('En CISA KEV', 'In CISA KEV'), int(rows['kev'].sum()))
        epss.metric(t('Con puntuación EPSS', 'With an EPSS score'), int(rows['epss'].notna().sum()))
        st.subheader(t('Distribución de prioridades', 'Priority distribution'))
        st.bar_chart(rows['priority'].value_counts().reindex(PRIORITIES, fill_value=0).rename(index=names))
        st.subheader(t('Ranking de riesgos', 'Risk ranking'))
        visible = rows.assign(priority=rows.priority.map(names)).rename(columns={'asset':t('Activo','Asset'), 'criticality':t('Criticidad','Criticality'),
                             'epss_date':t('Fecha EPSS','EPSS date'), 'risk_score':t('Riesgo','Risk'), 'priority':t('Prioridad','Priority')})
        st.dataframe(visible, hide_index=True, width='stretch')
        if st.button(t('Preparar CSV autorizado', 'Prepare authorized CSV')):
            csv = request('GET', '/api/v1/science/findings', params={**filters, 'format': 'csv'}).content
            st.download_button(t('Descargar CSV', 'Download CSV'), csv, 'cyberrisk-findings.csv', 'text/csv', on_click='ignore')
    except httpx.HTTPError as exc:
        if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 422:
            st.error(t('Usa un CVE con formato CVE-AAAA-NNNN.', 'Use a CVE in the CVE-YYYY-NNNN format.'))
        else:
            status_error(exc)


st.title(t('Motor Científico', 'Scientific Engine'))
st.caption('CyberRisk Intelligence · CASO08')
simulator, records, public = st.tabs([t('Simulador de riesgo', 'Risk simulator'), t('Inventario autorizado', 'Authorized inventory'), t('Datos oficiales', 'Official data')])
with simulator:
    st.info(t('Escenario hipotético. Usa estas entradas para explorar la política de priorización.', 'Hypothetical scenario. Use these inputs to explore the prioritization policy.'))
    left, right = st.columns(2)
    kev = left.checkbox(t('Incluido en CISA KEV', 'Listed in CISA KEV'), key='simulation_kev')
    criticality = left.slider(t('Criticidad del activo', 'Asset criticality'), 1, 5, 3, key='simulation_criticality')
    epss = right.number_input('EPSS', min_value=0.0, max_value=1.0, value=None, format='%.6f', step=0.01, key='simulation_epss')
    cvss = right.number_input('CVSS', min_value=0.0, max_value=10.0, value=None, step=0.1, key='simulation_cvss')
    score, priority, _ = evaluate(kev, epss, cvss, criticality)
    priorities = dict(zip(PRIORITIES, t(('Crítico', 'Alto', 'Medio', 'Bajo'), ('Critical', 'High', 'Medium', 'Low'))))
    st.metric(t('Riesgo calculado', 'Calculated risk'), f'{score:g}/100 · {priorities[priority]}')
    parts = contributions(kev, epss, cvss, criticality)
    parts[t('Criticidad', 'Criticality')] = parts.pop('criticality')
    st.bar_chart(pd.Series({key: value for key, value in parts.items() if value is not None}, name=t('Puntos', 'Points')))
    st.code(t(FORMULA.replace('asset criticality', 'criticidad del activo'), FORMULA), language=None)
    st.write(t('Crítico si KEV o ≥ 80, alto ≥ 55, medio ≥ 30, bajo en los demás casos. Los valores ausentes se conservan y no aportan puntos.',
               'Critical if KEV or ≥ 80, high ≥ 55, medium ≥ 30, low otherwise. Missing values are retained and contribute no points.'))
with records:
    if st.checkbox(t('Abrir consulta de inventario', 'Open inventory query'), key='show_inventory'):
        inventory()
with public:
    st.caption(t('Catálogo público. La prioridad del inventario depende de la asociación con activos autorizados.', 'Public catalog. Inventory priority depends on associations with authorized assets.'))
    manifest_path = ROOT / 'datasets' / 'manifest.json'
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        joined_path = ROOT / 'datasets' / 'processed' / 'kev_epss.csv'
        public_path = ROOT / 'datasets' / 'processed' / 'kev.csv'
        available_path = joined_path if joined_path.exists() else public_path
        st.markdown(f"[CISA KEV]({manifest['kev']['source']}) · {manifest['kev']['date_released']} · [FIRST EPSS](https://www.first.org/epss/data)")
        dataset = pd.read_csv(available_path)
        if 'epss' in dataset:
            st.caption(f"FIRST EPSS · {manifest['epss']['score_date']} · FIRST EPSS SIG / Empirical Security")
        else:
            st.caption(t('Para combinar la copia local con EPSS ejecuta el script de datasets.', 'Run the dataset script to join the local copy with EPSS.'))
        cve_filter = st.text_input(t('Buscar CVE en el catálogo público', 'Find a CVE in the public catalog'), key='public_cve')
        if cve_filter:
            dataset = dataset[dataset.cve_id.str.contains(cve_filter.strip(), case=False, regex=False)]
        st.dataframe(dataset, hide_index=True, width='stretch')
    else:
        st.info(t('Dataset público pendiente de descarga.', 'Public dataset pending download.'))
