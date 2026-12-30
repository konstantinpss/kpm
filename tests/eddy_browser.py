"""Eddy UI with simulated Moonraker, no real printer connection."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('KPM_CHROMIUM'),args=['--disable-gpu','--no-sandbox'])
 p=b.new_page(viewport=dict(width=1360,height=960))
 p.set_default_timeout(3000)
 errors=[];calls=[];dialogs=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.goto((root/'kpm.html').as_uri())
 settings=p.evaluate('defaults')
 p.click('[data-tab=eddy]')
 assert p.is_disabled('#ecStop') and p.is_disabled('[data-ec=HOME]')
 p.click('[data-tab=machine]')
 p.select_option('#sensor','1')
 assert p.is_hidden('[data-tab=eddy]')
 p.select_option('#sensor','0')
 assert p.is_visible('[data-tab=eddy]')
 e=dict(chip='btt_eddy',temp=42.3,axes='xyz',pos=[175,175,5],current=15,threshold=3419.788,offsets=[0,28.06],height=True,
        session='876',seq=0,rows=[],drift_info={},cfg=dict(max_validation_temp=110,calibration_position=[175,175,1],calibration_bed_temp=107,calibration_extruder_temp=180),
        allowed='HOME LEVEL WIPE TEST GUESS REFINE VERIFY SAVE STEP ACCEPT ABORT DRIFT CONTACT HEAT OFF PAPER'.split())
 api=dict(settings=settings,version=(root/'VERSION').read_text().strip(),stage='idle',samples=[],revision=0,eddy=e)
 state=dict(print_manager=api,print_stats={'state':'printing'},extruder=dict(target=150,temperature=150),heater_bed=dict(target=90,temperature=90))
 def route(r):
  if r.request.url=='http://printer/kpm.html':return r.fulfill(path=str(root/'kpm.html'),content_type='text/html')
  if r.request.method=='POST':
   if r.request.url.endswith('emergency_stop'):
    calls.append('STOP');return r.fulfill(json={'result':'ok'})
   script=r.request.post_data_json['script'];calls.append(script)
   v=dict(k.split('=') for k in script.split()[1:])
   assert int(v['SEQ'])==e['seq']
   e['seq']+=1
   if v['ACTION']=='TEST':
    e['rows'].append(dict(id=e['seq'],tap=True,dist=int(v['DIST']),bed=90,hot=150,temp=42.3,
                         values=[.02,.04,.03],mean=.03,spread=.02,sigma=.008,xy=[175,175]))
   if v['ACTION']=='SAVE':e.update(session='877',save=False,seq=0,rows=[],pending={})
   return r.fulfill(json={'result':'ok'})
  return r.fulfill(json={'result':{'status':state}})
 p.route('http://printer/**',route)
 p.goto('http://printer/kpm.html')
 p.click('[data-tab=eddy]')
 assert p.is_disabled('[data-ec=HOME]') and not p.is_disabled('#ecStop')
 state['print_stats']['state']='standby'
 p.evaluate('sync()')
 p.click('#ecSteps button:nth-child(4)')
 assert p.is_disabled('[data-ec=VERIFY]') and p.is_enabled('[data-ec=GUESS]')
 def dialog(d):
  dialogs.append(d.message)
  if len(dialogs)==1:d.dismiss()
  else:d.accept()
 p.on('dialog',dialog)
 p.click('[data-ec=GUESS]')
 assert not calls
 p.click('#ecSteps button:nth-child(5)')
 p.select_option('#ecMode','1')
 p.click('#ecCompare')
 p.wait_for_function("document.querySelectorAll('#ecRows tr').length===3")
 assert len(calls)==3 and all('DIST='+str(i+3) in c for i,c in enumerate(calls))
 with p.expect_download() as download:p.click('#ecCsv')
 assert len(Path(download.value.path()).read_text().splitlines())==10
 p.select_option('#lang','en')
 p.wait_for_function("document.querySelector('#eddy h1').innerText.includes('Eddy calibration')")
 p.click('#ecSteps button:nth-child(3)')
 p.click('#eddy summary')
 assert 'calibration_position: 175, 175, 1' in p.inner_text('#ecSnippet')
 assert p.input_value('#ecDriftMode')=='1'
 assert p.input_value('#ecTarget')=='70'
 state['extruder']['target']=state['heater_bed']['target']=0
 p.evaluate('sync()')
 p.check('#ecDriftWipe')
 p.click('[data-ec=DRIFT]')
 p.wait_for_function('live.eddy.seq===4')
 assert 'TARGET=70 STEP=2 TAP=1 WIPE=1' in calls[-1]
 e.update(owner='DRIFT',drift=True,drift_info=dict(tap=True,wipe=True,sensor='temperature_probe btt_eddy',points=[[42,0],[44,.02]],count=2,target=70,step=2))
 e['allowed'].append('COMPLETE')
 p.evaluate('sync()')
 assert p.is_visible('#ecDriftPlot') and p.is_disabled('[data-ec=COMPLETE]')
 e['drift_info']['count']=3
 p.evaluate('sync()')
 assert p.is_enabled('[data-ec=COMPLETE]')
 e.update(threshold=0,drift=False,owner='',drift_info={})
 p.evaluate('sync()')
 assert p.input_value('#ecDriftMode')=='0'
 p.uncheck('#ecDriftWipe')
 p.click('[data-ec=DRIFT]')
 p.wait_for_function('live.eddy.seq===5')
 assert 'TAP=0 WIPE=0' in calls[-1]
 e.update(manual=True,owner='DRIFT',drift=True,z=.1)
 p.evaluate('sync()')
 assert p.is_visible('#ecManual') and p.is_disabled('[data-ec=HOME]')
 p.click('[data-dz="-0.005"]')
 p.wait_for_function("!document.querySelector('[data-ec=STEP]').disabled")
 assert 'DZ=-0.005' in calls[-1]
 e.update(manual=False,drift=False,owner='',save=True,pending={'temperature_probe btt_eddy':['drift_calibration']})
 p.evaluate('sync()')
 p.click('[data-ec=SAVE]')
 p.wait_for_function("live.eddy.session==='877'")
 assert p.get_attribute('#ecSteps button:nth-child(3)','aria-pressed')=='true'
 p.click('#ecStop');p.wait_for_timeout(150)
 assert calls[-1]=='STOP'
 p.set_viewport_size(dict(width=390,height=844))
 p.wait_for_timeout(200)
 assert p.evaluate('document.documentElement.scrollWidth <= 391')
 assert not errors,errors
 print('PASS Eddy tab, printing guard, cancellation, comparisons, CSV, manual steps, restart, emergency endpoint and mobile layout')
