"""Sound controls with local HTML and simulated Moonraker only."""
from pathlib import Path
import os,json,sys
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from kpm.sound import DEFAULT,validate
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('KPM_CHROMIUM'),args=['--disable-gpu','--no-sandbox'])
 p=b.new_page(viewport=dict(width=1360,height=960))
 p.set_default_timeout(4000)
 errors=[];calls=[]
 p.on('pageerror',lambda e: (print(e),errors.append(str(e))))
 p.goto((root/'kpm.html').as_uri())
 settings=p.evaluate('defaults')
 p.click('[data-tab=sound]')
 def tab(i):p.locator('#sndTabs button').nth(i).click()
 tab(4)
 p.click('#sndCreate')
 p.click('#sndNote')
 p.click('#sndSave')
 config=p.evaluate("JSON.parse(localStorage['kpm.sound.demo'])")
 assert len(config['custom']['MY_SOUND'])==2
 assert p.locator('[data-beep]').count()==0
 p.select_option('#lang','en')
 tab(3)
 assert p.locator('[data-beep]').first.is_disabled()
 p.locator('[data-listen]').first.click()
 assert not errors,errors
 dev='pwm_cycle_time beeper'
 sound=dict(config=dict(DEFAULT,exceptions=["error","retry"]),revision=0,devices={dev:'tone'},minute=100)
 api=dict(settings=settings,version=(root/'VERSION').read_text().strip(),stage='idle',samples=[],revision=0,sound=sound)
 state=dict(print_manager=api,print_stats={'state':'printing'})
 def route(r):
  if r.request.url=='http://printer/kpm.html':return r.fulfill(path=str(root/'kpm.html'),content_type='text/html')
  if r.request.method=='POST':
   s=r.request.post_data_json['script'];calls.append(s)
   assert s.startswith('KPM_SOUND ')
   if ' DATA=' in s:
    assert 'REV='+str(sound['revision'])+' ' in s
    sound.update(revision=sound['revision']+1,config=validate(json.loads(bytes.fromhex(s.split('DATA=')[1]))))
   if s.endswith('MUTE=1'):sound.update(revision=sound['revision']+1,config=dict(sound['config'],enabled=False))
   return r.fulfill(json={'result':'ok'})
  return r.fulfill(json={'result':{'status':state}})
 p.route('http://printer/**',route)
 p.goto('http://printer/kpm.html')
 p.click('[data-tab=sound]')
 p.check('#sndEnable')
 tab(1)
 assert p.locator('#sndBody [data-event]').count()==21
 assert p.is_checked('[data-event=retry] input')
 assert p.is_checked('[data-event=error] input')
 assert not p.is_checked('[data-event=done] input')
 p.check('[data-event=done] input')
 p.uncheck('[data-event=retry] input')
 p.select_option('[data-event=error] select','')
 tab(2)
 p.click('#sndAddRule')
 p.locator('#sndBody select').last.select_option('TRILL')
 tab(3)
 p.check('[data-tone=START] input')
 p.click('#sndSave')
 p.wait_for_function('live.sound.revision===1')
 assert sound['config']['events']['error']=='' and sound['config']['muted']==['START']
 assert sound['config']['exceptions']==['error','done']
 assert sound['config']['rules']==[['percent',30,'TRILL']]
 assert p.is_disabled('[data-beep=START]')
 p.click('[data-beep=BEEP]')
 p.click('#sndStop')
 p.click('#sndMute')
 p.wait_for_function('live.sound.revision===2')
 assert calls[-3:]==['KPM_SOUND PLAY=BEEP','KPM_SOUND STOP=1','KPM_SOUND MUTE=1'],calls
 p.reload()
 p.click('[data-tab=sound]')
 assert not p.is_checked('#sndEnable')
 p.select_option('#lang','en')
 tab(1)
 assert p.is_checked('[data-event=done] input')
 for width in (360,390,1360):
  p.set_viewport_size(dict(width=width,height=844))
  for i in (0,1,3):
   tab(i)
   assert p.eval_on_selector_all('#sound input[type=checkbox]', '''boxes => boxes.length>0 && boxes.every(e=>{
     let r=e.getBoundingClientRect(),s=getComputedStyle(e),b=getComputedStyle(e,'::before');
     return r.width===42 && r.height===24 && r.right<=innerWidth && s.paddingLeft==='3px' && b.width==='18px'
   })''')
 p.set_viewport_size(dict(width=390,height=844))
 for i in range(5):
  tab(i)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+2"),i
 assert not errors,errors
 b.close()
 print('PASS sound browser, editor, RU/EN, events, mute during print, restore, mobile')
