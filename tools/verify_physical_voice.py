"""Open native Edge for an operator to run the physical microphone check."""
import json
from pathlib import Path
from time import monotonic

from playwright.sync_api import Error, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
QA_ORIGIN = 'http://127.0.0.1:5174'


def run():
    account = json.loads((ROOT / '.runtime/qa-8001.json').read_bytes())
    evidence = ROOT / '.runtime/final-evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=False)
        context = browser.new_context(viewport={'width': 1160, 'height': 740})
        page = context.new_page()
        page.goto(QA_ORIGIN)
        page.locator('input[type=email]').fill(account['email'])
        page.locator('input[type=password]').fill(account['password'])
        page.locator('form button[type=submit]').click()
        page.get_by_role('button', name='CyberRisk Assistant').click()
        expect(page.get_by_role('textbox', name='Mensaje')).to_be_visible()
        supported = page.evaluate('Boolean(window.SpeechRecognition || window.webkitSpeechRecognition)')
        print(f'Edge listo para la prueba física. Constructor de voz disponible: {supported}', flush=True)
        records = []

        def inspect_voice(response):
            if not response.url.endswith('/api/v1/ai/chat') or not response.ok:
                return
            body = response.request.post_data_json
            if body.get('channel') != 'voice':
                return
            correlation = response.headers.get('x-request-id')
            if not correlation:
                return
            authorization = response.request.header_value('authorization')
            audit = context.request.get(QA_ORIGIN + '/api/v1/audit', params={'search': correlation},
                                        headers={'Authorization': authorization})
            matches = audit.json().get('items', []) if audit.ok else []
            if not any(event.get('details', {}).get('channel') == 'voice' for event in matches):
                return
            records.append({'language': body['language'], 'channel': 'voice', 'status': response.status,
                            'engine': response.json().get('mode'), 'audit': True})
            (evidence / 'physical-voice.json').write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
            print('Solicitud de voz auditada en ' + body['language'], flush=True)

        page.on('response', inspect_voice)
        deadline = monotonic() + 900
        try:
            while monotonic() < deadline and not page.is_closed():
                page.wait_for_timeout(500)
        except Error:
            if not page.is_closed():
                raise
        finally:
            browser.close()


if __name__ == '__main__':
    run()
