"""Exercise the Windows stack against the dedicated QA PostgreSQL schema."""
import csv
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
UI = 'http://127.0.0.1:5174'


def main():
    profile = json.loads((ROOT / '.runtime/qa-8001.json').read_bytes())
    source = json.loads((ROOT / 'datasets/raw/cisa-kev.json').read_bytes())
    cve = next(item['cveID'] for item in source['vulnerabilities'] if item['cveID'] != profile['cve'])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        context = browser.new_context(color_scheme='dark', accept_downloads=True)
        context.add_init_script("""
          class TestSpeechRecognition {
            start() {
              setTimeout(() => {
                if (!window.testRecognitionAllowed) this.onerror?.({error:'not-allowed'});
                else this.onresult?.({results:[[{transcript:'Explain the risk formula'}]]});
                this.onend?.();
              }, 10);
            }
            stop() { this.onend?.(); }
            abort() { this.onend?.(); }
          }
          Object.defineProperty(window, 'SpeechRecognition', {value:TestSpeechRecognition});
          Object.defineProperty(window, 'speechSynthesis', {value:{speak(){ window.testSpoken = true }, cancel(){ window.testStopped = true }}});
        """)
        page = context.new_page()
        exceptions = []
        page.on('pageerror', lambda exc: exceptions.append(str(exc)))
        page.goto(UI)
        expect(page.get_by_role('heading', name='Centro de control de ciberseguridad')).to_be_visible()
        expect(page.locator('html')).to_have_attribute('data-theme','dark')
        page.get_by_role('button', name='Tema · Claro').click()
        expect(page.locator('html')).to_have_attribute('data-theme','light')
        page.get_by_role('combobox', name='Idioma').select_option('en')
        page.get_by_label('Email').fill(profile['email'])
        page.get_by_label('Password').fill(profile['password'])
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.get_by_role('heading', name='Risk intelligence center')).to_be_visible()
        evidence = ROOT / '.runtime/browser-evidence'
        evidence.mkdir(exist_ok=True)
        page.screenshot(path=evidence / 'dashboard-light.png', full_page=True, animations='disabled')
        page.get_by_role('button', name='Theme · Dark').click()
        expect(page.locator('html')).to_have_attribute('data-theme','dark')
        page.screenshot(path=evidence / 'dashboard-dark.png', full_page=True, animations='disabled')
        page.get_by_role('button', name='Theme · Light').click()
        page.reload()
        expect(page.get_by_role('heading', name='Risk intelligence center')).to_be_visible()
        expect(page.locator('html')).to_have_attribute('lang','en')
        expect(page.locator('html')).to_have_attribute('data-theme','light')

        page.get_by_role('button', name='Technology assets', exact=True).click()
        page.get_by_role('button', name='New record').click()
        dialog = page.get_by_role('dialog')
        suffix = context.request.get(UI + '/health').headers.get('x-request-id','')[:8]
        asset_name = f'QA browser asset {suffix}'
        dialog.get_by_label('Name', exact=True).fill(asset_name)
        dialog.get_by_label('Criticality').fill('4')
        dialog.get_by_role('button', name='Save changes').click()
        asset_row = page.get_by_role('row').filter(has_text=asset_name)
        expect(asset_row).to_be_visible()
        asset_id = asset_row.get_by_role('cell').first.inner_text()

        page.get_by_role('button', name='CVE vulnerabilities', exact=True).click()
        cve_row = page.get_by_role('row').filter(has_text=cve)
        expect(page.get_by_role('columnheader', name='CVE', exact=True)).to_be_visible()
        if not cve_row.count():
            page.get_by_role('button', name='New record').click()
            dialog.get_by_label('CVE', exact=True).fill(cve)
            dialog.get_by_label('CVSS', exact=True).fill('0')
            dialog.get_by_role('button', name='Save changes').click()
        expect(cve_row).to_be_visible()
        vuln_id = cve_row.get_by_role('cell').first.inner_text()

        page.get_by_role('button', name='CVE associations').click()
        page.get_by_role('button', name='New record').click()
        dialog.get_by_label('Asset ID').fill(asset_id)
        dialog.get_by_label('Vulnerability ID').fill(vuln_id)
        dialog.get_by_role('button', name='Save changes').click()
        expect(page.get_by_text('Record saved')).to_be_visible()
        page.get_by_role('button', name='Radar KEV / EPSS', exact=True).click()
        expect(page.get_by_role('row').filter(has_text=asset_name)).to_be_visible()
        page.once('dialog', lambda prompt: prompt.accept())
        with page.expect_response(lambda response: response.url.endswith('/radar/sync'), timeout=45_000) as sync:
            page.get_by_role('button', name='Sync CISA + FIRST').click()
        assert sync.value.ok and sync.value.json()['alerts_created'] >= 1
        page.get_by_role('button', name='Alerts', exact=True).click()
        expect(page.get_by_role('row').filter(has_text=asset_name)).to_be_visible()

        page.get_by_role('button', name='CyberRisk Assistant').click()
        page.get_by_role('textbox', name='Message').fill('Show the risk distribution')
        page.get_by_role('textbox', name='Message').press('Enter')
        expect(page.get_by_text('Rule-based engine')).to_be_visible()
        expect(page.get_by_text('evaluated associations', exact=False)).to_be_visible()
        final_evidence = ROOT / '.runtime/final-evidence'
        final_evidence.mkdir(exist_ok=True)
        page.screenshot(path=final_evidence / 'en-light-chat-text.png', animations='disabled', caret='hide')
        page.get_by_role('button', name='Microphone').click()
        expect(page.get_by_role('alert')).to_contain_text('Microphone permission denied')
        page.evaluate('window.testRecognitionAllowed = true')
        page.get_by_role('button', name='Microphone').click()
        expect(page.get_by_role('textbox', name='Message')).to_have_value('Explain the risk formula')
        with page.expect_request(lambda request: request.url.endswith('/ai/chat')) as voice:
            page.get_by_role('button', name='Send').click()
        assert voice.value.post_data_json['channel'] == 'voice'
        expect(page.get_by_text('Rule-based engine')).to_have_count(2)
        page.get_by_role('button', name='Listen to answer').last.click()
        page.get_by_role('button', name='Stop audio').click()
        assert page.evaluate('window.testSpoken && window.testStopped')
        page.get_by_role('button', name='Close', exact=True).click()

        page.get_by_role('button', name='Audit log', exact=True).click()
        page.get_by_label('Module', exact=True).fill('ai')
        page.get_by_role('button', name='Filter', exact=True).click()
        expect(page.get_by_role('row').filter(has_text='deterministic').first).to_be_visible()

        page.get_by_role('button', name='Reports and downloads').click()
        with page.expect_download(timeout=30_000) as report:
            page.get_by_role('button', name='Generate and download report').click()
        assert report.value.suggested_filename.endswith('.pdf')
        assert Path(report.value.path()).read_bytes().startswith(b'%PDF')

        with context.expect_page() as engine:
            page.get_by_role('link', name='Scientific Engine').click()
        science = engine.value
        expect(science.get_by_role('heading', name='Motor Científico')).to_be_visible(timeout=30_000)
        science.get_by_role('tab', name='Inventario autorizado').click()
        science.get_by_text('Abrir consulta de inventario', exact=True).click()
        science.get_by_label('Correo electrónico').fill(profile['email'])
        science.get_by_label('Contraseña').fill(profile['password'])
        science.get_by_role('button', name='Iniciar sesión en CyberRisk').click()
        expect(science.get_by_role('heading', name='Ranking de riesgos')).to_be_visible(timeout=30_000)
        science.get_by_role('button', name='Preparar CSV autorizado').click()
        with science.expect_download(timeout=30_000) as findings:
            science.get_by_role('button', name='Descargar CSV').click()
        with Path(findings.value.path()).open(encoding='utf-8', newline='') as handle:
            observed = next(row for row in csv.DictReader(handle) if row['asset'] == asset_name)
        science.screenshot(path=final_evidence / 'es-scientific-engine.png', full_page=True, animations='disabled')
        from streamlit.testing.v1 import AppTest
        simulator = AppTest.from_file(str(ROOT / 'streamlit_app/app.py'), default_timeout=20).run()
        simulator.checkbox(key='simulation_kev').set_value(observed['kev'].lower() in {'true', '1'})
        simulator.slider(key='simulation_criticality').set_value(int(observed['criticality']))
        for name in ('epss', 'cvss'):
            if observed[name]:
                simulator.number_input(key='simulation_' + name).set_value(float(observed[name]))
        simulator.run()
        assert not simulator.exception
        assert float(simulator.metric[0].value.split('/100')[0]) == float(observed['risk_score'])
        page.get_by_role('button', name='Sign out').click()
        expect(page.get_by_role('heading', name='Cybersecurity control center')).to_be_visible()
        assert not exceptions, exceptions
        swagger = context.new_page()
        swagger.goto('http://127.0.0.1:8000/docs')
        expect(swagger.locator('.swagger-ui')).to_be_visible(timeout=20_000)
        swagger.screenshot(path=final_evidence / 'fastapi-swagger.png', animations='disabled')
        reports = sorted(ROOT.glob('jmeter/evidencias/radar_*/informe_blanco.html'))
        if reports:
            report_page = context.new_page()
            report_page.goto(reports[-1].as_uri())
            expect(report_page.get_by_role('heading', name='Evidencia de escalones (incluidos intermedios)')).to_be_visible()
            report_page.screenshot(path=evidence / 'jmeter-radar-html.png', full_page=True)
        print('PASS: PostgreSQL browser workflow, localized preferences, voice wiring, audit, PDF, CSV and FastAPI/Streamlit scoring parity')


if __name__ == '__main__':
    main()
