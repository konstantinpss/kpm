"""Optional lighting. No heater, fan, motion or shutdown commands."""
import json
import logging
import math
import os
import re
import tempfile

ROLES = ('screen', 'left', 'right', 'nozzle', 'camera')
STATES = ('idle', 'heat', 'prep', 'print', 'pause', 'cool', 'done', 'cancel', 'error')
DETAIL = {'bed':'heat', 'hot':'heat', 'soak':'prep', 'level':'prep',
          'wipe':'prep', 'tap':'prep', 'mesh':'prep'}
STAGES = {'Температура Eddy Tap':'hot','Охлаждение перед измерением Z':'cool','Cartographer Touch':'tap', 'Beacon Contact':'tap','Прогрев стола':'bed', 'Рабочая температура':'hot',
          'Стабилизация температур':'soak', 'Хоуминг и выравнивание':'level',
          'Очистка':'wipe', 'Eddy Tap':'tap', 'Карта стола':'mesh',
          'Проверка карты':'mesh'}


def check(condition):
    if not condition:
        raise ValueError('KPM lighting: check devices, indices and settings')


def number(v, lo, hi):
    check(type(v) is int and lo <= v <= hi)


def validate(cfg, devices=None):
    check(isinstance(cfg, dict) and set(cfg)=={'enabled','zones','scenes','cool'})
    check(type(cfg['enabled']) is bool)
    number(cfg['cool'], 30, 90)
    zones, scenes = cfg['zones'], cfg['scenes']
    check(isinstance(zones, dict) and set(zones)==set(ROLES))
    seen = set()
    for role, binding in zones.items():
        check(isinstance(binding,list) and len(binding)==3)
        name, index, cap = binding
        check(isinstance(name,str) and (not name or re.fullmatch('[a-zA-Z0-9_]{1,64}',name)))
        number(index,1,1024)
        number(cap,0,100)
        if not name:
            continue
        if role=='camera':
            check(name=='lights' and index==1)
            key = 'output_pin lights'
        else:
            key = 'neopixel '+name
        if devices is not None:
            check(index <= devices.get(key,0))
        check((key,index) not in seen)
        seen.add((key,index))
    check(not cfg['enabled'] or seen)
    check(isinstance(scenes,dict) and set(STATES)<=set(scenes)<=set(STATES)|set(DETAIL))
    for row in scenes.values():
        check(isinstance(row,dict) and set(row)==set(ROLES))
        for role, entry in row.items():
            check(isinstance(entry,list) and len(entry)==4)
            mode, rgb, brightness, period = entry
            check(mode in ('keep','off','solid') or
                  role!='camera' and mode in ('blink','breath','bed','hot'))
            check(isinstance(rgb,str) and re.fullmatch('#[0-9a-fA-F]{6}',rgb))
            number(brightness,0,100)
            number(period,1,15)


def output(entry, cap, now, temperatures):
    mode, rgb, brightness, period = entry
    if mode=='keep':
        return None
    scale = min(brightness,cap)/100.
    color = bytes.fromhex(rgb[1:])
    if mode=='off':
        scale=0.
    elif mode=='blink':
        scale *= float(now%period < period*.5)
    elif mode=='breath':
        scale *= .55-.45*math.cos(2*math.pi*now/period)
    elif mode in ('bed','hot'):
        temp,target = temperatures[mode]
        t = min(1., max(0.,temp/target)) if target>0 else 0.
        color = [a+(b-a)*t for a,b in zip((34,114,255),color)]
    return tuple(round(c*scale/255.,4) for c in color)+(0.,)


class Lighting:
    def __init__(self, owner):
        self.m = owner
        self.path = owner.path+'.lighting'
        self.cfg = None
        self.rev = 0
        self.devices = {}
        self.state = self.main = None
        self.fault = ''
        self.suspended = self.quiet = self.off = False
        self.manual = set()
        self.before, self.last, self.current = {}, {}, {}
        self.test = None
        self.temps = {}
        self.cooling = False
        try:
            if os.path.isfile(self.path):
                with open(self.path) as f:
                    data=json.load(f)
                validate(data['config'])
                self.rev=int(data['revision'])
                self.cfg=data['config']
        except Exception as exc:
            self.fault=str(exc)
            logging.exception('KPM lighting disabled')
        owner.printer.register_event_handler('klippy:ready',self.ready)
        for action in ('SET','TEST','SUSPEND','RESUME','OFF'):
            owner.g.register_command('KPM_LIGHTING_'+action,
                                     lambda cmd,a=action:self.command(a,cmd))

    def ready(self):
        try:
            for key, section in self.m.status('configfile')['settings'].items():
                if key.startswith('neopixel '):
                    count=len(self.m.status(key)['color_data'])
                elif key=='output_pin lights' and section.get('pwm') and float(section.get('scale',1))==1:
                    count=1
                else:
                    continue
                self.devices[key]=count
            self.m.clock.register_timer(self.tick,self.m.clock.monotonic()+1.)
        except Exception as exc:
            self.fault=str(exc)
            logging.exception('KPM lighting unavailable')

    def status(self):
        return dict(config=self.cfg, revision=self.rev, devices=self.devices,
                    state=self.state, manual=sorted(self.manual), error=self.fault,
                    suspended=self.suspended or self.quiet, off=self.off,
                    testing=bool(self.test), colors=self.current.copy(),temps=self.temps)

    def shutdown_mode(self):
        macro=self.m.printer.lookup_object('gcode_macro QUIET_SHUTDOWN',None)
        return bool(macro and int(macro.get_status(self.m.clock.monotonic()).get('mode',0)))

    def detect(self):
        m=self.m
        ps=m.status('print_stats')['state']
        self.temps={k:(s['temperature'],s['target']) for k,s in
                    [('bed',m.status('heater_bed')),('hot',m.status('extruder'))]}
        hot,target=self.temps['hot']
        if hot>self.cfg['cool']:
            self.cooling=True
        elif hot<=self.cfg['cool']-1:
            self.cooling=False
        if ps=='error' or m.stage=='Ошибка' and m.last:
            return 'error'
        if ps=='paused':
            return 'pause'
        if m.busy:
            if getattr(m,'ending',False):
                return 'cool'
            return STAGES.get(m.stage.split(' · ')[0],'prep')
        if ps=='printing':
            return 'print'
        if ps=='cancelled':
            return 'cancel'
        for k in ('bed','hot'):
            t,goal=self.temps[k]
            if goal>0 and t<goal-2:
                return k
        if target>0 or self.temps['bed'][1]>0:
            return 'heat'
        if self.cooling:
            return 'cool'
        return 'done' if ps=='complete' else 'idle'

    def read(self,role):
        name,index,_=self.cfg['zones'][role]
        if role=='camera':
            return (self.m.status('output_pin lights')['value'],)
        return tuple(self.m.status('neopixel '+name)['color_data'][index-1])

    def send(self,role,value,now):
        name,index,_=self.cfg['zones'][role]
        # Use the device's own handler, without re-entering the G-code mutex
        # while Klipper is waiting for heaters or probing.
        if role=='camera':
            pin=self.m.printer.lookup_object('output_pin lights')
            pin.gcrq.send_async_request(value[0])
            self.last[role]=value
            return
        else:
            led=self.m.printer.lookup_object('neopixel '+name)
            code='SET_LED'
            args=dict(LED=name,INDEX=str(index),SYNC='0',
                      **dict(zip(('RED','GREEN','BLUE','WHITE'),map(str,value))))
            handler=led.led_helper.cmd_SET_LED
        handler(self.m.g.create_gcode_command(code,code,args))
        self.last[role]=value

    def clear(self):
        self.before.clear()
        self.manual.clear()
        self.last.clear()
        self.current.clear()

    def restore(self,now):
        for role,val in self.before.items():
            if role in self.last and self.read(role)==self.last[role] and role not in self.manual:
                self.send(role,val,now)
        self.clear()

    def pending_cycle(self):
        # A cancelled job or a file without PRINT_END can leave a paired start.
        # Only relax the lighting lock. Never consume the manager's pairing.
        return self.m.active and self.m.status('print_stats')['state'] not in (
            'complete', 'cancelled', 'error')

    def command(self,action,cmd):
        now=self.m.clock.monotonic()
        if action=='SUSPEND':
            self.suspended=True
            self.clear()
            self.test=None
            return
        if action in ('RESUME','OFF'):
            self.off=action=='OFF'
            self.suspended=False
            self.test=None
            self.manual.clear()
            self.last.clear()
            return
        self.m.idle()
        if self.test or self.suspended or self.shutdown_mode() or self.pending_cycle():
            raise cmd.error('KPM lighting: busy')
        if cmd.get_int('REV')!=self.rev:
            raise cmd.error('KPM lighting: reload page')
        try:
            if action=='TEST':
                check(self.m.status('print_stats')['state']!='error')
                state=cmd.get('STATE').lower()
                check(not self.fault and self.cfg and self.cfg['enabled'] and not self.suspended
                      and not self.off and state in (*STATES,*DETAIL))
                validate(self.cfg,self.devices)
                self.test=(state,now+10,{r:self.read(r) for r,z in self.cfg['zones'].items() if z[0]},
                           self.manual.copy(), self.main)
                for role in self.manual:
                    self.last.pop(role,None)
                self.manual.clear()
                return
            raw=cmd.get('DATA')
            check(len(raw)<=24000)
            cfg=json.loads(bytes.fromhex(raw))
            validate(cfg,self.devices if cfg.get('enabled') else None)
            with tempfile.NamedTemporaryFile('w',dir=os.path.dirname(os.path.abspath(self.path)),
                                             delete=False) as f:
                json.dump(dict(config=cfg,revision=self.rev+1),f)
            try:
                os.replace(f.name,self.path)
                if hasattr(self.m,'studio'):
                    self.m.studio.checkpoint()
            finally:
                if os.path.exists(f.name):
                    os.unlink(f.name)
        except Exception as exc:
            raise cmd.error('KPM lighting: '+str(exc))
        try:
            self.restore(now)
        except Exception:
            logging.exception('KPM lighting restore')
            self.clear()
        self.cfg=cfg
        self.rev+=1
        self.fault=''
        self.off=False
        self.main=self.state=None

    def tick(self,now):
        if self.m.printer.is_shutdown():
            return self.m.clock.NEVER
        if not self.cfg or not self.cfg['enabled'] or self.suspended or self.fault:
            return now+1.
        try:
            self.update(now)
        except Exception as exc:
            self.fault=str(exc) or 'Lighting unavailable'
            self.test=None
            logging.exception('KPM lighting stopped')
        return now+.25

    def update(self,now):
        if self.shutdown_mode():
            self.quiet=True
            self.test=None
            self.clear()
            return
        state=self.detect()
        main=DETAIL.get(state,state)
        if self.quiet:
            self.off=False
            self.quiet=False
            self.manual=set(ROLES)
            self.main=main
        if main!=self.main and not self.test:
            self.manual.clear()
            self.last.clear()
            self.main=main
        self.state=state
        if self.test:
            trial,deadline,snapshot,held,original=self.test
            if now>=deadline or self.m.busy or self.pending_cycle() or self.m.status('print_stats')['state'] in ('printing','paused','error'):
                self.test=None
                for role,old in snapshot.items():
                    if role in self.last and self.read(role)==self.last[role] and role not in self.manual:
                        self.send(role,old,now)
                    elif role not in self.last and role not in self.manual and self.read(role)==self.before.get(role):
                        self.send(role,old,now)
                if main==original and not self.m.busy and not self.pending_cycle():
                    self.manual.update(held)
                elif main!=original:
                    self.manual.clear()
                    self.last.clear()
                    self.main=main
            else:
                state=trial
        row=self.cfg['scenes'].get(state,self.cfg['scenes'][DETAIL.get(state,state)])
        for role,(name,index,cap) in self.cfg['zones'].items():
            if not name:
                continue
            key='output_pin lights' if role=='camera' else 'neopixel '+name
            if self.devices.get(key,0)<index:
                raise ValueError('KPM lighting: missing '+key)
            actual=self.current[role]=self.read(role)
            self.before.setdefault(role,actual)
            if role in self.last and actual!=self.last[role]:
                self.manual.add(role)
            if role in self.manual and not self.off:
                continue
            entry=row[role]
            value=output(entry,cap,now,self.temps)
            if self.off:
                value=(0.,)*4
            if value is None:
                if role in self.last and actual!=self.before[role]:
                    self.send(role,self.before[role],now)
                self.last.pop(role,None)
                continue
            if role=='camera':
                value=(0. if self.off or entry[0]=='off' else min(cap,entry[2])/100.,)
            if actual!=value:
                self.send(role,value,now)
            else:
                self.last[role]=value
