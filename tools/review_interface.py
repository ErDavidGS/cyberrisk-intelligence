"""Check each application module in Edge with the isolated QA account."""
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
QA_ORIGIN = 'http://127.0.0.1:5174'
EVIDENCE = ROOT / '.runtime/final-evidence'


def set_preferences(page, language, theme):
    page.locator('.preferences select').select_option(language)
    expect(page.locator('html')).to_have_attribute('lang', language)
    if page.locator('html').get_attribute('data-theme') != theme:
        page.locator('.theme-switch').click()
    expect(page.locator('html')).to_have_attribute('data-theme', theme)


def no_horizontal_overflow(page, label):
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'), label


def run():
    profile = json.loads((ROOT / '.runtime/qa-8001.json').read_bytes())
    configurations = [('es', 'light'), ('es', 'dark'), ('en', 'light'), ('en', 'dark')]
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    review = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width': 1366, 'height': 768})
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(QA_ORIGIN)
        expect(page.locator('.login-card')).to_be_visible()
        for language, theme in configurations:
            set_preferences(page, language, theme)
            no_horizontal_overflow(page, 'login horizontal overflow')
            assert page.evaluate('document.documentElement.scrollHeight <= window.innerHeight + 1'), (language, theme, 'login vertical overflow')
            page.screenshot(path=EVIDENCE / f'{language}-{theme}-login.png', animations='disabled', caret='hide')

        page.locator('#root input[type=email]').fill(profile['email'])
        page.locator('#root input[type=password]').fill(profile['password'])
        page.locator('form button[type=submit]').click()
        nav = page.locator('#primary-navigation button.nav-link')
        expect(nav.first).to_be_visible()
        count = nav.count()
        for language, theme in configurations:
            set_preferences(page, language, theme)
            modules = []
            for index in range(count):
                nav.nth(index).click()
                expect(nav.nth(index)).to_have_attribute('aria-current', 'page')
                expect(page.locator('.content h2').first).to_be_visible()
                page.wait_for_load_state('networkidle')
                pathname = page.evaluate('window.location.hash.substring(1)')
                expect(page.locator('.content .empty[role=status]')).to_have_count(0)
                if pathname in {'dashboard', 'operations'}:
                    expect(page.locator('.content .kpi').first).to_be_visible()
                if pathname in {'radar', 'assets', 'vulnerabilities', 'asset_vulnerabilities', 'kev_entries',
                                'epss_scores', 'alerts', 'tickets', 'audit', 'users', 'roles', 'sync_runs'}:
                    expect(page.locator('.content tbody tr').first).to_be_visible()
                expect(page.locator('.content [role=alert]')).to_have_count(0)
                no_horizontal_overflow(page, (language, theme, pathname))
                assert page.locator('.content h2').first.inner_text().strip()
                page.screenshot(path=EVIDENCE / f'{language}-{theme}-{pathname}.png', animations='disabled', caret='hide')
                modules.append(pathname)
            review.append({'locale': language, 'theme': theme, 'viewport': '1366x768', 'modules': modules})

        set_preferences(page, 'es', 'light')
        page.set_viewport_size({'width': 390, 'height': 844})
        for name in ('dashboard', 'radar', 'assets', 'audit', 'reports'):
            page.goto(QA_ORIGIN + '/#' + name)
            expect(page.locator('.content h2').first).to_be_visible()
            page.wait_for_load_state('networkidle')
            no_horizontal_overflow(page, ('mobile', name))
        assert not errors, errors
        browser.close()
    (EVIDENCE / 'interface-review.json').write_text(json.dumps(review, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {count} modules × {len(configurations)} configurations, login 1366×768 and 5 mobile pages')


if __name__ == '__main__':
    run()
