"""Opt-in acoustic notifications. One reactor timer, no motion queue or G4."""
import json
import logging
import os
import re
import time
from .lab import save

# Frequency Hz, duration ms, gap ms. Short original calls.
TONES = {
    'BEEP': [[1200,180,0]],
    'DOUBLE': [[1350,140,130],[1350,140,0]],
    'TRIPLE': [[1150,140,130],[1150,140,130],[1150,140,0]],
    'UP': [[800,180,0],[1200,220,0]],
    'DOWN': [[1200,180,0],[800,220,0]],
    'SUCCESS': [[900,140,0],[1350,140,0],[1800,300,0]],
    'WARN': [[1550,180,150],[850,320,0]],
    'ERROR': [[920,380,180],[920,380,180],[920,380,0]],
    'COUNT': [[1500,200,600],[1200,200,600],[900,340,0]],
    'HELLO': [[740,155,0],[1110,220,130],[1480,180,0]],
    'START': [[780,180,0],[1040,150,0],[980,140,0],[1560,230,0]],
    'FINISH': [[1560,160,0],[1170,180,120],[1300,150,0],[1950,310,0]],
    'TRILL': [[1050,130,0],[1470,130,0],[1050,130,0],[1470,180,0]]
}
EVENTS = dict(ready='HELLO',prep='DOUBLE',heat='BEEP',warm='UP',level='BEEP',
              wipe='BEEP',tap='UP',retry='WARN',mesh='TRILL',start='START',
              layer='SUCCESS',q25='BEEP',q50='DOUBLE',q75='TRIPLE',pause='DOUBLE',
              resume='UP',cancel='DOWN',done='FINISH',cool='UP',error='ERROR',shutdown='COUNT')
METRICS=('percent','layer','height','chamber','bed','remaining')
DEFAULT=dict(enabled=False,device='',volume=50,speed=100,quiet=False,night=False,
             start=1320,end=480,exceptions=[],muted=[],custom={},rules=[],
             events={k:v if k in ('start','pause','done','error') else '' for k,v in EVENTS.items()})


def require(ok,reason='Sound settings'):
    if not ok:
        raise ValueError(reason)


def validate(c):
    require(type(c) is dict and c.keys()==DEFAULT.keys())
    for k in ('enabled','night','quiet'):
        require(type(c[k]) is bool)
    for k,lo,hi in [('start',0,1439),('end',0,1439),('volume',0,100),('speed',50,200)]:
        require(type(c[k]) is int and lo<=c[k]<=hi,k)
    require(not c['night'] or c['start']!=c['end'],'Night range')
    require(type(c['device']) is str and (not c['device'] or device_name(c['device'])), 'Beeper')
    require(type(c['custom']) is dict and len(c['custom'])<=16)
    for key,notes in c['custom'].items():
        require(re.fullmatch('[A-Z][A-Z0-9_]{0,23}',key) and key not in TONES,'Name A-Z, 0-9, _')
        require(type(notes) is list and 1<=len(notes)<=32,'1–32 notes')
        for note in notes:
            require(type(note) is list and len(note)==3 and all(type(n) is int for n in note))
            hz,ms,gap=note
            require(150<=hz<=4000 and 100<=ms<=1500 and 0<=gap<=2000,'Hz 150–4000, ms 100–1500, gap 0–2000')
        require(sum(ms+gap for _,ms,gap in notes)<=15000,'15 s')
    ids=set(TONES)|set(c['custom'])
    require(type(c['exceptions']) is list and set(c['exceptions'])<=set(EVENTS))
    require(type(c['muted']) is list and set(c['muted'])<=ids)
    require(type(c['events']) is dict and c['events'].keys()==EVENTS.keys())
    require(all(v in ids or v=='' for v in c['events'].values()))
    require(type(c['rules']) is list and len(c['rules'])<=24)
    for rule in c['rules']:
        require(type(rule) is list and len(rule)==3)
        k,x,s=rule
        require(k in METRICS and type(x) in (float,int) and 0<x<=dict(
            percent=100,layer=100000,height=5000,chamber=150,bed=200,remaining=10080)[k], 'Threshold')
        require(k!='layer' or int(x)==x,'Layer')
        require(s in ids or s=='')
    require(len(json.dumps(c,separators=(',',':')))<10500,'Sound data limit')
    return c


def device_name(key):
    return re.fullmatch(r'(pwm_cycle_time|output_pin) (beeper|buzzer|piezo)(_[a-z0-9_]{1,40})?',key,re.I)


def allows(c,key,event,minute):
    if not c['enabled'] or not c['volume'] or not key or key in c['muted'] or c['quiet']:
        return False
    a,b=c['start'],c['end']
    night=a<=minute<b if a<b else minute>=a or minute<b
    return not c['night'] or not night or event in c['exceptions']


class Sound:
    def __init__(self,m):
        self.m=m
        self.path=m.path+'.sound'
        self.cfg=DEFAULT
        self.rev=0
        self.devices={}
        self.fault=''
        self.queue=[]
        self.steps=[]
        self.live=None
        self.pin_on=False
        self.due=self.poll=0.
        self.state=None
        self.job=False
        self.cool=False
        self.fired=set()
        self.off_mode=False
        self.last_e=None
        self.failed=False
        try:
            if os.path.isfile(self.path):
                with open(self.path) as f:
                    data=json.load(f)
                self.cfg=validate(data['config'])
                self.rev=int(data['revision'])
        except Exception:
            self.cfg=DEFAULT
            self.fault='Invalid kpm.json.sound'
        m.g.register_command('KPM_SOUND',self.command,desc='KPM sound controls')
        m.printer.register_event_handler('klippy:ready',self.ready)

    def ready(self):
        try:
            self.discover()
        except Exception:
            self.fault='Sound driver unavailable'
            logging.exception('KPM sound unavailable')

    def discover(self):
        for key,params in self.m.status('configfile')['settings'].items():
            if not device_name(key) or params.get('value',0) or params.get('shutdown_value',0) or params.get('scale',1)!=1:
                continue
            obj=self.m.printer.lookup_object(key,None)
            if key.startswith('pwm_cycle_time ') and hasattr(obj,'_set_pin') and hasattr(obj,'mcu_pin'):
                self.devices[key]='tone'
            elif key.startswith('output_pin ') and params.get('pwm') and hasattr(getattr(obj,'gcrq',None),'send_async_request'):
                self.devices[key]='pulse'
        if self.cfg['enabled'] and self.cfg['device'] not in self.devices:
            self.fault='Beeper unavailable'
        self.event('ready')
        self.m.clock.register_timer(self.tick,self.m.clock.monotonic()+.2)

    def status(self):
        return dict(config=self.cfg,revision=self.rev,devices=self.devices,error=self.fault,
                    playing=self.live[0] if self.live else '',minute=self.minute())

    def minute(self):
        t=time.localtime()
        return t.tm_hour*60+t.tm_min

    def send(self,hz):
        name=self.cfg['device']
        obj=self.m.printer.lookup_object(name)
        power=self.cfg['volume']/200. if hz else 0.
        if self.devices[name]=='tone':
            # Klipper PWM-cycle output, independent of buffered toolhead motion.
            mcu=obj.mcu_pin.get_mcu()
            when=mcu.estimated_print_time(self.m.clock.monotonic())+.18
            obj._set_pin(when,power,1./hz if hz else getattr(obj,'default_cycle_time',.0005))
        else:
            obj.gcrq.send_async_request(power)
        self.pin_on=bool(hz)

    def stop(self):
        self.live=None
        self.queue.clear()
        self.steps=[]
        self.due=0.
        if self.pin_on:
            self.send(0)

    def play(self,key,event='manual'):
        c=self.cfg
        if self.fault or c['device'] not in self.devices or not allows(c,key,event,self.minute()):
            return False
        if event in ('error','cancel','pause','shutdown'):
            if self.live and self.live[1]=='error' and event!='error':
                return False
            self.stop()
        if len(self.queue)<4:
            self.queue.append((key,event))
            return True
        return False

    def event(self,event):
        try:
            if event=='prep':
                self.last_e=None
                self.job=True
                self.cool=self.failed=False
                self.fired.clear()
            if event in ('done','cancel','error'):
                if event=='error' and self.failed:
                    return
                self.failed=event=='error'
                self.job=False
                self.cool=event=='done'
                if event in ('error','cancel'):
                    self.stop()
            if event=='start':
                self.last_e=None
            self.play(self.cfg['events'][event],event)
        except Exception:
            logging.exception('KPM sound event skipped')

    def advance(self,now):
        if self.live and not allows(self.cfg,*self.live,self.minute()):
            if self.pin_on:
                self.send(0)
            self.live=None
            self.steps=[]
            self.due=now+.12
        if now<self.due:
            return
        if not self.steps and self.live:
            if self.pin_on:
                self.send(0)
            self.live=None
            self.due=now+.12
            return
        while not self.steps and self.queue:
            item=self.queue.pop(0)
            if not allows(self.cfg,*item,self.minute()):
                continue
            self.live=item
            for hz,ms,gap in TONES.get(item[0]) or self.cfg['custom'][item[0]]:
                self.steps.append((hz,ms))
                if gap or self.devices[self.cfg['device']]=='pulse':
                    self.steps.append((0,gap or 120))
        if self.steps:
            hz,ms=self.steps.pop(0)
            self.send(hz)
            self.due=now+max(.12,ms/(self.cfg['speed']*10))

    def observe(self):
        m=self.m
        ps=m.status('print_stats')
        state=ps['state']
        old,self.state=self.state,state
        if state!=old:
            if state=='paused':
                self.event('pause')
            elif state=='printing' and old=='paused':
                self.event('resume')
            elif state=='printing' and not self.job:
                self.fired.clear()
                self.job=True
                self.failed=self.cool=False
            elif old is not None and state in ('cancelled','error','complete'):
                if not self.failed:
                    self.event(dict(cancelled='cancel',error='error',complete='done')[state])
        mode=m.eddy.optional('gcode_macro QUIET_SHUTDOWN').get('mode',0)
        if mode and not self.off_mode:
            self.event('shutdown')
        self.off_mode=bool(mode)
        if not self.job and not self.cool:
            return
        bed=m.status('heater_bed')
        if self.cool:
            ext=m.status('extruder')
            if bed['target'] or ext['target']:
                self.cool=False
                return
            # Keep tracking lower custom bed thresholds after the cooling signal.
            if ext['temperature']<=45 and bed['temperature']<=45 and 'cool' not in self.fired:
                self.event('cool')
                self.fired.add('cool')
            values={'bed':bed['temperature']}
        elif state=='printing' and m.active and not m.busy:
            progress=m.eddy.optional('virtual_sdcard').get('progress',0)
            layer=(ps.get('info') or {}).get('current_layer')
            values=dict(percent=progress*100,layer=layer,height=None,
                        chamber=m.eddy.optional('temperature_sensor Chamber').get('temperature'))
            # Avoid reporting the parking lift as a printed layer.
            used=ps.get('filament_used',0)
            if self.last_e is not None and used>self.last_e:
                values['height']=m.status('gcode_move')['gcode_position'][2]
            self.last_e=used
            if .01<progress<1 and ps.get('print_duration',0)>0:
                values['remaining']=ps['print_duration']*(1/progress-1)/60.
            for k,met,v in [('layer','layer',2),('q25','percent',25),('q50','percent',50),('q75','percent',75)]:
                if k not in self.fired and (values[met] or 0)>=v:
                    self.fired.add(k)
                    self.event(k)
        else:
            return
        for i,(k,x,key) in enumerate(self.cfg['rules']):
            v=values.get(k)
            if i not in self.fired and v is not None and (v<=x if k in ('remaining','bed') else v>=x):
                self.fired.add(i)
                self.play(key,'rule')

    def tick(self,now):
        if self.m.printer.is_shutdown():
            return self.m.clock.NEVER
        try:
            if self.fault or not self.cfg['enabled']:
                if self.pin_on:
                    self.stop()
                return now+.5
            if now>=self.poll:
                self.poll=now+.5
                self.observe()
            self.advance(now)
        except Exception:
            logging.exception('KPM sound disabled')
            self.fault='Sound driver or telemetry error'
            try:
                self.stop()
            except Exception:
                logging.exception('KPM beeper off retry pending')
        return now+min(.1,max(.02,self.due-now)) if self.live else now+.1

    def command(self,cmd):
        try:
            if cmd.get_int('STOP',0):
                self.stop()
                return
            if cmd.get_int('MUTE',0):
                cfg=dict(self.cfg,enabled=False)
                self.cfg=cfg
                self.stop()
            elif cmd.get('PLAY',''):
                key=cmd.get('PLAY').upper()
                require(key in TONES or key in self.cfg['custom'],'Unknown sound')
                if not self.play(key):
                    cmd.respond_info('KPM: sound muted or unavailable')
                return
            else:
                require(cmd.get_int('REV')==self.rev,'Reload sound settings')
                raw=cmd.get('DATA')
                require(len(raw)<=24000)
                cfg=validate(json.loads(bytes.fromhex(raw)))
                require(not cfg['enabled'] or cfg['device'] in self.devices,'Beeper unavailable')
                self.stop()
            if not self.cfg['enabled'] and cfg['enabled']:
                self.state=None
                self.failed=False
                self.cool=False
            save(self.path,dict(config=cfg,revision=self.rev+1))
            if hasattr(self.m,'studio'):
                self.m.studio.checkpoint()
            self.cfg=cfg
            self.rev+=1
            self.fault=''
        except (ValueError,TypeError,KeyError,OSError) as exc:
            raise cmd.error('KPM: '+str(exc)[:100])
