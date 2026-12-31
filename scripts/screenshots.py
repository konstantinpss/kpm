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
    # Synthetic local preview only. No printer connection or motion.
    page.click('button[data-tab="home"]')
    page.evaluate("""() => {
        live.machine={region:[50,50,300,300],ref:[175,175],lo:[0,0,-1],hi:[350,357,330],
          eddy_offset:[0,28],local_capable:true,grid:[15,15],speed:200,algorithm:'bicubic'};
        $('line_mode').value=1; $('line_passes').value=3;
        $('tap').checked=$('adaptive').checked=$('local_tap').checked=true;
        result={top:5,snapshot:JSON.stringify(shape()),bounds:[110,110,220,220],first:[110,110],
          name:'Example.gcode',outline:{polygon:true,paths:[[[110,110],[220,110],[220,145],[160,145],[160,220],[110,220],[110,110]]]}};
        preview()
    }""")
    page.click('#bedToggle')
    assert page.locator('#bedLayers button').count()==7
    assert page.locator('#bedView polyline').count()==3
    assert page.locator('#printing #line_prime').count()==1
    assert not page.locator('#home #line_prime').count()
    for lang,width in [('ru',1440),('en',375)]:
        page.select_option('#lang',lang)
        page.set_viewport_size(dict(width=width,height=1000))
        page.locator('.bedCard').screenshot(path=out/f'map-{lang}.png')
    page.click('#bedPlus')
    page.click('#bedLayers button:last-child')
    assert page.get_attribute('#bedView [data-layer=tap]','opacity')=='0'
    page.reload()
    page.locator('#bedPanel').wait_for()
    page.click('#bedToggle')
    page.reload()
    assert page.is_hidden('#bedPanel')
    page.evaluate("""() => {
        localStorage.setItem('kpm.lab',JSON.stringify({plate:'',plates:[
          {id:'P1',name:'PEI',tap:true,trim:.135,temp:150,max:110},
          {id:'P2',name:'Smooth',tap:true,trim:.055,temp:150,max:100}]}))
    }""")
    page.click('button[data-tab="printing"]')
    page.on('dialog',lambda dialog:dialog.accept())
    page.select_option('#platePick','P2')
    page.wait_for_function("localStorage.getItem('kpm.plate')==='P2'")
    page.reload()
    page.click('button[data-tab="printing"]')
    assert page.input_value('#platePick')=='P2'
    browser.close()
    if errors:raise RuntimeError(errors)
