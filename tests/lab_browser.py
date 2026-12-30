"""Simulated Moonraker only."""
from pathlib import Path
import os,json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('KPM_CHROMIUM'),args=['--disable-gpu','--no-sandbox'])
 p=b.new_page(viewport=dict(width=1360,height=960))
 p.set_default_timeout(3000)
 errors=[];calls=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.goto((root/'kpm.html').as_uri())
 settings=p.evaluate('defaults');settings.update(head_l=30,head_r=30,head_f=30,finish=True)
 p.click('[data-tab=health]')
 def tab(i):p.locator('#labNav button').nth(i).click()
 tab(2)
 p.locator('#labBody button').last.click()
 p.locator('#labSave').click()
 lab=dict(settings=p.evaluate("JSON.parse(localStorage['kpm.lab'])"),rev=1,seq=1,caps={'qgl':[[50,50]]},trace=[])
 assert lab['settings']['plates'][0]['name']=='PEI'
 api=dict(settings=settings,version=(root/'VERSION').read_text().strip(),stage='idle',samples=[],revision=0,lab=lab,machine=dict(region=[50,50,300,300],grid=[15,15],eddy_offset=[0,28.06],lo=[0,0,-1],hi=[350,357,330],ref=[175,175]))
 mesh=dict(id='123',time=1,bounds=[50,50,300,300],grid=[[0,.1],[.2,.3]],tilt=[0,0],plate='',bed=90,eddy=46)
 state=dict(print_manager=api,print_stats={'state':'standby'},kpm_health=dict(seq=1,maps=[mesh],refs={'':mesh},tests=[],trace=[[1,1,['G28','SECRET']]]))
 def route(r):
  if r.request.url=='http://printer/kpm.html':return r.fulfill(path=str(root/'kpm.html'),content_type='text/html')
  if r.request.method=='POST':
   s=r.request.post_data_json['script'];calls.append(s)
   assert s.startswith('KPM_LAB ACTION=SAVE REV=1 DATA=')
   lab.update(rev=2,settings=json.loads(bytes.fromhex(s.split('DATA=')[1])))
   return r.fulfill(json={'result':'ok'})
  return r.fulfill(json={'result':{'status':state}})
 p.route('http://printer/**',route)
 p.goto('http://printer/kpm.html')
 p.click('[data-tab=health]')
 p.evaluate('Object.assign(live.settings,{head_l:30,head_r:30,head_f:30,finish:true});fill(live)')
 p.click('[data-tab=analysis]')
 p.set_input_files('#localFile',root/'tests/ANALYSIS_ONLY_center.gcode')
 p.click('#analyze')
 p.wait_for_function('!!result')
 p.click('[data-tab=health]')
 for lang in ['ru','en']:
  p.select_option('#lang',lang)
  for i in range(8):
   tab(i)
   if i==1:
    p.locator('#labBody select').last.select_option('ref')
    assert 'ΔZ' in p.inner_text('#labBody')
   if i==6:
    p.locator('#labBody input[type=range]').wait_for()
    p.locator('#labBody button').last.click()
    p.wait_for_timeout(150)
    assert p.locator('#labBody svg circle').count()==1
   assert not errors,errors
 assert calls==[]
 with p.expect_download() as download:p.locator('#labBody button').last.click()
 assert 'SECRET' not in download.value.path().read_text()
 tab(5)
 p.locator('#labBody button').first.click()
 p.click('#labSave')
 p.wait_for_function('live.lab.rev===2')
 assert lab['settings']['retracts']==[[1,25,0]]
 assert not errors and len(calls)==1,(errors,calls)
 b.close()
 print('PASS Lab browser, RU/EN, mesh reference, simulation, redaction and save')
