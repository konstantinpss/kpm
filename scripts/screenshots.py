"""Render the real standalone UI, no network requests to a printer."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
out=root/'dist'
out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'kpm.html').as_uri())
    page.wait_for_function("document.getElementById('startSetup').disabled === false")
    for lang in ['en','ru']:
        page.select_option('#lang',lang)
        for tab in ['home','geometry','help']:
            page.click(f'button[data-tab="{tab}"]')
            if tab=='help':
                page.click('#startSetup')
                page.locator('#setupDialog').wait_for()
            page.evaluate("document.fonts.ready")
            page.screenshot(path=out/f'{tab}-{lang}.png',animations='disabled')
            if tab=='help':
                page.click('#setupCancel')
    browser.close()
    if errors:raise RuntimeError(errors)
