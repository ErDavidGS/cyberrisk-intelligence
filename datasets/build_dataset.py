"""Validate official downloads, join by CVE and record reproducible provenance."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
KEV = 'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'
MIRROR = 'https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json'
EPSS = 'https://epss.empiricalsecurity.com/epss_scores-current.csv.gz'
FIELDS = ['cve_id', 'vendor', 'product', 'date_added', 'kev']
CVE = re.compile(r'CVE-\d{4}-\d{4,}')


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'CyberRisk-Intelligence/1.0'}), timeout=90) as response:
        data = response.read(12_000_001)
    if len(data) > 12_000_000:
        raise ValueError('Source exceeded the 12 MB download limit')
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': digest(path.read_bytes()), 'rows': len(rows)}


def build(kev_bytes, epss_bytes, kev_source, epss_source, acquired):
    catalog = json.loads(kev_bytes)
    vulnerabilities = catalog['vulnerabilities']
    if len(vulnerabilities) != catalog['count'] or not vulnerabilities:
        raise ValueError('CISA KEV catalog count mismatch')
    rows = []
    for entry in vulnerabilities:
        if not CVE.fullmatch(entry['cveID']):
            raise ValueError('Invalid CISA CVE identifier')
        rows.append({'cve_id': entry['cveID'], 'vendor': entry['vendorProject'], 'product': entry['product'],
                     'date_added': entry['dateAdded'], 'kev': 1})
    rows.sort(key=lambda row: row['cve_id'])
    ids = {row['cve_id'] for row in rows}
    if len(ids) != len(rows):
        raise ValueError('CISA catalog has duplicate CVE identifiers')

    epss_by_cve = {}
    with gzip.open(io.BytesIO(epss_bytes), 'rt', encoding='utf-8', newline='') as file:
        header = next(file).strip()
        model, date = re.fullmatch(r'#model_version:([^,]+),score_date:(\d{4}-\d{2}-\d{2})[^,]*', header).groups()
        scores = csv.DictReader(file)
        if scores.fieldnames != ['cve','epss','percentile']:
            raise ValueError('Unexpected EPSS fields')
        count = 0
        for score in scores:
            if not CVE.fullmatch(score['cve']) or not all(0 <= float(score[key]) <= 1 for key in ('epss','percentile')):
                raise ValueError('Invalid EPSS score or CVE')
            count += 1
            if score['cve'] in ids:
                if score['cve'] in epss_by_cve:
                    raise ValueError('Duplicate EPSS scores within the join')
                epss_by_cve[score['cve']] = {key:score[key] for key in ('epss','percentile')}
        if not count or not epss_by_cve:
            raise ValueError('No FIRST scores matched the KEV snapshot')

    joined = [{**row, **epss_by_cve.get(row['cve_id'], {}),
               'epss_date': date if row['cve_id'] in epss_by_cve else ''} for row in rows]
    raw = ROOT / 'raw'
    processed = ROOT / 'processed'
    raw.mkdir(exist_ok=True)
    processed.mkdir(exist_ok=True)
    (raw / 'cisa-kev.json').write_bytes(kev_bytes)
    (raw / 'epss-scores.csv.gz').write_bytes(epss_bytes)
    manifest = {
        'original_research_dataset': None,
        'acquired_at_utc': acquired,
        'kev': {'source': kev_source, 'official_endpoint': KEV, 'catalog_version': catalog['catalogVersion'],
                'date_released': catalog['dateReleased'], 'records': len(rows), 'license': 'CC0-1.0', 'sha256': digest(kev_bytes)},
        'epss': {'source': epss_source, 'archive': 'https://github.com/empiricalsec/epss_scores',
                 'score_date': date, 'model_version': model, 'records': count, 'sha256': digest(epss_bytes),
                 'attribution': 'FIRST EPSS SIG / Empirical Security'},
        'join': {'method':'CVE left join from KEV; missing scores are blank; no scoring without inventory',
                 'matched': len(epss_by_cve), 'missing': len(rows) - len(epss_by_cve)},
        'processed': [write_csv(processed / 'kev.csv', FIELDS, rows),
                      write_csv(processed / 'kev_epss.csv', FIELDS + ['epss','percentile','epss_date'], joined)],
    }
    (ROOT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kev-file', type=Path)
    parser.add_argument('--epss-file', type=Path)
    parser.add_argument('--kev-official-mirror', action='store_true')
    parser.add_argument('--epss-date', type=date.fromisoformat, help='Download the dated EPSS snapshot')
    parser.add_argument('--verify', action='store_true', help='Reproduce the published manifest from exactly those inputs')
    args = parser.parse_args()
    kev_source = MIRROR if args.kev_official_mirror else KEV
    manifest_path = ROOT / 'manifest.json'
    recorded = json.loads(manifest_path.read_bytes()) if manifest_path.exists() else {}
    epss_source = EPSS.replace('current', args.epss_date.isoformat()) if args.epss_date else EPSS
    if args.verify:
        if not recorded:
            parser.error('--verify requires the recorded manifest')
        epss_source = recorded['epss']['source']
        kev_source = recorded['kev']['source']
        args.kev_file = args.kev_file or ROOT / 'raw/cisa-kev.json'
        local_scores = ROOT / 'raw/epss-scores.csv.gz'
        if args.epss_file is None and local_scores.is_file():
            args.epss_file = local_scores
    kev = args.kev_file.read_bytes() if args.kev_file else download(kev_source)
    epss = args.epss_file.read_bytes() if args.epss_file else download(epss_source)
    if args.verify and (digest(kev) != recorded['kev']['sha256'] or digest(epss) != recorded['epss']['sha256']):
        raise ValueError('The raw files do not match the recorded snapshot')
    acquired = datetime.now(timezone.utc).isoformat(timespec='seconds')
    if recorded and digest(kev) == recorded['kev']['sha256'] and digest(epss) == recorded['epss']['sha256']:
        acquired = recorded['acquired_at_utc']
        kev_source = recorded['kev']['source']
    header_date = re.match(r'.*score_date:(\d{4}-\d{2}-\d{2})', gzip.GzipFile(fileobj=io.BytesIO(epss)).readline().decode())
    if not header_date or (args.epss_date and args.epss_date.isoformat() != header_date[1]):
        raise ValueError('EPSS header date is missing or differs from the requested date')
    manifest = build(kev, epss, kev_source, EPSS.replace('current', header_date[1]), acquired)
    if args.verify and manifest['processed'] != recorded['processed']:
        raise ValueError('Processed hashes differ from the recorded snapshot')
    print(json.dumps(manifest['join']))


if __name__ == '__main__':
    main()
