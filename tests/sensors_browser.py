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
