"""Supervised Eddy operations. No arbitrary G-code, forced homing or browser motion queues."""
import math
import re
import statistics
import time

TAP = 'PROBE_EDDY_CURRENT_TAP_CALIBRATE'
HEIGHT = 'PROBE_EDDY_CURRENT_CALIBRATE'
DRIVE = 'LDC_CALIBRATE_DRIVE_CURRENT'
THERMAL = 'TEMPERATURE_PROBE_CALIBRATE'
REQUIRED = dict(DRIVE=DRIVE, PAPER=HEIGHT, CONTACT=HEIGHT, DRIFT=THERMAL,
                GUESS=TAP, REFINE=TAP, VERIFY=TAP, TEST='PROBE_ACCURACY',
                STEP='TESTZ', ACCEPT='ACCEPT', ABORT='ABORT', SAVE='SAVE_CONFIG',
                HOME='G28', LEVEL='G28', CENTER='G1', HEAT='M104',
                OFF='TURN_OFF_HEATERS', WIPE='CLEAN_NOZZLE',
                COMPLETE='TEMPERATURE_PROBE_COMPLETE')
CONTROLS = ('STEP','ACCEPT','ABORT','COMPLETE')


class Eddy:
    def __init__(self, m):
        self.m = m
        self.session = str(time.time_ns())
        self.action = self.phase = self.owner = ''
        self.lines = []
        self.drift_run = {}
        self.last_drift = None
        self.measurements = []
        self.rows = []
        self.seq = 0
        m.g.register_output_handler(self.capture)

    def capture(self, msg):
        if (self.action or self.owner) and not msg.startswith('// {'):
            for line in msg.splitlines():
                if self.owner=='DRIFT' and self.drift_run:
                    try:
                        self.drift_message(line)
                    except Exception:
                        # Telemetry must never interrupt a Klipper output handler.
                        self.drift_run['uncertain']=True
                if self.action=='TEST':
                    # Older Klipper reports each bed_z only through gcode output.
                    match=re.fullmatch(r'(?:// )?probe: at [-.0-9]+,[-.0-9]+ bed will contact at z=(-?[0-9]+[.][0-9]+)',line.strip())
                    if match:
                        self.measurements.append(float(match[1]))
                if self.action or re.search(r'probe|calibrat|sample|error|^!!|^// Z ', line, re.I):
                    self.lines.append(line[:240])
            del self.lines[:-36]

    def drift_message(self,line):
        run=self.drift_run
        body=line.removeprefix('// ').strip()
        if not body.startswith(run['sensor']+': '):
            return
        msg=body.split(': ',1)[1]
        match=re.match(r'collected sample (\d+)/(\d+) at temp ([-.\d]+)C, next sample scheduled at temp ([-.\d]+)C',msg)
        if match:
            count=int(match[1])
            if count<=run['count']:
                return
            expansion=self.optional(run['sensor']).get('estimated_expansion')
            run.update(count=count,next=float(match[4]))
            if expansion is not None and math.isfinite(expansion):
                run['points'].append([float(match[3]),expansion])
            self.last_drift=None
        elif msg.startswith('calibration aborted'):
            run.update(aborted=True,next=None)
        elif msg.startswith('generated ') and not run['done']:
            # Klipper omits the "collected" line at target, and clears
            # estimated_expansion before announcing the generated polynomials.
            if self.action!='COMPLETE' and not run.get('early'):
                run['count']+=1
                if self.last_drift is not None:
                    run['points'].append(self.last_drift)
                    run['last_live']=True
            run.update(done=True,next=None)

    def watch_drift(self,run,now):
        # Read only. No polling command or movement is sent to Klipper.
        if run is not self.drift_run or self.owner!='DRIFT' or run['done']:
            return
        try:
            t=self.optional(run['sensor'])
            if not t.get('in_calibration'):
                return
            commands=self.m.status('gcode')['commands']
            if 'ABORT' not in commands and 'ACCEPT' not in commands:
                point=[t.get('temperature'),t.get('estimated_expansion')]
                if all(isinstance(v,(int,float)) and math.isfinite(v) for v in point):
                    self.last_drift=point
        except Exception:
            return
        self.m.clock.register_callback(lambda tick:self.watch_drift(run,tick),now+.25)

    def require(self, ok, reason):
        if not ok:
            raise self.m.g.error('KPM Eddy · '+reason)

    def optional(self, name):
        obj = self.m.printer.lookup_object(name, None)
        return obj.get_status(self.m.clock.monotonic()) if hasattr(obj,'get_status') else {}

    def snapshot(self):
        m = self.m
        conf = m.status('configfile')
        cfg = conf['settings']
        names = [k for k in cfg if k.startswith('probe_eddy_current ')]
        if len(names)!=1:
            return {}
        section = names[0]
        chip = section.split(' ',1)[1]
        if not re.fullmatch('[a-zA-Z0-9_]+',chip):
            return {}
        probe = cfg[section]
        tname = 'temperature_probe '+chip
        tc = cfg.get(tname,{})
        temp = self.optional(tname)
        mcu = self.optional('temperature_sensor '+chip+'_mcu')
        th = m.status('toolhead')
        manual = self.optional('manual_probe')
        cmds = m.status('gcode')['commands']
        pending = conf.get('save_config_pending_items',{})
        # Never pass another section's values (potential credentials) to the page.
        keys = {k:list(v or {}) for k,v in pending.items() if k in (section,tname)}
        expected={section:{'reg_drive_current','tap_threshold','calibrate'},
                  tname:{'calibration_temp','drift_calibration','drift_calibration_min_temp'}}
        safe = bool(keys) and len(keys)==len(pending) and all(
            v and set(v)<=expected[k] for k,v in keys.items())
        raw=conf.get('config',{}).get(section,probe)
        summary=[]
        for k,options in keys.items():
            for opt in options:
                if opt in ('calibration_temp','reg_drive_current','tap_threshold','drift_calibration_min_temp'):
                    summary.append('%s = %s'%(opt,str(pending[k][opt]).strip()[:24]))
                elif opt in expected[k]:
                    summary.append(opt)
        return dict(session=self.session,chip=chip,axes=th['homed_axes'],pos=list(th['position'][:3]),
                    offsets=[probe.get(k+'_offset',0.) for k in 'xy'],
                    current=probe.get('reg_drive_current') if 'reg_drive_current' in raw else None,height=bool(probe.get('calibrate')),
                    threshold=probe.get('tap_threshold'),thermal=bool(tc.get('drift_calibration')),
                    temp=temp.get('temperature'),mcu=mcu.get('temperature'),
                    enabled=temp.get('compensation_enabled'),expansion=temp.get('estimated_expansion'),
                    drift_info=dict(self.drift_run,points=list(self.drift_run.get('points',[]))),
                    drift=temp.get('in_calibration',False),manual=manual.get('is_active',False),
                    auto='ACCEPT' in cmds and 'TESTZ' not in cmds,
                    z=manual.get('z_position'),cfg={k:tc.get(k) for k in (
                        'calibration_position','calibration_bed_temp','calibration_extruder_temp','max_validation_temp')},
                    virtual=cfg.get('stepper_z',{}).get('endstop_pin')=='probe:z_virtual_endstop',
                    allowed=[k for k,c in REQUIRED.items() if c in cmds],
                    pending=keys,summary=summary,save=safe,other=bool(conf.get('save_config_pending') and not safe),
                    action=self.action,phase=self.phase,owner=self.owner,log=list(self.lines),
                    rows=list(self.rows),seq=self.seq)

    def status(self):
        try:
            s=self.snapshot() if self.m.p['sensor']==0 else {}
            if s and not (self.action or s['manual'] or s['auto'] or s['drift']):
                self.owner=s['owner']=''
            return s
        except Exception:
            return {}

    def running(self):
        s=self.status()
        return any(s.get(k) for k in ('manual','drift','auto','action'))

    def check_point(self, xy, s, calibration=False):
        m=self.m
        th=m.status('toolhead')
        p=m.p
        for i,k in enumerate('xy'):
            v=xy[i]
            offset=s['offsets'][i]
            lo,hi=th['axis_minimum'][i],th['axis_maximum'][i]
            bed=p['bed_'+k]
            end=bed+p[('bed_w','bed_d')[i]]
            self.require(lo<=v<=hi and bed<=v<=end and bed<=v+offset<=end and
                         (not calibration or lo<=v-offset<=hi),'XY outside limits')

    def move(self, s, z):
        m=self.m
        xy=(m.p['ref_x'],m.p['ref_y'])
        self.check_point(xy,s,True)
        th=m.status('toolhead')
        high=max(10.,z,m.p['clearance'],th['position'][2])
        self.require(th['axis_minimum'][2]<=z<=high<=th['axis_maximum'][2],'Z outside limits')
        m.run('G90\nG1 Z%.4f F300\nG1 X%.4f Y%.4f F3000\nG1 Z%.4f F300\nM400' %
              (high,xy[0],xy[1],z))

    def guard_position(self):
        m=self.m
        m.homed()
        move=m.status('gcode_move')
        pos=m.status('toolhead')['position']
        self.require(all(abs(v)<.0001 for v in move['homing_origin'][:3]) and
                     all(abs(a-b)<.001 for a,b in zip(pos[:3],move['gcode_position'])),
                     'Clear offsets and coordinate shifts first')

    def run(self, cmd):
        m=self.m
        m.idle(calibration=True)
        self.require(not m.active and not self.optional('virtual_sdcard').get('is_active')
                     and not self.optional('pause_resume').get('is_paused'),'Printer busy')
        a=cmd.get('ACTION').upper()
        if a in ('GUESS','REFINE','VERIFY','CONTACT') or (a in ('DRIFT','TEST') and cmd.get_int('TAP',0)):
            m.lab.allow_contact()
        s=self.snapshot()
        self.require(not m.p['sensor'] and s and a in s['allowed'],'Eddy command unavailable')
        self.require(cmd.get('SESSION')==self.session and cmd.get_int('SEQ')==self.seq
                     and cmd.get_int('REV')==m.rev,'Refresh the panel')
        self.require(not s['auto'],'Wait for Klipper')
        if a not in CONTROLS and a!='OFF':
            self.require(m.status('print_stats')['state'] in ('standby','complete','cancelled'),
                         'Printer not ready')
            self.require(not self.optional('gcode_macro QUIET_SHUTDOWN').get('mode'),'Shutdown active')
        if a in CONTROLS:
            self.require(self.owner and (s['manual'] or s['drift']),'No KPM calibration')
            if a=='COMPLETE':
                self.require(s['drift'] and not s['manual'],'Finish the manual sample first')
                self.require(self.drift_run.get('count',0)>=3,'Collect at least three samples')
            if a in ('STEP','ACCEPT'):
                self.require(s['manual'],'No manual sample')
        elif a!='OFF':
            self.require(not (s['manual'] or s['drift']),'Calibration in progress')
            if a!='SAVE':
                self.require(not s['pending'] and not s['other'],'Pending SAVE_CONFIG')
        self.seq+=1
        self.action=a
        m.busy=True
        self.lines.append('› '+a)
        try:
            self.perform(a,s,cmd)
        except Exception as exc:
            self.capture('!! '+str(exc))
            if a in ('GUESS','REFINE','VERIFY'):
                self.phase=''
            if a in ('HEAT','WIPE','TEST','GUESS','REFINE','VERIFY','DRIFT','CONTACT','ACCEPT') and not m.printer.is_shutdown():
                m.printer.lookup_object('heaters').turn_off_all_heaters()
            raise
        finally:
            self.action=''
            m.busy=False
            del self.lines[:-36]

    def perform(self,a,s,cmd):
        m=self.m
        cfg=m.status('configfile')['settings']
        t=m.status('extruder')
        bed=m.status('heater_bed')
        chip=s['chip']
        if a=='OFF':
            m.run('TURN_OFF_HEATERS')
            return
        if a=='SAVE':
            self.require(s['save'],'Check pending Klipper changes')
            m.run('TURN_OFF_HEATERS\nSAVE_CONFIG')
            return
        if a in CONTROLS:
            if a=='STEP':
                d=cmd.get_float('DZ')
                self.require(abs(d) in (.005,.01,.05,.1,1.),'Invalid TESTZ')
                m.run('TESTZ Z=%.3f'%d)
            else:
                if a=='COMPLETE':
                    self.drift_run['early']=True
                m.run({'ACCEPT':'ACCEPT','COMPLETE':'TEMPERATURE_PROBE_COMPLETE','ABORT':'ABORT'}[a])
                if a=='ABORT':
                    if self.owner=='DRIFT':
                        self.drift_run.update(aborted=True,next=None)
                    self.owner=''
                    m.run('TURN_OFF_HEATERS')
                elif self.owner=='PAPER' or a=='COMPLETE':
                    self.owner=''
            return
        self.owner=''
        if a not in ('REFINE','VERIFY','CENTER'):
            self.phase=''
        if a=='DRIVE' and not s['height']:
            self.require(cmd.get_int('MANUAL',0)==1,'Place sensor 20 mm above bed')
            m.run(DRIVE+' CHIP='+chip)
            return
        if a in ('HOME','LEVEL'):
            self.require(s['height'] or (cfg.get('stepper_z',{}).get('endstop_pin') and not s['virtual']),'Calibrate before Z homing')
            if a=='LEVEL':
                self.require(s['height'],'Calibrate height first')
            if 'bed_mesh' in cfg:
                m.run('BED_MESH_CLEAR')
            if a=='LEVEL':
                m.home_and_level()
            else:
                m.run('G28\nM400')
            return
        if a=='HEAT':
            hot=cmd.get_int('HOT',minval=0,maxval=260)
            plate=cmd.get_int('BED',minval=0)
            self.require(hot<cfg['extruder']['max_temp'] and plate<cfg['heater_bed']['max_temp'],
                         'Heater target outside limits')
            m.run('M140 S%d\nM104 S%d'%(plate,hot))
            return
        self.guard_position()
        self.require(s['height'] or a=='PAPER','Calibrate height first')
        self.require('bed_mesh' not in cfg or m.mesh_is_clear(),
                     'Clear bed mesh first')
        if a=='WIPE':
            m.wipe()
            return
        if a in ('DRIVE','CENTER'):
            self.move(s,20 if a=='DRIVE' else 5)
            if a=='DRIVE':
                m.run(DRIVE+' CHIP='+chip)
            return
        if a=='PAPER':
            self.require(t['temperature']<50 and not t['target'],'Cool nozzle before paper test')
            if s['height']:
                self.move(s,5)
            else:
                self.check_point(s['pos'],s,True)
                self.require(10<=s['pos'][2]<=30,'Check initial Z position')
            self.owner='PAPER'
            m.run(HEIGHT+' CHIP='+chip)
            return
        if a=='DRIFT':
            thermal=s['cfg']
            tap=cmd.get_int('TAP',0,minval=0,maxval=1)
            wipe=cmd.get_int('WIPE',0,minval=0,maxval=1)
            if tap:
                threshold=s['threshold']
                self.require('GUESS' in s['allowed'] and isinstance(threshold,(int,float))
                             and math.isfinite(threshold) and threshold>0,'Check saved tap_threshold')
                self.require(m.levelled(),'Run leveling before contact')
                self.require(t['temperature']<=263,'Nozzle too hot')
            if wipe:
                self.require('WIPE' in s['allowed'] and thermal['calibration_extruder_temp'],
                             'Check brush and calibration_extruder_temp')
            self.require((thermal['calibration_extruder_temp'] or 0)<=260 and
                         (thermal['calibration_extruder_temp'] or 0)<cfg['extruder']['max_temp']
                         and (thermal['calibration_bed_temp'] or 0)<cfg['heater_bed']['max_temp'],
                         'Check calibration heater limits')
            if max(t['temperature'],thermal['calibration_extruder_temp'] or 0)>180:
                self.require(cmd.get_int('HOT_OK',0)==1,'Confirm hot contact')
            self.require(s['temp'] is not None,'No temperature_probe')
            self.require(not t['target'] and not bed['target'],'Turn heaters off before drift calibration')
            target=cmd.get_float('TARGET')
            step=cmd.get_float('STEP')
            self.require(1<=step<=20 and s['temp']+3*step<=target<=(s['cfg']['max_validation_temp'] or 60),
                         'Check TARGET and STEP')
            pt=s['cfg']['calibration_position']
            if pt:
                self.check_point(pt,s,True)
                th=m.status('toolhead')
                self.require(0<pt[2]<=th['axis_maximum'][2],'Check calibration_position')
            self.require(target<cfg['temperature_probe '+chip].get('max_temp',1e6),'Check probe max_temp')
            self.check_point((m.p['ref_x'],m.p['ref_y']),s,True)
            if wipe:
                m.bucket()
                m.wait(thermal['calibration_extruder_temp'])
                m.wipe(parked=True)
                current=self.optional('temperature_probe '+chip).get('temperature')
                self.require(current is not None and current+3*step<=target,
                             'Probe warmed up during wipe. Cool down or check TARGET')
                self.guard_position()
            self.move(s,10)
            self.owner='DRIFT'
            run=self.drift_run=dict(sensor='temperature_probe '+chip,tap=bool(tap),
                                    wipe=bool(wipe),target=target,step=step,points=[],
                                    count=0,next=None,done=False)
            self.last_drift=None
            script=THERMAL+' PROBE=%s TARGET=%g STEP=%g'%(chip,target,step)
            if tap:
                script+=' MANUAL_METHOD=tap'
            self.capture(script)
            m.run(script)
            if hasattr(m.clock,'register_callback'):
                m.clock.register_callback(lambda now:self.watch_drift(run,now))
            return
        tap=a!='TEST' or cmd.get_int('TAP',0,minval=0,maxval=1)
        if tap or a=='TEST':
            self.require(all(not h['target'] or abs(h['temperature']-h['target'])<=3
                             for h in (t,bed)),'Wait for temperature')
        if tap:
            self.require(m.levelled(),'Run leveling before contact')
            self.require('GUESS' in s['allowed'] and (a in ('GUESS','REFINE','VERIFY') or s['threshold']),
                         'Check tap_threshold')
            self.require(t['target']<=260 and t['temperature']<=263,'Nozzle too hot')
            self.require(max(t['temperature'],t['target'])<=180 or cmd.get_int('HOT_OK',0)==1,
                         'Confirm hot contact')
        if a in ('REFINE','VERIFY'):
            self.require(self.phase==('GUESS' if a=='REFINE' else 'REFINE'),'Repeat guess first')
        if a=='TEST':
            n=cmd.get_int('COUNT',minval=2,maxval=30)
            dist=cmd.get_float('DIST')
            self.require(3<=dist<=10,'Check lift')
            if cmd.get_int('WIPE',0,minval=0,maxval=1):
                m.wipe()
        self.move(s,5)
        if a=='CONTACT':
            self.owner='CONTACT'
            m.run(HEIGHT+' CHIP='+chip+' MANUAL_METHOD=tap')
        elif a=='TEST':
            script='PROBE_ACCURACY%s SAMPLES=%d SAMPLE_RETRACT_DIST=%.3f'%(' METHOD=tap' if tap else '',n,dist)
            self.measurements=[]
            self.capture(script)
            m.run(script+'\nM400')
            samples=self.optional('probe_accuracy').get('samples',[])
            values=[v[2] for v in samples] if samples else self.measurements[:]
            self.require(len(values)==n and all(math.isfinite(x) for x in values),'No probe_accuracy samples')
            self.rows=(self.rows+[dict(id=self.seq,xy=[m.p['ref_x'],m.p['ref_y']],tap=bool(tap),dist=dist,bed=bed['temperature'],
                hot=t['temperature'],temp=s['temp'],values=values,mean=statistics.mean(values),
                spread=max(values)-min(values),sigma=statistics.pstdev(values))])[-8:]
        else:
            m.run(TAP+' TAP='+a.lower()+'\nM400')
            self.phase=a
