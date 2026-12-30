"""Optional Playwright test. Run python tests/lighting_browser.py."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,os
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('KPM_CHROMIUM'),args=['--disable-gpu','--no-sandbox'])
 p=b.new_page()
 p.set_default_timeout(3000)
 p.on('pageerror',lambda e: print(str(e)[:150]))
 p.goto((root/'kpm.html').resolve().as_uri())
 settings=p.evaluate('defaults')
 lamp=dict(revision=0,devices={'neopixel btt_mini12864':3})
 api=dict(settings=settings,version=(root/'VERSION').read_text().strip(),stage='idle',samples=[],revision=0,lighting=lamp)
 calls=[]
 state='standby'
 def route(r):
  if r.request.url=='http://printer/kpm.html':
   return r.fulfill(path=str(root/'kpm.html'),content_type='text/html')
  if r.request.method=='POST':
   script=r.request.post_data_json['script']
   calls.append(script.split()[0])
   config=json.loads(bytes.fromhex(script.split(' DATA=')[1]))
   lamp.update(config=config,revision=1)
   return r.fulfill(json={'result':'ok'})
  return r.fulfill(json={'result':{'status':{'print_manager':api,'print_stats':{'state':state}}}})
 p.route('http://printer/**',route)
 p.goto('http://printer/kpm.html')
 p.click('[data-tab=lighting]')
 p.fill('#lampB0','43')
 for state,active in [('printing',True),('paused',True),('complete',False),('complete',True),('error',True),('cancelled',True)]:
  api.update(active=active)
  p.evaluate('sync()')
  assert p.is_enabled('#lampSave')==(state not in ('printing','paused')), state
 if calls: raise AssertionError('unexpected command before save')
 if p.is_enabled('#lampSave'):
  p.click('#lampSave')
  p.wait_for_timeout(300)
  assert calls==['KPM_LIGHTING_SET'] and lamp['config']['scenes']['heat']['screen'][2]==43
  print('PASS lighting save after print')
 else: raise AssertionError('save still disabled')
