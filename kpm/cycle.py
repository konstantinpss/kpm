"""Optional lifecycle helpers. No independent motion thread."""
import json
import re
import logging
import math
import os
import statistics
import tempfile
import time
from . import features as ft, catalog, geometry as geo
from .analyzer import signature
from .settings import resolve_trim


class Cycle:
    def init_cycle(self):
        from .lab import Lab
        self.lab=Lab(self)
        self.catalog=None
        self.fan_map=None
        self.book={'runs':[],'brush':0,'mm':0.,'purged':0.,'hours':0.}
        self.bookpath=self.path+'.stats'
        try:
            with open(self.bookpath) as f:
                self.book.update(json.load(f))
        except FileNotFoundError:
            pass
        except Exception:
            logging.warning('KPM: ошибка журнала',exc_info=True)
        self.air_state=None
        self.skip_once=False
        self.configured=None
        self.info={}

    def save_book(self):
        try:
            with tempfile.NamedTemporaryFile('w',dir=os.path.dirname(self.path),delete=False) as f:
                json.dump(self.book,f,allow_nan=False)
            os.replace(f.name,self.bookpath)
        except Exception:
            logging.warning('KPM: не записан журнал',exc_info=True)

    def cmd_SERVICE_RESET(self,cmd):
        self.idle()
        name=cmd.get('PART','').upper()
        if name=='BRUSH':
            self.book.update(brush=0,mm=0.)
        elif name=='FILTER' and not self.air_state:
            self.book['hours']=0.
        elif name=='BUCKET':
            self.book['purged']=0.
        else:
            raise cmd.error('KPM: PART=BRUSH, BUCKET или FILTER при выключенной автоматике')
        self.save_book()

    def cmd_SKIP_SOAK(self,cmd):
        self.idle()
        self.skip_once=bool(cmd.get_int('VALUE',1,minval=0,maxval=1))
        cmd.respond_info('KPM: пропуск выдержки на один старт · '+str(self.skip_once))

    def sensor(self,key):
        try:
            t=self.status(key)['temperature']
            if math.isfinite(t) and 0<t<150:
                return round(t,2)
        except Exception:
            pass

    def readings_now(self):
        return dict(chamber=self.sensor('temperature_sensor Chamber'),
                    eddy=self.sensor('temperature_probe btt_eddy'),
                    bed=self.sensor('heater_bed'))

    def soak(self,bed,skip):
        p=self.p
        if not p['soak'] or skip:
            return
        if not bed:
            raise self.g.error('KPM: для выдержки нужен нагретый стол')
        self.note('Стабилизация температур')
        now=self.clock.monotonic()
        limit=now+p['soak_min']*60
        samples=[]
        while now<limit:
            if self.air_state:
                self.drive_air()
            data=self.readings_now()
            if self.p['sensor']:
                del data['eddy']
            if data['chamber'] is None and not p['chamber']:
                del data['chamber']
            if None in data.values():
                raise self.g.error('KPM: нет показаний контролируемых датчиков')
            if self.printer.is_shutdown() or abs(self.status('heater_bed')['target']-bed)>.1:
                raise self.g.error('KPM: нагрев прерван')
            samples.append((now,data))
            while len(samples)>1 and samples[1][0]<=now-p['window_s']:
                samples.pop(0)
            spread=max(max(a)-min(a) for a in zip(*(d.values() for _,d in samples)))
            self.info.update(data,swing=round(spread,2),remaining=int(limit-now))
            if (now-samples[0][0]>=p['window_s'] and spread<=p['swing']
                    and data.get('chamber',0)>=p['chamber'] and abs(data['bed']-bed)<=2):
                self.info.pop('remaining',None)
                return
            now=self.clock.pause(now+5)
        raise self.g.error('KPM: истёк лимит стабилизации')

    def plan_file(self):
        p=self.p
        self.cancel_capture=None
        self.review.stop()
        self.review.report=dict(ok=False,reason='Автоочистка выключена')
        need=p['park'] or p['adaptive'] or (self.catalog['mode']==1 if self.catalog else p['material']==1) or 1<=p['line_mode']<=4
        if not need and not p['finish']:
            return {}
        if not need:
            self.review.begin(self.sd(),p)
            return {}
        self.note('Анализ G-кода')
        self.review.begin(self.sd(),dict(p,_plan=True))
        now=self.clock.monotonic()
        until=now+120
        while self.review.proc is not None and now<until:
            self.review.poll()
            if self.review.proc is None:
                break
            if self.printer.is_shutdown():
                raise self.g.error('KPM: принтер остановлен')
            now=self.clock.pause(now+.25)
        r=self.review.poll()
        if r.get('bounds') and self.valid_file(r):
            return r
        self.g.respond_info('KPM: нет подтверждённых границ · штатная карта, без линии, общий автопрофиль')
        return {}

    def valid_file(self,r):
        sd=self.sd()
        try:
            return (sd['is_active'] and sd['file_path']==self.review.path
                    and signature(os.stat(self.review.path))==self.review.sig
                    and self.review.start==r['start']==sd['file_position'])
        except (KeyError,AttributeError,OSError):
            return False

    def planning(self,r):
        p=self.p
        self.local_ref=None
        self.tracks=[]
        self.stripe=self.area=None
        self.line_conflict=False
        if not r:
            return
        mesh=self.status('configfile')['settings']['bed_mesh']
        reg=list(mesh.get('mesh_min') or [])+list(mesh.get('mesh_max') or [])
        if (len(reg)!=4 or p['sensor']==7 or not mesh.get('mesh_min') or
                reg[0]>=reg[2] or reg[1]>=reg[3]):

            self.g.respond_info('KPM: другая область карты · адаптация и линия пропущены')
            return
        b=list(r['bounds'])
        physical=geo.bed(p)
        usable=[fn(x,y) for x,y,fn in zip(reg,physical,[max,max,min,min])]
        self.tracks=ft.passes(p,b,r['first'],usable)
        if self.tracks:
            self.stripe=self.tracks[0]
            for a,c,u,v in self.tracks:
                b=[min(b[0],a,u),min(b[1],c,v),max(b[2],a,u),max(b[3],c,v)]
        ref=mesh.get('zero_reference_position') or [(reg[i]+reg[i+2])/2 for i in range(2)]
        hardware=self.machine_data()
        algorithm=hardware.get('algorithm','lagrange')
        # Tap is a nozzle contact. During the contact the coil must also be on the plate.
        if p['adaptive'] and p['local_tap'] and p['tap'] and not p['sensor']:
            src=r['bounds']
            candidate=tuple(math.floor((src[i]+src[i+2])*500+.5)/1000 for i in (0,1))
            if hardware.get('local_capable') and all(
                    max(hardware['lo'][i]+2,reg[i]+1)<=v<=min(hardware['hi'][i]-2,reg[i+2]-1)
                    and physical[i]+10<=v<=physical[i+2]-10
                    and physical[i]+10<=v+hardware['eddy_offset'][i]<=physical[i+2]-10
                    for i,v in enumerate(candidate)):
                self.local_ref=candidate
            else:
                self.g.respond_info('KPM: локальный Tap недоступен · штатная точка')
        xy=self.local_ref or ref
        self.area=ft.grid(dict(p,pitch=self.lab.density(),ref_x=xy[0],ref_y=xy[1]),b,reg,algorithm)
        if not self.area:
            self.local_ref=None
            if p['adaptive']:
                self.g.respond_info('KPM: адаптация недоступна · штатная карта')
        if self.local_ref:
            self.g.respond_info('KPM: Tap XY %.3f, %.3f'%self.local_ref)
        self.info.update(area=self.area,line=self.stripe,tracks=self.tracks,bounds=r["bounds"])
        if self.area:
            self.g.respond_info('KPM: карта X%d Y%d … X%d Y%d · %d × %d'%tuple(self.area))

    def calibrated_scan(self,script):
        point=getattr(self,'local_ref',None)
        if not point:
            self.run(script)
            return
        mgr=self.reference_manager()
        if not mgr or tuple(mgr.zero_ref_pos)!=(self.p['ref_x'],self.p['ref_y']):
            raise self.g.error('KPM: привязка изменилась после Tap')
        old=mgr.zero_ref_pos
        try:
            mgr.zero_ref_pos=point
            if tuple(mgr.get_zero_ref_pos())!=point:
                raise self.g.error('KPM: не принята локальная точка')
            self.run(script+' PROFILE=kpm_local')
            bm=self.printer.lookup_object('bed_mesh')
            surface=bm.get_mesh()
            state=self.status('bed_mesh')
            bounds=[*state['mesh_min'],*state['mesh_max']]
            matrix=state.get('probed_matrix') or []
            if not (len(matrix)==self.area[5] and all(len(row)==self.area[4] for row in matrix)
                    and len(bounds)==4 and all(bounds[i]<=v<=bounds[i+2] for i,v in enumerate(point))
                    and all(abs(x-y)<.32 for x,y in zip(bounds,self.area))
                    and surface and abs(surface.calc_z(*point))<=.0001):
                raise self.g.error('KPM: карта не привязана к локальному Tap')
        except Exception:
            self.run('BED_MESH_CLEAR')
            raise
        finally:
            mgr.zero_ref_pos=old

    def scan_bed(self):
        p=self.p
        script=self.mesh_command()
        if self.area:
            script+=' MESH_MIN=%g,%g MESH_MAX=%g,%g PROBE_COUNT=%d,%d'%tuple(self.area)
        for i in range(2):
            self.run('M400')
            started=self.clock.monotonic()
            self.calibrated_scan(script)
            self.run('M400')
            actual=self.status('bed_mesh')
            if actual.get('mesh_min') and actual.get('mesh_max'):
                self.info['scan_bounds']=list(actual['mesh_min'])+list(actual['mesh_max'])
            hw=self.machine_data()
            self.info.update(scan_seconds=round(self.clock.monotonic()-started,3),
                             scan_method=self.mesh_command(),scan_full=hw.get('region',[])+hw.get('grid',[]),scan_speed=hw.get('speed'))
            try:
                data=ft.metrics(self.status('bed_mesh')['probed_matrix'])
            except (KeyError,ValueError,TypeError):
                if p['guard'] or self.stripe or getattr(self,'local_ref',None):
                    raise self.g.error('KPM: нет корректной карты')
                return
            if hasattr(self,'studio') and self.studio.job:
                grid=self.status('bed_mesh')['probed_matrix']
                if len(grid)<=41 and all(len(r)<=41 for r in grid):
                    self.studio.job['mesh']=[[round(v,5) for v in r] for r in grid]
            self.info.update(data,scans=i+1)
            if not p['sensor'] and self.lab.p['verify'] and data['spike']>self.lab.p['alert']:
                if not i:
                    self.lab.verify_spot(self.status('bed_mesh'))
                    continue
                raise self.g.error('KPM: persistent mesh spike')
            if p['history'] and (i or not p['guard'] or (data['span']<=p['span_max'] and data['spike']<=p['spike_max'])):
                self.lab.snapshot(self.status('bed_mesh'),data)
            if not p['guard'] or (data['span']<=p['span_max'] and data['spike']<=p['spike_max']):
                return
            if not i:
                self.note('Проверка карты · повторный проход')
                self.run('BED_MESH_CLEAR')
        raise self.g.error('KPM: повторная карта вне допуска')

    def line_ready(self,r,offset):
        if not self.stripe or not self.valid_file(r):
            self.g.respond_info('KPM: нет подтверждённого места · линия пропущена')
            return False
        e=self.status('extruder')
        mesh=self.status('bed_mesh')
        points=[xy for row in self.tracks for xy in (row[:2],row[2:])]
        if (not e['can_extrude'] or abs(e['temperature']-self.source)>5
                or self.p['line_height']+offset<.12 or not mesh.get('mesh_min') or not mesh.get('mesh_max')
                or any(not mesh['mesh_min'][i]<=v<=mesh['mesh_max'][i]
                       for xy in points for i,v in enumerate(xy))):
            self.g.respond_info('KPM: не выполнены условия продувки')
            return False
        self.homed()
        th=self.status('toolhead')
        if any(not th['axis_minimum'][i]<=v<=th['axis_maximum'][i]
               for xy in points for i,v in enumerate(xy)):
            raise self.g.error('KPM: линия за пределами хода')
        return True

    def trace_line(self,r):
        p=self.p
        if p['line_mode'] not in range(1,5) or not self.line_ready(r,self.offset):
            return
        cfg=self.status('configfile')['settings']['extruder']
        w,h=p['line_width'],p['line_height']
        area=h*(w-h)+math.pi*h*h/4
        volume=area*p['line_length']*p['line_flow']/100
        filament=volume/(math.pi*(cfg['filament_diameter']/2)**2)
        count=len(self.tracks)
        if p['line_log']:
            self.g.respond_info('KPM: линия %d × %.3f = %.3f мм филамента · %.2f мм³ · M221 %.1f%%' %
                (count,filament,count*filament,count*volume,100*self.status('gcode_move').get('extrude_factor',1.)))
        moves=['G90','M83','G1 Z%.3f F300'%p['clearance']]
        for i,(a,b,c,d) in enumerate(self.tracks):
            moves.append('G1 X%.3f Y%.3f F%d'%(a,b,p['line_feed']*60 if i else 3000))
            if not i:
                moves.append('G1 Z%.3f F120'%h)
            moves.append('G1 X%.3f Y%.3f E%.5f F%d'%(c,d,filament,p['line_feed']*60))
        self.run('SAVE_GCODE_STATE NAME=kpm_line')
        try:
            self.run('\n'.join(moves+['G1 Z2 F300','M400']))
        finally:
            self.run('RESTORE_GCODE_STATE NAME=kpm_line MOVE=0')
        self.info.update(volume=round(volume*count,2),line_e=round(filament*count,5))
        from .geometry import zones,collision
        self.line_conflict=any(collision(zones(p),min(a,c),min(b,d),max(a,c),max(b,d),h)
                               for a,b,c,d in self.tracks)

    def run_start(self,cmd):
        self.stop_air()
        start=self.clock.monotonic()
        self.info={'time':int(time.time()),'ok':False}
        self.samples=[]
        self.configured=self.p
        skip=self.skip_once
        self.skip_once=False
        try:
            studio=getattr(self,'studio',None)
            if studio:
                studio.begin(cmd)
            choice=studio.next.get('material',0) if studio else 0
            r=self.plan_file()
            if self.catalog is not None:
                self.p,mat=catalog.apply(self.p,dict(self.catalog,mode=choice+1) if choice else self.catalog,cmd.get_float('EXTRUDER'),
                                         r.get('material',''),r.get('preset',''))
            else:
                if choice:
                    self.p=dict(self.p,material=choice+1)
                detected=r.get('material','')
                mat=ft.material(self.p,detected if detected in ('ABS','PLA','PETG') else '')
                self.p=ft.effective(self.p,mat)
            self.g.respond_info('KPM: профиль '+(mat or 'Общий'))
            self.lab.select(cmd)
            self.info.update(material=mat or 'Общий',tap_temp=self.p['eddy_temp'] if self.p['tap'] and not self.p['sensor'] else self.p['second'])
            if studio:
                studio.configure(mat)
            self.planning(r)
            # Publish the same target the probe will use, including safe fallback.
            if self.p['tap'] and self.p['sensor']<=2:
                self.info.update(tap_plan_xy=list(self.contact_point()),
                                 tap_local=bool(self.local_ref),
                                 tap_local_requested=bool(self.p['adaptive'] and self.p['local_tap']
                                                          and not self.p['sensor']))
            self.start(cmd,r,skip)
            self.info.update(ok=True,offset=self.offset)
        except Exception as exc:
            self.info['error']=str(exc)[:180]
            self.stop_air()
            raise
        finally:
            self.local_ref=None
            self.p=self.configured
            self.configured=None
            self.info['seconds']=int(self.clock.monotonic()-start)
            if self.p['history']:
                self.book['runs']=(self.book['runs']+[dict(self.info)])[-30:]
                self.save_book()
                if self.info.get('ok'):
                    self.lab.record_mechanics()

    def tap_record(self,z):
        self.info.update(tap_xy=list(self.contact_point()),tap=z,spread=round(max(self.samples)-min(self.samples),6))
        prev=[s['tap'] for s in self.book['runs'] if s.get('ok') and 'tap' in s
              and s.get('tap_xy',[self.p['ref_x'],self.p['ref_y']])==self.info['tap_xy']
              and all(self.info.get(k)==s.get(k) for k in ('hot','target','tap_temp'))][-5:]
        if self.p['guard'] and prev and abs(z-statistics.median(prev))>self.p['drift_max']:
            self.info['warn']='Tap отличается от предыдущих запусков'
            self.g.respond_info('KPM: '+self.info['warn'])

    def correction(self,hot,report):
        mm,source=resolve_trim(self.p,hot)
        mat=self.info.get('material','').lower()
        if self.p['tap'] and (self.catalog or self.p.get(mat+'_own')):
            source='профиль '+mat.upper()
        if self.configured is not None and self.p['tap'] and (self.lab.runplate or self.lab.p['apply']):
            mm=self.lab.trim(hot,mm)
            source='KPM Lab'+(' · '+self.lab.current if self.lab.current else '')
        if self.configured is not None and self.p['tap'] and hasattr(self,'studio') and not self.lab.pinned:
            adjusted=self.studio.trim(mm)
            if adjusted!=mm:
                mm,source=adjusted,'Studio'
        report('KPM: EXTRUDER=%g °C · %s · Z=%+.3f мм'%(hot,source,mm))
        return mm

    def fan_names(self):
        return sorted({key[12:] for key,_ in self.printer.lookup_objects('fan_generic')
                       if key.startswith('fan_generic ') and
                       re.fullmatch(r'[\w.:-]+',key[12:])})

    def assignments(self):
        if self.fan_map is not None:
            return self.fan_map.copy()
        names=self.fan_names()
        return {key: next((n for n in names if n.lower()==key),'')
                for key in ('nevermore','evenmore','exhaust')}

    def validate_fans(self,m,live=False):
        if type(m)!=dict or set(m)!={'nevermore','evenmore','exhaust'}:
            raise ValueError('Invalid fan assignments')
        used=set()
        for name in m.values():
            if type(name)!=str or (name and not re.fullmatch(r'[\w.:-]+',name)):
                raise ValueError('Invalid fan name')
            if not name:
                continue
            if name in used or (live and name not in self.fan_names()):
                raise ValueError('Duplicate or missing fan_generic: '+name)
            used.add(name)
        return m

    def start_air(self):
        p=self.p
        if not p['air']:
            return
        prefix=self.info['material'].lower()
        if self.catalog or prefix=='общий':
            prefix='base'
        fans={}
        mapping=self.assignments()
        available=self.fan_names()
        for role,actual in mapping.items():
            value=p[prefix+'_'+role]
            if value<0 or not actual:
                continue
            if actual not in available:
                self.g.respond_info('KPM: пропуск fan_generic '+actual)
                continue
            old=self.status('fan_generic '+actual)['speed']
            fans[actual]=[old,value/100.,None]
        if not fans:
            return
        self.air_state=dict(fans=fans,exhaust=mapping['exhaust'],target=p['chamber'],post=None,
                            last=self.clock.monotonic(),minutes=p['after_min'])
        self.drive_air()
        ticket=self.air_state
        def tick(now):
            if ticket is not self.air_state or self.printer.is_shutdown():
                return self.clock.NEVER
            try:
                # The command is serialized by Klipper's G-code mutex.
                self.g.run_script('KPM_AIR_TICK')
            except Exception:
                logging.exception('KPM fan timer')
            return now+10 if ticket is self.air_state else self.clock.NEVER
        self.clock.register_timer(tick,self.clock.monotonic()+10)

    def cmd_AIR_TICK(self,cmd):
        if not self.air_state:
            return
        if self.air_state['post'] is None and not self.busy:
            if self.status('print_stats')['state'] not in ('printing','paused'):
                self.stop_air()
                return
        self.drive_air()

    def drive_air(self,restore=False):
        a=self.air_state
        now=self.clock.monotonic()
        post=a['post']
        if not restore and post is not None and now-post>=a['minutes']*60:
            self.stop_air()
            return
        if any(name!=a['exhaust'] and (v[2] or 0)>0 for name,v in a['fans'].items()):
            self.book['hours']+=(now-a['last'])/3600
        a['last']=now
        for name,item in a['fans'].items():
            old,speed,last=item
            if name==a['exhaust']:
                if post is not None:
                    speed*=min(1,(now-post)/max(1,a['minutes']*30))
                elif a['target']:
                    temp=self.sensor('temperature_sensor Chamber')
                    if temp is None:
                        speed=old
                    else:
                        speed*=max(0,min(1,(temp-a['target'])/3))
            val=round(old if restore else speed,3)
            if val!=last:
                self.run('SET_FAN_SPEED FAN=%s SPEED=%.3f'%(name,val))
                item[2]=val

    def stop_air(self):
        if self.air_state:
            try:
                if not self.printer.is_shutdown():
                    self.drive_air(True)
            finally:
                self.air_state=None
                self.save_book()

    def after_air(self):
        if self.air_state:
            if self.air_state['minutes']:
                self.air_state['post']=self.clock.monotonic()
                self.drive_air()
            else:
                self.stop_air()
