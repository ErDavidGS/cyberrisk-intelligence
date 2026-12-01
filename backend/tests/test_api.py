from app.models import entities as m

def test_health(client):
    assert client.get('/health').status_code==200
    assert client.get('/api/v1/dashboard').status_code==401


def test_login_logout_and_user(client,auth_headers):
    response=client.get('/api/v1/auth/me',headers=auth_headers)
    assert response.status_code==200
    assert response.json()['role']=='superadmin'
    assert client.post('/api/v1/auth/logout',headers=auth_headers).status_code==200
    assert client.get('/api/v1/auth/me',headers=auth_headers).status_code==401


def test_inventory_and_risk_crud(client,auth_headers):
    a=client.post('/api/v1/resources/assets',headers=auth_headers,json={'name':'lab-host','criticality':5})
    assert a.status_code==201,a.text
    aid=a.json()['id']
    v=client.post('/api/v1/resources/vulnerabilities',headers=auth_headers,json={'cve_id':'CVE-2021-44228','title':'Observed in local scanner','cvss':10})
    assert v.status_code==201,v.text
    vid=v.json()['id']
    relation=client.post('/api/v1/resources/asset_vulnerabilities',headers=auth_headers,json={'asset_id':aid,'vulnerability_id':vid})
    assert relation.status_code==201,relation.text
    assert client.post('/api/v1/resources/asset_vulnerabilities',headers=auth_headers,json={'asset_id':aid,'vulnerability_id':vid}).status_code==409
    assert client.post('/api/v1/resources/vulnerabilities',headers=auth_headers,json={'cve_id':'not-a-cve'}).status_code==422
    rows=client.get('/api/v1/radar',headers=auth_headers).json()['items']
    assert len(rows)==1 and rows[0]['epss'] is None and rows[0]['kev'] is False
    result=client.patch(f'/api/v1/resources/assets/{aid}',headers=auth_headers,json={'criticality':4})
    assert result.status_code==200
    assert client.get('/api/v1/dashboard',headers=auth_headers).json()['assets']==1


def test_rbac(client,db,auth_headers):
    from sqlalchemy import select
    role=db.scalar(select(m.Role).where(m.Role.name=='viewer'))
    created=client.post('/api/v1/access/users',headers=auth_headers,json={'email':'viewer@example.test','full_name':'Viewer','password':'ViewerStrongPass123!','role_id':role.id})
    assert created.status_code==201,created.text
    login=client.post('/api/v1/auth/login',json={'email':'viewer@example.test','password':'ViewerStrongPass123!'})
    assert login.status_code==200
    h={'Authorization':'Bearer '+login.json()['access_token']}
    assert client.get('/api/v1/dashboard',headers=h).status_code==200
    assert client.get('/api/v1/audit',headers=h).status_code==403
    assert client.post('/api/v1/resources/assets',headers=h,json={'name':'forbidden'}).status_code==403


def test_report_formats(client,auth_headers):
    for ext,magic in [('pdf',b'%PDF'),('docx',b'PK'),('xlsx',b'PK')]:
        r=client.post('/api/v1/reports/generate',headers=auth_headers,json={'kind':'operational','format':ext})
        assert r.status_code==200,(ext,r.text[:300])
        assert r.content.startswith(magic)


def test_navigation_audit(client,auth_headers):
    r=client.post('/api/v1/navigation',headers=auth_headers,json={'module':'assets','action':'enter'})
    assert r.status_code==200
    audit=client.get('/api/v1/audit?module=assets',headers=auth_headers)
    assert audit.status_code==200
    assert any(x['action']=='navigation_enter' for x in audit.json()['items'])
