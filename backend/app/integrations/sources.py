"""Official public CISA KEV and FIRST EPSS data; network errors are not fabricated."""
from collections.abc import Iterable
import httpx
from app.core import config


def get_kev() -> dict:
    last_error = None
    for url in (config.KEV_URL, config.KEV_MIRROR_URL):
        try:
            with httpx.Client(timeout=45, follow_redirects=True, headers={'User-Agent':'CyberRisk-Intelligence/1.0'}) as client:
                resp = client.get(url)
                resp.raise_for_status()
                data = resp.json()
            entries = data.get('vulnerabilities')
            if not isinstance(entries, list) or not entries or any('cveID' not in row for row in entries):
                raise ValueError('Unexpected KEV schema')
            if 'count' in data and int(data['count']) != len(entries):
                raise ValueError('KEV count mismatch, refusing truncated catalog')
            return {'source_url':url, 'version':str(data.get('catalogVersion','')),'entries':entries}
        except (httpx.HTTPError, ValueError, TypeError) as err:
            last_error = err
    raise RuntimeError(f'Cannot retrieve a valid CISA KEV catalog: {last_error}')


def get_epss(cves: list[str]) -> dict:
    """FIRST API is a lookup service: query only CVEs from the inventory."""
    scores: dict = {}
    if not cves:
        return scores
    with httpx.Client(timeout=35, follow_redirects=True) as client:
        for i in range(0, len(cves), 35):
            batch = cves[i:i + 35]
            response = client.get(config.EPSS_URL, params={'cve': ','.join(batch), 'limit': 100})
            response.raise_for_status()
            data = response.json()
            if data.get('status') != 'OK' or not isinstance(data.get('data'), list):
                raise RuntimeError('Invalid FIRST EPSS response')
            for record in data['data']:
                cve = record.get('cve')
                if cve in batch and isinstance(record.get('epss'), (str,float,int)):
                    score = float(record['epss']); percentile = float(record['percentile'])
                    if not 0 <= score <= 1 or not 0 <= percentile <= 1:
                        raise ValueError('Invalid EPSS probability/percentile')
                    scores[cve] = {'cve_id':cve, 'epss':score, 'percentile':percentile, 'date':record.get('date','')}
    return scores
