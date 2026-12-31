"""Optional workshop. Sampling is read-only. Only the normal start path moves."""
import copy
import json
import logging
import math
import os
import statistics
import time
from .lab import save
from .settings import validate as validate_main

DEFAULT=dict(automation=True,track=False,late=False,after=False,boost=False,capacity=1000,
             nozzle='',tips=[],wipes=[],tasks=[],density=1.24,flow=0,
             machine='',low=180,high=280,hidden=[],history=True)
PAGES='heat drives tips wipes checks care plan camera jobs keys copies layer lighting sound eddy health service logs analysis'.split()


def need(ok,key='Studio settings'):
    if not ok:
        raise ValueError(key)


def number(n,a,b):
    need(type(n) in (float,int) and math.isfinite(n) and a<=n<=b)


def label(s):
    need(isinstance(s,str) and s.strip()==s and len(s)<=60 and s.isprintable())


def validate(p):
    need(type(p)==dict and p.keys()==DEFAULT.keys())
    for k in ('automation','track','late','after','boost','history'):
        need(type(p[k])==bool,k)
    label(p['machine'])
    label(p['nozzle'])
    for k,a,b in [('capacity',1,1000000),('density',.1,10),('flow',0,500),
                  ('low',0,500),('high',p['low'],500)]:
        number(p[k],a,b)
    need(type(p['hidden'])==list and len(p['hidden'])<=len(PAGES)
         and all(k in PAGES for k in p['hidden']))
    for k in ('tips','wipes','tasks'):
        rows=p[k]
        need(type(rows)==list and len(rows)<=20,k)
        names=set()
        for r in rows:
            need(type(r)==dict and 'name' in r)
            label(r['name'])
            name=r['name'].upper()
            need(name and name not in names,k)
            names.add(name)
            if k=='tips':
                need(set(r)=={'name','diameter','metal','trim','apply'})
                number(r['diameter'],.1,2)
                label(r['metal'])
                number(r['trim'],-.15,.15)
                need(type(r['apply'])==bool)
            elif k=='wipes':
                need(set(r)=={'name','pattern','cycles','speed','retries'})
                for f,a,b in [('pattern',0,3),('cycles',1,8),('speed',5,80),('retries',0,2)]:
                    need(type(r[f])==int)
                    number(r[f],a,b)
            else:
                need(set(r)=={'name','unit','limit'} and r['unit'] in ('h','kg','jobs','brush'))
                number(r['limit'],.001,1000000)
    need(not p['nozzle'] or any(t['name']==p['nozzle'] for t in p['tips']),'Nozzle')


def estimate(rows,bed,start,chamber=0,ambient=None):
    samples=[]
    for r in rows:
        if r.get('initial') is None or not r.get('ready') or abs(r['target']-bed)>3 or r.get('chamberGoal',0)!=chamber:
            continue
        if chamber and (ambient is None or r.get('ambient') is None or abs(r['ambient']-ambient)>5):
            continue
        if r['target']-r['initial']<8 or start>=bed:
            continue
        if abs(start-r['initial'])>15:
            continue
        samples.append(r['ready']*(bed-start)/(r['target']-r['initial']))
    return round(statistics.median(samples)) if samples else None


class Studio:
    def __init__(self,m):
        self.m=m
        self.next={}
        self.path=m.path+'.studio'
        self.p=copy.deepcopy(DEFAULT)
        self.rev=self.seq=0
        self.job=None
        self.fault=''
        self.selection={}
        self.cool=None
        self.data=dict(jobs=[],service=[],backups=[],counts={},totals={},lanes=[0,0,0],material='')
        try:
            if os.path.isfile(self.path):
                with open(self.path) as f:
                    obj=json.load(f)
                validate(obj['settings'])
                self.p=obj['settings']
                self.rev=obj['revision']
            if os.path.isfile(self.path+'.history'):
                with open(self.path+'.history') as f:
                    self.data.update(json.load(f))
        except Exception as exc:
            self.fault=str(exc)[:160]
        m.g.register_command('KPM_STUDIO',self.command)
        if hasattr(m.printer,'add_object'):
            m.printer.add_object('kpm_studio',self)
        m.printer.register_event_handler('klippy:ready',self.ready)

    def ready(self):
        c=self.m.clock
        if not self.fault and self.p['history']:
            try:
                # A rolling snapshot also covers symlink installations updated in place.
                path=self.path+'.checkpoint'
                version=self.m.VERSION
                if os.path.isfile(path):
                    with open(path) as stream:
                        old=json.load(stream)
                    if old['version']!=version:
                        save(self.path+'.previous',old)
                self.checkpoint(version)
            except Exception:
                logging.exception('Studio checkpoint')
        c.register_timer(self.tick,c.monotonic()+2)

    def checkpoint(self,version=None):
        if not self.p['history'] or self.fault:
            return
        try:
            if version is None:
                version=self.m.VERSION
            files={}
            for suffix in ('','.lighting','.sound','.lab','.studio'):
                if os.path.isfile(self.m.path+suffix):
                    with open(self.m.path+suffix) as stream:
                        files['kpm.json'+suffix]=json.load(stream)
            save(self.path+'.checkpoint',dict(version=version,files=files))
        except Exception:
            logging.exception('KPM checkpoint')

    def get_status(self,eventtime):
        return dict(self.data,settings=self.p,rev=self.rev,seq=self.seq,fault=self.fault,
                    selection=self.selection.copy(),current=copy.deepcopy(self.job))

    def commit(self):
        if self.fault:
            return
        try:
            save(self.path+'.history',self.data)
            self.seq+=1
        except Exception:
            logging.exception('Studio history')
            self.fault='History write failed'

    def backup(self):
        if not self.p['history'] or self.fault:
            return
        m=self.m
        entry=dict(time=int(time.time()),settings=m.p.copy(),catalog=m.catalog,
                   fans=m.assignments(),studio=self.p,machine=m.machine_data())
        self.data['backups']=(self.data['backups']+[entry])[-8:]
        self.commit()

    def command(self,cmd):
        m=self.m
        m.idle()
        if (m.active and m.status('print_stats')['state'] not in ('complete','cancelled','error')) or self.fault:
            raise cmd.error(self.fault or 'KPM active')
        try:
            action=cmd.get('ACTION','SAVE').upper()
            if action in ('HEAT','WIPE'):
                need(not m.active,'Unpaired KPM start')
                need(not m.printer.is_shutdown() and not m.status('virtual_sdcard')['is_active'],'Busy')
                quiet=m.printer.lookup_object('gcode_macro QUIET_SHUTDOWN',None)
                need(not quiet or not quiet.get_status(m.clock.monotonic()).get('mode'),'Shutdown')
                if action=='HEAT':
                    bed=cmd.get_float('BED')
                    maximum=m.status('configfile')['settings']['heater_bed']['max_temp']
                    need(0<bed<maximum and not m.status('heater_bed')['target'],'Check bed target')
                    plate=next((r for r in m.lab.p['plates'] if r['id']==m.lab.default_plate()),None)
                    need(not plate or bed<=plate['max'],'Plate limit')
                    m.run('M140 S%.2f'%bed)
                else:
                    m.homed()
                    m.geometry(m.p)
                    m.run('CLEAN_NOZZLE WIPE=1')
                return
            if action=='SELECT':
                if m.lab.pinned and cmd.get_int('PLATE',0):
                    raise ValueError('Switch the build plate to Auto in KPM first')
                for key,rows in [('plate',m.lab.p['plates']),('nozzle',self.p['tips']),
                                 ('material',m.catalog['rows'] if m.catalog else ['PLA','PETG','ABS'])]:
                    idx=cmd.get_int(key.upper(),None,minval=0,maxval=len(rows))
                    if idx is not None:
                        if idx:
                            self.selection[key]=idx
                        else:
                            self.selection.pop(key,None)
                cmd.respond_info('KPM next: '+str(self.selection))
                return
            need(cmd.get_int('REV')==self.rev,'Reload Studio')
            raw=cmd.get('DATA','')
            need(len(raw)<=40000)
            v=json.loads(bytes.fromhex(raw).decode())
            if action=='SAVE':
                validate(v)
                self.backup()
                need(not self.fault)
                save(self.path,dict(settings=v,revision=self.rev+1))
                self.rev+=1
                self.p=v
                self.checkpoint()
                self.selection={}
                return
            label(v['note'])
            if action=='SERVICE':
                need(v['name'] in [t['name'] for t in self.p['tasks']])
                row=dict(time=int(time.time()),name=v['name'],note=v['note'],base=self.data['totals'].copy())
                self.data['service']=(self.data['service']+[row])[-200:]
            elif action=='RATE':
                r=next(r for r in self.data['jobs'] if r['id']==v['id'])
                number(v['rating'],1,5)
                number(v['delta'],-.3,.3)
                need(type(v['confirmed'])==bool)
                r.update(rating=v['rating'],delta=v['delta'],confirmed=v['confirmed'],note=v['note'])
            else:
                raise ValueError('Action')
            self.commit()
            need(not self.fault)
        except Exception as exc:
            raise cmd.error('KPM Studio: '+str(exc))

    def begin(self,cmd):
        m=self.m
        if self.job:
            self.finish('interrupted')
        if self.cool:
            self.cool=None
            self.commit()
        self.next=self.selection
        self.selection={}
        self.tip=None
        self.wipe_recipe={}
        if self.fault:
            raise m.g.error(self.fault)
        if self.p['track']:
            t=m.readings_now()
            initial=t['bed']
            bed=cmd.get_float('BED')
            self.job=dict(id=str(time.time_ns()),time=int(time.time()),target=bed,initial=initial,
                          ambient=t['chamber'],hot=cmd.get_float('EXTRUDER'),curve=[],phase='prep',
                          file=m.status('print_stats').get('filename',''),diameter=self.filament(),
                          density=self.p['density'],seen=False)
            self.started=m.clock.monotonic()
            self.sample(self.started)

    def filament(self):
        return self.m.status('configfile')['settings']['extruder'].get('filament_diameter',1.75)

    def configure(self,mat):
        m=self.m
        p=self.p
        if not p['automation']:
            pass
        elif self.next.get('nozzle'):
            self.tip=p['tips'][self.next['nozzle']-1]
        elif p['nozzle']:
            self.tip=next(t for t in p['tips'] if t['name']==p['nozzle'])
        if self.tip:
            diameter=m.status('configfile')['settings']['extruder']['nozzle_diameter']
            if abs(diameter-self.tip['diameter'])>=.001:
                raise m.g.error('Nozzle diameter mismatch')
        for r in p['wipes'] if p['automation'] else []:
            if mat and mat.upper()==r['name'].upper():
                self.wipe_recipe={k:r[k] for k in ('pattern','speed','cycles','retries')}
                m.p=dict(m.p,**self.wipe_recipe)
                validate_main(m.p)
        if self.job:
            j=self.job
            goal=m.p['chamber'] if m.p['soak'] else 0
            j.update(material=mat,tip=self.tip['name'] if self.tip else '',chamberGoal=goal,
                     plate=m.lab.current,level=m.p['level'],sensor=m.p['sensor'])
            if j['initial'] is not None:
                j['eta']=estimate(self.data['jobs'],j['target'],j['initial'],goal,j['ambient'])

    def heated(self):
        if self.job:
            self.job['ready']=round(self.m.clock.monotonic()-self.started,1)

    def selected(self):
        if not self.p['automation']:
            return None
        if self.selection.get('nozzle'):
            return self.p['tips'][self.selection['nozzle']-1]
        return next((t for t in self.p['tips'] if t['name']==self.p['nozzle']),None)

    def trim(self,mm):
        tip=getattr(self,'tip',None)
        return tip['trim'] if tip and tip['apply'] else mm

    def sample(self,now):
        m=self.m
        j=self.job
        stats=m.status('print_stats')
        state=stats.get('state')
        elapsed=round(now-self.started)
        if state in ('printing','paused'):
            j.update(seen=True,file=stats.get('filename',''),used=stats.get('filament_used',0),
                     layer=(stats.get('info') or {}).get('current_layer'))
        if j['seen'] and not m.busy and state in ('complete','cancelled','error','standby'):
            j.update(used=stats.get('filament_used',j.get('used',0)) if state!='standby' else j.get('used',0))
            self.finish(state,stats.get('message',''))
            return
        if j['phase']=='print' and state=='printing':
            j['liveZ']=round(m.status('gcode_move')['homing_origin'][2],5)
        if j['curve'] and elapsed-j['curve'][-1][0]<(5 if elapsed<1800 else 60):
            return
        d=m.readings_now()
        j['curve'].append([elapsed,round(m.status('extruder')['temperature'],1),d['bed'],d['chamber'],d['eddy']])
        if len(j['curve'])>720:
            j['curve']=j['curve'][::2]
        if j.get('eta') and not j.get('ready') and elapsed>max(90,1.5*j['eta']):
            j['slow']=True

    def tick(self,now):
        try:
            if self.job:
                self.sample(now)
            elif self.cool:
                j,start,last=self.cool
                dt=now-start
                if dt-last>=30:
                    m=self.m
                    temp=m.status('extruder')
                    bed=m.status('heater_bed')
                    if temp['target'] or bed['target'] or m.status('print_stats')['state'] in ('printing','paused'):
                        self.cool=None
                        return now+2
                    j['curve'].append([j['duration']+round(dt),round(temp['temperature'],1),round(bed['temperature'],1),
                                       m.sensor('temperature_sensor Chamber'),m.sensor('temperature_probe btt_eddy')])
                    self.cool=(j,start,dt)
                    if dt>=1800 or (temp['temperature']<45 and bed['temperature']<45):
                        self.cool=None
                        self.commit()
        except Exception:
            logging.exception('KPM monitor')
        return now+2

    def wipe(self,lane):
        if not self.p['track']:
            return
        for i in range(3) if lane is None else [lane]:
            self.data['lanes'][i]+=1
        self.data['totals']['brush']=self.data['totals'].get('brush',0)+1
        if self.job:
            self.job['brush']=self.job.get('brush',0)+1
        else:
            self.commit()

    def finish(self,state,error=''):
        j=self.job
        if not j:
            return
        self.job=None
        m=self.m
        if state in ('complete','ended'):
            self.cool=(j,m.clock.monotonic(),-30)
        j.update(state=state,error=str(error)[:200],duration=round(m.clock.monotonic()-self.started),
                 info=copy.deepcopy(m.info),samples=list(m.samples))
        j['kg']=round((j.get('used') or 0)*math.pi*(j['diameter']/2)**2*j['density']/1e6,6)
        self.data['jobs']=(self.data['jobs']+[j])[-40:]
        counts=self.data['counts'].setdefault(j.get('tip',''),{})
        for k,x in dict(h=j['duration']/3600,kg=j['kg'],jobs=1,brush=j.get('brush',0)).items():
            counts[k]=counts.get(k,0)+x
            if k!='brush':
                self.data['totals'][k]=self.data['totals'].get(k,0)+x
        self.commit()

    def summary(self):
        j=self.job
        latest={r['name']:r['base'] for r in self.data['service']}
        due=[r['name'] for r in self.p['tasks'] if self.data['totals'].get(r['unit'],0)
             -latest.get(r['name'],{}).get(r['unit'],0)>=r['limit']]
        return dict(rev=self.rev,seq=self.seq,settings=self.p,due=due,selection=self.selection.copy(),tip=self.selected(),
                    stage='PRINT' if self.m.active and not self.m.busy else ('END' if getattr(self.m,'ending',False) else
                          next((v for k,v in [('Прогрев','BED'),('Хоуминг','HOME'),('Очистка','WIPE'),('Карта','MESH'),('Рабочая','NOZZLE'),('Стабилизация','SOAK'),('Ошибка','ERROR')] if getattr(self.m,'stage','').startswith(k)),'PREP' if self.m.busy else 'IDLE')),
                    current={k:j.get(k) for k in ('id','phase','layer','eta','ready','slow')} if j else {},
                    remaining=max(0,round(self.started+j['eta']-self.m.clock.monotonic())) if j and j.get('eta') and 'ready' not in j else 0)
