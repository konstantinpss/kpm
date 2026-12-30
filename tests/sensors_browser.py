"""Optional Chromium panel checks without a printer."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('KPM_CHROMIUM'),args=['--disable-gpu'])
    p=browser.new_page()
    p.set_default_timeout(2500)
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto((Path(__file__).resolve().parents[1]/'kpm.html').as_uri())
    p.click('[data-tab=prep]')
    for k in ('clean_pct','clean2_pct'):
        p.fill('#'+k,'100')
    assert p.evaluate("['cleanView','secondCleanView','tapView'].map(k=>$(k).textContent)")==['260 °C','260 °C','150 °C']
    p.click('[data-tab=geometry]')
    p.fill('#station_z','-1')
    assert p.evaluate('values().station_z')==-1
    assert p.evaluate('values().clearance')==15
    p.evaluate("live.machine={lo:[0,0,-1],hi:[350,357,330]};drawMachine()")
    assert p.get_attribute('#station_z','min')=='-1'
    for sensor in ['1','2','3','0']:
        p.click('[data-tab=machine]')
        p.select_option('#sensor',sensor)
        p.click('[data-tab=prep]')
        assert p.is_visible('#tap')==(sensor!='3')
        assert p.is_visible('#tolerance')==(sensor=='0')
    assert not errors,errors
    print('PASS two hot wipes, Z limits and sensor controls')
    p.fill('#eddy_temp','180')
    assert not p.is_visible('#eddyHeatWarning')
    for t in (181,260):
        p.fill('#eddy_temp',str(t))
        assert p.is_visible('#eddyHeatWarning') and 'PEI' in p.inner_text('#eddyHeatWarning')
    p.fill('#eddy_temp','261')
    assert not p.evaluate("$('eddy_temp').checkValidity()")
    p.fill('#eddy_temp','260')
    dialogs=[]
    def dismiss(d):
        dialogs.append(d.message)
        d.dismiss()
    p.on('dialog',dismiss)
    p.click('#save')
    assert dialogs and '260' in dialogs[-1] and 'PEI' in dialogs[-1],dialogs
    assert p.evaluate('dirty')
    p.select_option('#lang','en')
    assert 'Warning' in p.inner_text('#eddyHeatWarning')
    p.click('[data-tab=materials]')
    p.locator('#catalogRows details summary').first.click()
    field=p.locator('#catalogRows input[max="260"]').first
    field.fill('181')
    assert p.locator('#catalogRows [role=alert]').first.is_visible()
    field.fill('180')
    assert not p.locator('#catalogRows [role=alert]').first.is_visible()
    assert not errors,errors
    p.remove_listener('dialog',dismiss)
    p.on('dialog',lambda d:d.accept())
    p.click('#save')
    p.wait_for_function('!dirty')
    assert p.evaluate('live.settings.eddy_temp')==260
    assert p.evaluate('live.settings.second')==150
    print('PASS 180/181/260/261 °C, cancellation and material warnings')
    p.click('[data-tab=ending]')
    assert p.is_checked('#end_hot') and p.is_disabled('#first')
    p.uncheck('#end_hot')
    p.fill('#first','225')
    p.fill('#end_second','165')
    p.click('#save')
    p.wait_for_function('!dirty')
    p.reload()
    p.click('[data-tab=ending]')
    assert not p.is_checked('#end_hot')
    assert p.input_value('#first')=='225' and p.input_value('#end_second')=='165'
    assert p.evaluate('values().second')==150
    p.check('#end_hot')
    assert p.is_disabled('#first') and p.is_enabled('#end_second')
    assert not errors,errors
    print('PASS automatic and fixed end wipe controls, persistence and independent targets')
