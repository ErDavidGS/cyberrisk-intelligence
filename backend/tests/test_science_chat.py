from pathlib import Path

import pytest
from sqlalchemy import select

from app.models.entities import AuditLog, Role, User
from app.core.security import hash_password
from app.risk import contributions, evaluate


@pytest.mark.parametrize(('kev','epss','cvss','criticality','score','priority'), [
    (False, None, None, 3, 6, 'low'), (False, 0, 0, 1, 2, 'low'),
    (False, .2, 10, 5, 30, 'medium'), (False, 1, 10, 5, 50, 'medium'),
    (True, None, None, 1, 52, 'critical'), (True, 1, 10, 5, 100, 'critical'),
])
def test_risk_boundaries(kev, epss, cvss, criticality, score, priority):
    calculated = evaluate(kev, epss, cvss, criticality)
    assert calculated[:2] == (score, priority)
    assert (contributions(kev, epss, cvss, criticality)['EPSS'] is None) == (epss is None)


def test_chat_audit_channel_and_localization(client, db, auth_headers, monkeypatch):
    from app.core import config
    monkeypatch.setattr(config, 'ASSISTANT_PROVIDER', 'deterministic')
    question = 'Explain the risk formula with marker confidential-123'
    res = client.post('/api/v1/ai/chat', headers=auth_headers, json={'question':question, 'language':'en', 'channel':'voice'})
    assert res.status_code == 200
    assert res.json()['mode'] == 'deterministic'
    assert 'asset criticality' in res.json()['answer']
    db.expire_all()
    event = db.scalar(select(AuditLog).where(AuditLog.action == 'chat'))
    assert event.details['channel'] == 'voice'
    assert question not in str(event.details)
    assert event.http_method == 'POST' and event.status_code == 200
    assert event.correlation_id == res.headers['X-Request-ID']
    audit = client.get('/api/v1/audit', headers=auth_headers, params={'search':event.correlation_id,'size':1})
    assert audit.json()['total'] == 1


def test_scientific_api_requires_radar(client, db, auth_headers):
    assert client.get('/api/v1/science/findings').status_code == 401
    asset = client.post('/api/v1/resources/assets', headers=auth_headers, json={'name':'=QA example','criticality':5}).json()
    vuln = client.post('/api/v1/resources/vulnerabilities', headers=auth_headers, json={'cve_id':'CVE-2024-12345','cvss':10}).json()
    link = client.post('/api/v1/resources/asset_vulnerabilities', headers=auth_headers,
                       json={'asset_id':asset['id'],'vulnerability_id':vuln['id']})
    assert link.status_code == 201
    url = '/api/v1/science/findings'
    response = client.get(url, headers=auth_headers, params={'cve':vuln['cve_id'],'asset_id':asset['id']})
    row = response.json()['items'][0]
    assert (row['risk_score'], row['priority']) == evaluate(False, None, 10, 5)[:2]
    assert row['epss'] is None
    csv = client.get(url, headers=auth_headers, params={'format':'csv'}).text
    assert "'=QA example" in csv

    role = db.scalar(select(Role).where(Role.name == 'viewer'))
    db.add(User(email='reader@example.test', full_name='Reader', role_id=role.id, password_hash=hash_password('TemporaryTestPass000!')))
    db.commit()
    login = client.post('/api/v1/auth/login', json={'email':'reader@example.test','password':'TemporaryTestPass000!'})
    headers = {'Authorization':'Bearer '+login.json()['access_token']}
    assert client.get(url, headers=headers).status_code == 200
    assert client.get('/api/v1/audit', headers=headers).status_code == 403
    assert client.post('/api/v1/ai/chat', headers=headers, json={'question':'Show alerts'}).status_code == 403


def test_streamlit_policy_and_language():
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    path = Path(__file__).resolve().parents[2] / 'streamlit_app/app.py'
    app = AppTest.from_file(str(path), default_timeout=20).run()
    assert not app.exception
    assert app.title[0].value == 'Motor Científico'
    app.checkbox(key='simulation_kev').check()
    app.run()
    assert '56/100' in app.metric[0].value
    app.sidebar.radio[0].set_value('English')
    app.run()
    assert not app.exception
    assert app.title[0].value == 'Scientific Engine'
    assert '56/100' in app.metric[0].value
