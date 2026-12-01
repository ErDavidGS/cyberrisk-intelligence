"""Read-only assistant using explicit intents and the application's existing permissions."""
import re
import unicodedata
from collections import Counter
from urllib.parse import urlsplit

import httpx
from sqlalchemy import func, select

from app.core import config
from app.core.security import has_permission
from app.models import entities as m
from app.risk import FORMULA
from app.services.radar import radar_rows

TERMS = {
    'formula': r'formula|metodolog|methodolog|calculo|calculation|diferencia|difference|^que (es|significa) (kev|epss)|^what (is|does) (kev|epss)',
    'mitigation': r'mitiga|remedia|patch|parche',
    'sync': r'sincron|synchron|sync|historial de fuentes|source history',
    'alerts': r'alert',
    'tickets': r'ticket',
    'distribution': r'distribu',
    'critical': r'critic|priorit|resum|summary|top risk',
    'assets': r'activo|asset',
    'catalog': r'kev|epss|cve|vulnerabil',
    'risk': r'riesg|risk',
}


def answer_chat(db, user, question: str, language: str):
    es = language == 'es'

    def label(spanish, english):
        return spanish if es else english

    plain = ''.join(c for c in unicodedata.normalize('NFD', question.casefold()) if not unicodedata.combining(c))
    cve = re.search(r'\bCVE-\d{4}-\d{4,}\b', question.upper())
    intent = next((key for key, pattern in TERMS.items() if re.search(pattern, plain)), None)
    absent = label('sin dato', 'unavailable')
    empty = label('No hay registros para esta consulta.', 'No records match this query.')
    denied = label('Tu rol no permite consultar estos datos.', 'Your role cannot access these records.')
    provider = 'deterministic'
    answer = label('Pregunta por un CVE, riesgos críticos, activos, alertas, tickets, sincronizaciones o la fórmula.',
                   'Ask about a CVE, critical risks, assets, alerts, tickets, sync runs or the formula.')

    if intent == 'formula':
        answer = (
            (FORMULA.replace('asset criticality', 'criticidad del activo') if es else FORMULA) + '\n\n' +
            label('La puntuación se acota entre 0 y 100. KEV o ≥80 es crítico, ≥55 alto, ≥30 medio y el resto bajo. '
                  'EPSS estima la probabilidad de explotación durante los próximos 30 días. KEV identifica explotación '
                  'conocida. Los valores EPSS y CVSS ausentes se conservan como tales y no aportan puntos.',
                  'The score is bounded between 0 and 100. KEV or ≥80 is critical, ≥55 high, ≥30 medium and the rest low. '
                  'EPSS estimates the probability of exploitation in the next 30 days. KEV identifies known exploitation. '
                  'Missing EPSS and CVSS remain marked as missing and contribute no points.')
        )
        generated = methodology_explanation(answer, language)
        if generated:
            return {'provider': generated[0], 'mode': 'generative', 'answer': generated[1], 'source': 'local-risk-policy'}
    elif intent == 'mitigation':
        answer = label('Valida la asociación con el activo y consulta la guía del fabricante. Prioriza los hallazgos KEV, '
                       'programa la actualización recomendada, aplica controles compensatorios mientras tanto y confirma '
                       'la remediación antes de cerrar el ticket.',
                       'Verify the affected asset and consult the vendor advisory. Prioritize KEV findings, schedule the '
                       'recommended update, apply compensating controls in the meantime and verify remediation before closing the ticket.')
        if cve and has_permission(db, user, 'kev_entries:read'):
            entry = db.scalar(select(m.KevEntry).where(m.KevEntry.cve_id == cve[0], m.KevEntry.active.is_(True)))
            if entry and entry.required_action:
                answer += f'\n\n{cve[0]} · CISA KEV\n{entry.required_action}'
    elif intent in {'alerts', 'tickets', 'sync'}:
        model, code = {'alerts': (m.Alert, 'alerts:read'), 'tickets': (m.Ticket, 'tickets:read'),
                       'sync': (m.SyncRun, 'sync_runs:read')}[intent]
        answer = denied
        if has_permission(db, user, code):
            query = select(model)
            if intent != 'sync':
                closed = ('closed', 'resolved', 'dismissed')
                query = query.where(model.status.not_in(closed))
            items = db.scalars(query.order_by(model.id.desc()).limit(10)).all()
            answer = '\n'.join(f'- #{row.id} · {getattr(row, "title", "")} · {row.status}' for row in items) or empty
    elif intent in {'distribution', 'critical', 'assets', 'catalog', 'risk'}:
        answer = denied
        if cve and has_permission(db, user, 'vulnerabilities:read'):
            vuln = db.scalar(select(m.Vulnerability).where(m.Vulnerability.cve_id == cve[0]))
            answer = f'{cve[0]} · CVSS {vuln.cvss if vuln.cvss is not None else absent}' if vuln else empty
            if has_permission(db, user, 'kev_entries:read'):
                kev = db.scalar(select(m.KevEntry.id).where(m.KevEntry.cve_id == cve[0], m.KevEntry.active.is_(True)))
                answer += f'\nKEV · {label("incluido", "listed") if kev else label("sin entrada activa local", "no active local entry")}'
            if has_permission(db, user, 'epss_scores:read'):
                score = db.scalar(select(m.EpssScore).where(m.EpssScore.cve_id == cve[0]).order_by(m.EpssScore.score_date.desc()).limit(1))
                answer += f'\nEPSS · {score.epss:.2%} ({score.score_date})' if score else f'\nEPSS · {absent}'
        elif intent == 'catalog' and has_permission(db, user, 'vulnerabilities:read'):
            total = db.scalar(select(func.count()).select_from(m.Vulnerability))
            records = db.scalars(select(m.Vulnerability.cve_id).order_by(m.Vulnerability.id.desc()).limit(10)).all()
            answer = label(f'Vulnerabilidades registradas: {total}. Últimos registros', f'Registered vulnerabilities: {total}. Latest entries')
            answer += '\n' + ('\n'.join(f'- {entry}' for entry in records) or empty)
        if has_permission(db, user, 'radar:read') and (intent != 'catalog' or cve):
            rows = radar_rows(db, 1500, cve_id=cve[0] if cve else None)
            if intent == 'distribution':
                counts = Counter(row['priority'] for row in rows)
                priorities = [('critical', 'Crítico'), ('high', 'Alto'), ('medium', 'Medio'), ('low', 'Bajo')]
                answer = label(f'Distribución de {len(rows)} asociaciones consultadas', f'Distribution of {len(rows)} evaluated associations')
                answer += '\n' + '\n'.join(f'- {spanish if es else key.title()}: {counts[key]}' for key, spanish in priorities)
            else:
                if intent == 'critical' and not cve:
                    rows = [row for row in rows if row['priority'] == 'critical']
                if intent == 'assets' and 'kev' in plain:
                    rows = [row for row in rows if row['kev']]
                lines = [f'- {row["cve_id"]} · {row["asset"]} · {row["risk_score"]:.2f}/100' for row in rows[:10]]
                if intent == 'catalog' and answer != denied:
                    if lines:
                        answer += '\n\n' + '\n'.join(lines)
                else:
                    answer = '\n'.join(lines) or empty

    source = 'local-risk-policy' if intent in {'formula', 'mitigation'} and not cve else 'authorized-records'
    return {'provider': provider, 'mode': 'deterministic', 'answer': answer, 'source': source}


def methodology_explanation(facts: str, language: str):
    """Send only the public formula to a configured text provider."""
    provider = config.ASSISTANT_PROVIDER
    prompt = f'Rewrite these public risk methodology facts in {"Spanish" if language == "es" else "English"}. Keep all numbers and thresholds. {facts}'
    try:
        if provider == 'ollama':
            from langchain_ollama import ChatOllama
            model = ChatOllama(base_url=config.OLLAMA_URL, model=config.OLLAMA_MODEL, temperature=0, timeout=12)
            answer = model.invoke(prompt).content
        elif provider == 'remote' and config.ASSISTANT_REMOTE_KEY and config.ASSISTANT_REMOTE_MODEL:
            endpoint = urlsplit(config.ASSISTANT_REMOTE_URL)
            if endpoint.scheme != 'https' or not endpoint.hostname or endpoint.username or endpoint.password:
                return None
            response = httpx.post(config.ASSISTANT_REMOTE_URL, timeout=12,
                                  headers={'Authorization': f'Bearer {config.ASSISTANT_REMOTE_KEY}'},
                                  json={'model': config.ASSISTANT_REMOTE_MODEL, 'max_tokens': 500,
                                        'messages': [{'role': 'user', 'content': prompt}]})
            response.raise_for_status()
            answer = response.json()['choices'][0]['message']['content']
        else:
            return None
        if isinstance(answer, str) and answer.strip():
            return provider, f'{facts}\n\n{answer.strip()[:5000]}'
    except Exception:
        return None
    return None
