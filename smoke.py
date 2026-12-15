"""Exercise the actual release file with installed browsers, without internet."""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright


def smoke(file, browser, label):
    errors = []
    requests = []
    context = browser.new_context(offline=True, accept_downloads=True)
    page = context.new_page()
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('request',lambda r: requests.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    page.goto(file.resolve().as_uri())
    assert not errors,errors
    for lang in ('en','ru'):
        assert page.locator('html').get_attribute('lang') == lang
        buttons = page.locator('#examples button:enabled')
        for k in range(buttons.count()):
            buttons.nth(k).press('Enter')
            assert page.locator('#choices tr').count()==6
            assert not page.locator('#answer').is_visible()
            page.locator('#reveal').press('Enter')
            assert page.locator('#answer').is_visible()
            page.locator('#sourceTitle').press('Enter')
            expected = json.loads(page.locator('#records').inner_text().split('\n',1)[1])
            assert len(expected['rows'])>=3 and len(expected['future'])==len(expected['rows'])
            with page.expect_download() as downloaded:
                page.locator('#download').press('Enter')
            assert json.loads(downloaded.value.path().read_text(encoding='utf-8')) == expected
            page.locator('#time').press('End')
            page.locator('#time').press('Home')
            assert not page.locator('#answer').is_visible()
        page.locator('#language').press('Enter')
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate("""() => {let i=+el('station').value; get(time(),i)[1][8]='<em>Sample</em>'+'x'.repeat(160);render()}""")
    assert page.locator('#places em').count()==0
    assert page.evaluate('document.documentElement.scrollWidth <= 390')
    assert not errors and not requests,(errors, requests)
    print(label,browser.version,'offline OK',buttons.count(),'examples')
    context.close()


if __name__ == '__main__':
    with sync_playwright() as p:
        for name,path in zip(['Chrome','Edge'],sys.argv[2:],strict=True):
            browser = p.chromium.launch(executable_path=path, headless=True)
            smoke(Path(sys.argv[1]),browser,name)
            browser.close()
