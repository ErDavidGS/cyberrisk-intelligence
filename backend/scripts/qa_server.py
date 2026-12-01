"""Run an isolated PostgreSQL QA server with verified local CISA/FIRST snapshots."""
import argparse
import csv
import hashlib
import json
import os
import secrets
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


def checked(path, sha256):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != sha256:
        raise ValueError(f'{path.name} does not match the dataset manifest')
    return content


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--frontend-port', type=int, default=5174)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    datasets = root / 'datasets'
    manifest = json.loads((datasets / 'manifest.json').read_bytes())
    kev = json.loads(checked(datasets / 'raw/cisa-kev.json', manifest['kev']['sha256']))
    joined = next(item for item in manifest['processed'] if item['path'].endswith('kev_epss.csv'))
    epss = dict((row['cve_id'], {'epss': float(row['epss']), 'percentile': float(row['percentile']), 'date': row['epss_date']})
                for row in csv.DictReader(checked(datasets / joined['path'], joined['sha256']).decode().splitlines()) if row['epss'])

    from app.core import config
    url = make_url(config.DATABASE_URL)
    if url.get_backend_name() != 'postgresql' or url.host not in {'localhost', '127.0.0.1'}:
        raise ValueError('QA server requires local PostgreSQL')
    schema = 'cyberrisk_qa_' + uuid4().hex[:12]
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA {schema}')
    engine.dispose()
    config.DATABASE_URL = url.update_query_dict({'options': f'-csearch_path={schema}'}).render_as_string(hide_password=False)
    config.JWT_SECRET = secrets.token_urlsafe(48)
    config.AUTOMATION_KEY = secrets.token_urlsafe(48)
    config.APP_ENV = 'development'
    config.CORS_ORIGINS = [f'http://127.0.0.1:{args.frontend_port}']
    config.ASSISTANT_PROVIDER = 'deterministic'

    from alembic import command
    from alembic.config import Config
    from app.core.database import SessionLocal
    from app.main import app
    from app.models.entities import Asset, AssetVulnerability, Vulnerability
    from app.services import radar
    from app.services.seed import seed
    import uvicorn

    email, password = 'qa-admin@example.test', secrets.token_urlsafe(24)
    alembic = Config(str(root / 'backend/alembic.ini'))
    alembic.set_main_option('script_location', str(root / 'backend/alembic'))
    command.upgrade(alembic, 'head')
    radar.get_kev = lambda: {'entries': kev['vulnerabilities'], 'version': kev['catalogVersion'],
                            'source_url': manifest['kev']['source']}
    radar.get_epss = lambda cves: {cve: epss[cve] for cve in cves if cve in epss}
    # Clearly identified QA asset associated with one verified public catalog entry.
    record = kev['vulnerabilities'][0]
    with SessionLocal() as db:
        seed(db, email, password)
        asset = Asset(name='QA isolated load asset', hostname='qa-load.invalid', criticality=5)
        vuln = Vulnerability(cve_id=record['cveID'], title=record['vulnerabilityName'])
        db.add_all([asset, vuln])
        db.flush()
        db.add(AssetVulnerability(asset_id=asset.id, vulnerability_id=vuln.id))
        db.commit()
        radar.sync_sources(db)
    runtime = root / '.runtime'
    runtime.mkdir(exist_ok=True)
    credential_file = runtime / f'qa-{args.port}.json'
    credential_file.write_text(json.dumps({'email': email, 'password': password, 'schema': schema,
                                           'cve': record['cveID'], 'pid': os.getpid()}), encoding='utf-8')
    print(f'QA schema {schema}; playback from checksummed snapshots', flush=True)
    uvicorn.run(app, host='127.0.0.1', port=args.port, access_log=False)


if __name__ == '__main__':
    main()
