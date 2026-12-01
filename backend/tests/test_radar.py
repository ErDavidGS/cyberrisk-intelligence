from sqlalchemy import select
from app.models import entities as m
from app.services.radar import evaluate,sync_sources


def test_risk_semantics():
    a=evaluate(True,None,None,5)
    assert a[1]=='critical'
    b=evaluate(False,0.97,9.8,3)
    assert b[1]!='critical' or b[0]>=80
    assert 'unavailable' in evaluate(False,None,None,3)[2]


def test_sync_is_idempotent_with_official_shape(client,db,auth_headers,monkeypatch):
    a=client.post('/api/v1/resources/assets',headers=auth_headers,json={'name':'critical asset','criticality':5}).json()
    v=client.post('/api/v1/resources/vulnerabilities',headers=auth_headers,json={'cve_id':'CVE-2021-44228','title':'scanner finding','cvss':10}).json()
    client.post('/api/v1/resources/asset_vulnerabilities',headers=auth_headers,json={'asset_id':a['id'],'vulnerability_id':v['id']})
    import app.services.radar as service
    monkeypatch.setattr(service,'get_kev',lambda:{'source_url':'https://www.cisa.gov/...','version':'test-replayed-fixture','entries':[{'cveID':'CVE-2021-44228','vendorProject':'sample vendor','product':'sample product','vulnerabilityName':'a known issue','dateAdded':'2021-12-01'}]})
    monkeypatch.setattr(service,'get_epss',lambda cves:{'CVE-2021-44228':{'cve_id':'CVE-2021-44228','epss':0.8,'percentile':0.98,'date':'2026-11-04'}})
    x=client.post('/api/v1/radar/sync',headers=auth_headers)
    assert x.status_code==200,x.text
    assert x.json()['alerts_created']==1 and x.json()['tickets_created']==1
    y=client.post('/api/v1/radar/sync',headers=auth_headers)
    assert y.status_code==200
    assert y.json()['alerts_created']==0 and y.json()['tickets_created']==0
    assert db.scalar(select(m.Alert).where(m.Alert.cve_id=='CVE-2021-44228'))
    assert db.query(m.Ticket).count()==1
    assert db.query(m.EpssScore).count()==1


def test_sources_error_no_fake_success(client,db,auth_headers,monkeypatch):
    import app.services.radar as service
    monkeypatch.setattr(service,'get_kev',lambda:(_ for _ in ()).throw(RuntimeError('Source unavailable')))
    r=client.post('/api/v1/radar/sync',headers=auth_headers)
    assert r.status_code==502
    last=db.scalar(select(m.SyncRun).order_by(m.SyncRun.id.desc()))
    assert last.status=='failed'
