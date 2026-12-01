"""Offline structural checks for JMeter artifacts and evidence parser. Does NOT run JMeter."""
import csv
import importlib.util
from pathlib import Path
from xml.etree import ElementTree as ET
from sqlalchemy import event
from app.models import entities as m
from app.services.radar import radar_rows

ROOT = Path(__file__).resolve().parents[2]
JM = ROOT / 'jmeter'


def test_jmeter_plans_cover_jdbc_modules_and_critical_radar():
    names = ['01_PostgreSQL_JDBC.jmx', '02_Modulos_API.jmx',
             '03_Radar_Critico_N.jmx', '04_Auditoria_Riesgo.jmx']
    for name in names:
        tree = ET.parse(JM / 'planes' / name)
        root = tree.getroot()
        assert root.tag == 'jmeterTestPlan'
        assert root.findall('.//ThreadGroup')
        assert root.findall('.//ResultCollector')
    a = ET.parse(JM / 'planes/01_PostgreSQL_JDBC.jmx')
    assert len(a.findall('.//JDBCSampler')) == 5
    assert len(a.findall('.//JDBCDataSource')) == 1
    b = ET.parse(JM / 'planes/02_Modulos_API.jmx')
    assert len(b.findall('.//HTTPSamplerProxy')) == 10
    c = ET.parse(JM / 'planes/03_Radar_Critico_N.jmx')
    assert len(c.findall('.//HTTPSamplerProxy')) == 1
    assert '/api/v1/radar?' in ''.join(e.text or '' for e in c.iter('stringProp'))
    for name in names:
        xml=(JM / 'planes' / name).read_text(encoding='utf-8')
        assert '301004' not in xml  # No real passwords in generated plans.
        assert '__P(threads' in xml


def test_jtl_analyzer_deduces_N_from_real_rows_only(tmp_path):
    spec=importlib.util.spec_from_file_location('analyze_jtl',JM/'tools/analizar_resultados.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for n in (5,10):
        for rep in (1,2,3):
            path=tmp_path/f'N{n}_R{rep}.jtl'
            with path.open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['elapsed','success','label','responseCode','threadName','allThreads'])
                w.writeheader()
                for i in range(n*2):
                    failed=(n==10 and rep==2 and i==0)
                    w.writerow({'elapsed':(120+i),'success':str(not failed).lower(),
                                'label':'RADAR','responseCode':'500' if failed else '200',
                                'threadName':f'N{n}R{rep}-thread-{i%n}', 'allThreads':n})
    r=mod.analyze(tmp_path,duration_sec=45,required_repetitions=3)
    assert r['N_confirmado']==5
    assert r['primer_nivel_no_conforme']==10
    assert r['niveles'][0]['errores_pct']==0
    assert r['niveles'][1]['errores'] == 1
    mod.write(tmp_path,r)
    assert (tmp_path/'resumen_escalones.csv').exists()
    assert 'N confirmado = 5' in (tmp_path/'informe_blanco.html').read_text(encoding='utf-8')


def test_radar_read_avoids_n_plus_1_queries(db):
    """The critical read should be bounded in SQL statements, independent of CVE count."""
    a=m.Asset(name='Load test asset',criticality=5)
    db.add(a)
    db.flush()
    for i in range(12):
        cv=f'CVE-2024-{10000+i}'
        v=m.Vulnerability(cve_id=cv,title=f'test {i}',cvss=7.1)
        db.add(v)
        db.flush()
        db.add(m.AssetVulnerability(asset_id=a.id,vulnerability_id=v.id))
        db.add(m.EpssScore(cve_id=cv,score_date='2026-11-01',epss=.1,percentile=.5))
    db.flush()
    from app.core.database import engine
    statements=[]
    def log_select(conn,cursor,statement,parameters,context,executemany):
        if statement.lstrip().upper().startswith('SELECT'):statements.append(statement)
    event.listen(engine,'before_cursor_execute',log_select)
    try:
        results=radar_rows(db,limit=100)
    finally:
        event.remove(engine,'before_cursor_execute',log_select)
    assert len(results)==12
    assert len(statements)<=4, f'Found {len(statements)} queries: N+1 regression'
    assert all(r['epss']==.1 for r in results)
