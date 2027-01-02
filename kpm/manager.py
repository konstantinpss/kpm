"""Klipper lifecycle, state and orchestration."""
import os
import json
import logging
import tempfile
import math
from . import analyzer as pathcheck
from .settings import OPTIONS, GEOMETRY, validate, migrate, resolve_trim
from .cleaner import Cleaner
from .probing import Probing


from .cycle import Cycle
from . import features, catalog
from .hardware import Hardware
from .sensors import driver
from .lighting import Lighting
from .sound import Sound
from .eddy import Eddy

from .parking import Parking

class PrintManager(Parking, Cleaner, Probing, Cycle, Hardware):
    VERSION='0.22.0'

    def __init__(self, config):
        self.printer = config.get_printer()
        self.g = self.printer.lookup_object('gcode')
        self.clock = self.printer.get_reactor()
        self.path = os.path.expanduser(config.get('settings_path',
                                       '~/printer_data/config/kpm.json'))
        self.p = {k: v[0] for k, v in OPTIONS.items()}
        self.init_cycle()
        self.init_hardware(config)
        self.slot = 0
        self.source = self.warm = self.clean = None
        self.pending = 0.
        self.rev = 0
        if os.path.exists(self.path):
            try:
                with open(self.path) as f:
                    data = json.load(f)
                self.slot = int(data.get('slot',0))%7
                data['settings'] = migrate(data['settings'])
                validate(data['settings'])
                self.p = data['settings']
                self.catalog=data.get('catalog')
                if data.get('fan_map') is not None:
                    self.fan_map=self.validate_fans(data['fan_map'])
                catalog.validate(self.catalog,self.p)
                self.rev = int(data['revision'])
                self.pending = float(data['pending'])
                if not 0 <= self.pending <= 3:
                    raise ValueError('pending')
            except Exception as e:
                raise config.error("KPM settings: %s" % e)
        self.stage = 'Ожидание'
        self.samples = []
        self.busy = False
        self.active = False
        self.offset = 0.
        self.last = ''
        self.eddy = Eddy(self)
        self.g.register_command('KPM_LAB',self.lab.command,desc='KPM Lab')
        self.g.register_output_handler(self.lab.capture)
        if hasattr(self.printer,'add_object'):
            self.printer.add_object('kpm_health',self.lab)
        self.g.register_command('KPM_EDDY', self.eddy.run, desc='Supervised Eddy calibration')
        self.lighting = Lighting(self)
        self.sound=Sound(self)
        from .studio import Studio
        self.studio=Studio(self)
        self.review = pathcheck.Review()
        self.printer.register_event_handler('klippy:disconnect', self.review.stop)
        self.g.register_command('CLEAN_NOZZLE', self.cmd_CLEAN_NOZZLE,
                                desc='KPM nozzle cleaner')
        for name in ('SET','STATUS','START','END','TAP_TEST','PREPARE',
                     'CANCEL_CAPTURE','CANCEL_PARK','DRY_RUN','RESET_RETRACT','CHECK','Z_PREVIEW','SERVICE_RESET','SKIP_SOAK','AIR_TICK'):
            self.g.register_command('KPM_'+name, getattr(self, 'cmd_'+name),
                                    desc='KPM '+name)

    def get_status(self, eventtime):
        return dict(version=self.VERSION,workshop=self.studio.summary() if hasattr(self,'studio') else None,sound=self.sound.status() if hasattr(self,'sound') else None,lab=self.lab.status(),eddy=self.eddy.status() if hasattr(self,'eddy') else {},lighting=self.lighting.status() if hasattr(self,'lighting') else None,machine=self.machine_data(),fan_names=self.fan_names(),fan_map=self.assignments(),catalog=self.catalog,route=self.review.poll(),source=self.source,warm=self.warm,clean=self.clean,settings=(self.configured or self.p).copy(),
                    cycle=dict(self.info),stats=dict(self.book,runs=list(self.book['runs'])),
                    air_active=bool(self.air_state),skip_once=self.skip_once, revision=self.rev, pending=self.pending,
                    stage=self.stage, samples=list(self.samples), busy=self.busy,
                    active=self.active, last=self.last, offset=self.offset)

    def persist(self, p, pending, book=None, fan_map=None):
        data = dict(fan_map=self.fan_map if fan_map is None else fan_map,catalog=book if book is not None else self.catalog,slot=self.slot,settings=self.configured or p, revision=self.rev+1, pending=pending)
        path = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=os.path.dirname(self.path),
                                             delete=False) as f:
                path = f.name
                json.dump(data, f, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(path, self.path)
        finally:
            if path and os.path.exists(path):
                os.unlink(path)
        self.fan_map=data['fan_map']
        self.catalog=data['catalog']
        self.p, self.pending, self.rev = p, pending, data['revision']

    def status(self, name):
        obj = self.printer.lookup_object(name, None)
        if obj is None:
            raise self.g.error('KPM: отсутствует '+name)
        return obj.get_status(self.clock.monotonic())

    def idle(self, calibration=False):
        if self.lab.cooling:
            raise self.g.error('KPM: KPM_LAB ACTION=STOP')
        if not calibration and hasattr(self,'eddy') and self.eddy.running():
            raise self.g.error('KPM: Eddy calibration active')
        if self.busy or self.status('print_stats')['state'] in ('printing','paused'):
            raise self.g.error('KPM: принтер занят')

    def cmd_SET(self, cmd):
        self.idle()
        if cmd.get_int('REV') != self.rev:
            raise cmd.error('KPM: обновите страницу')
        p = self.p.copy()
        book=self.catalog
        mapping=None
        for key, raw in cmd.get_command_parameters().items():
            if key == 'REV':
                continue
            if key=='FANS':
                try:
                    mapping=self.validate_fans(json.loads(bytes.fromhex(raw).decode('utf8')),True)
                except (ValueError,TypeError) as e:
                    raise cmd.error('KPM: '+str(e))
                continue
            if key=='CATALOG':
                try:
                    book=json.loads(bytes.fromhex(raw).decode('utf8'))
                    if not isinstance(book,dict):
                        raise ValueError()
                except (ValueError,TypeError):
                    raise cmd.error('KPM: повреждён каталог')
                continue
            k = key.lower()
            if k not in OPTIONS:
                raise cmd.error('KPM: '+key)
            t = type(OPTIONS[k][0])
            try:
                if t is bool and raw not in ('0','1'):
                    raise ValueError()
                p[k] = raw == '1' if t is bool else t(raw)
            except ValueError:
                raise cmd.error('KPM: '+key)
        try:
            validate(p)
            catalog.validate(book,p)
        except ValueError as e:
            raise cmd.error(str(e))
        self.geometry(p)
        maximum=self.status('configfile')['settings']['extruder']['max_temp']
        if p['end_second']>=maximum or (not p['end_hot'] and p['first']>=maximum):
            raise cmd.error('KPM: температура завершения должна быть ниже max_temp')
        if p['finish'] and any(self.p[k]!=p[k] for k in GEOMETRY):
            raise cmd.error('KPM: отключите очистку после печати перед изменением координат')
        if p['tap']:
            driver(p).check(self,p)
        if any(self.p[k]!=p[k] for k in GEOMETRY):
            self.review.stop()
            self.review.report=pathcheck.blocked('Геометрия изменена · нужен новый файл печати')
        # Also warn when saving inactive hot profiles via KPM_SET.
        if not p['sensor']:
            targets={p['eddy_temp'],p['pla_tap'],p['petg_tap'],p['abs_tap']}
            if book:
                targets.update(r['tap'] for r in book['rows'] if not r['simple'])
            for t in sorted(targets):
                if t>160 and not (p['tap'] and t==p['eddy_temp']):
                    self.check_eddy_heat(dict(p,eddy_temp=t))
        if hasattr(self,'studio'):
            self.studio.backup()
            self.studio.selection={}
        self.persist(p, self.pending, book, mapping)
        if hasattr(self,'studio'):
            self.studio.checkpoint()

    def cmd_RESET_RETRACT(self, cmd):
        self.idle()
        self.persist(self.p, 0.)

    def cmd_STATUS(self, cmd):
        cmd.respond_info(json.dumps(self.get_status(0), ensure_ascii=False))

    def run(self, script):
        when=self.clock.monotonic()
        try:
            self.g.run_script_from_command(script)
        finally:
            self.lab.log(script,when)

    def signal(self,event):
        if hasattr(self,'sound'):
            self.sound.event(event)

    def note(self, s):
        if self.configured is not None:
            self.info.setdefault('steps',[]).append([round(self.clock.monotonic()-self.lab.start_time,2),s])
        self.stage = s
        self.g.respond_info('KPM: '+s)

    def check(self):
        self.geometry(self.p)
        cfg = self.status('configfile')['settings']
        if self.p['sensor']==7:
            self.hook('home')
            self.hook('mesh')
        if self.p['level']==3:
            self.hook('level')
        if self.p['sensor']==0 and not any(k.startswith('probe_eddy_current ') for k in cfg):
            raise self.g.error('KPM: нет штатного Eddy')
        if self.p['tap']:
            driver(self.p).check(self,self.p)

    def cmd_Z_PREVIEW(self, cmd):
        hot = cmd.get_float('EXTRUDER')
        cfg = self.status('configfile')['settings']['extruder']
        if not max(180, cfg['min_extrude_temp']) <= hot < cfg['max_temp']:
            raise cmd.error('KPM: проверьте EXTRUDER')
        studio=getattr(self,'studio',None)
        choice=studio.selection.get('material',0) if studio else 0
        tip=studio.selected() if studio and not self.lab.pinned else None
        plate=self.lab.plate_key(cmd,preview=True)
        if plate:
            cmd.respond_info('KPM: PLATE='+plate)
        detected=cmd.get('MATERIAL','').upper() if hasattr(cmd,'get') else ''
        if self.catalog is not None:
            q,mat=catalog.apply(self.p,dict(self.catalog,mode=choice+1) if choice else self.catalog,hot,detected)
            mm,_=resolve_trim(q,hot)
            mm=self.lab.preview(cmd,q,hot,mm)
            if tip and tip["apply"] and q["tap"]:
                mm=tip["trim"]
            cmd.respond_info('KPM: EXTRUDER=%g °C · %s · Z=%+.3f мм'%(hot,mat or 'Общий',mm))
            return
        if detected not in ('','ABS','PETG','PLA'):
            raise cmd.error('KPM: MATERIAL=PLA, PETG или ABS')
        mat=features.material(dict(self.p,material=choice+1) if choice else self.p,detected)
        q=features.effective(self.p,mat)
        mm,source=resolve_trim(q,hot)
        mm=self.lab.preview(cmd,q,hot,mm)
        if mat and q['tap'] and q[mat.lower()+'_own']:
            source='профиль '+mat
        if self.p['material']==1 and not detected:
            source+=' · без файла, общий профиль'
        if self.lab.p['apply'] or plate:
            source='KPM Lab'
        if tip and tip['apply'] and q['tap']:
            mm,source=tip['trim'],'Studio'
        cmd.respond_info('KPM: EXTRUDER=%g °C · %s · Z=%+.3f мм'%(hot,source,mm))

    def cmd_CHECK(self,cmd):
        self.check()
        if self.p['tap']:
            cmd.respond_info('KPM: ' + ('карта пуста' if self.mesh_is_clear()
                                        else 'карта активна или данные карты некорректны'))
        vals=self.readings_now()
        cmd.respond_info('KPM: Chamber %s, Eddy %s, стол %s °C'%
                         (vals['chamber'],vals['eddy'],vals['bed']))
        mesh=self.status('configfile')['settings']['bed_mesh']
        cmd.respond_info('KPM: mesh_min=%s mesh_max=%s'%
                         (mesh.get('mesh_min'),mesh.get('mesh_max')))
        cmd.respond_info('KPM: локальный Tap · '+('доступен' if self.machine_data().get('local_capable') else 'штатная точка'))
        fans=self.fan_names()
        cmd.respond_info('KPM: '+str(self.assignments()))
        cmd.respond_info('KPM: доступные fan_generic · '+(', '.join(fans) or 'нет'))
        cmd.respond_info('KPM: базовые параметры проверены. Геометрию проверить вручную.')

    def homed(self):
        if not set('xyz') <= set(self.status('toolhead')['homed_axes']):
            raise self.g.error('KPM: нужен G28')

    def timed_heat(self, target, bed=False):
        initial=self.status('heater_bed' if bed else 'extruder').get('temperature')
        start=self.clock.monotonic()
        self.wait(target,bed)
        if isinstance(initial,(int,float)) and math.isfinite(initial) and target-initial>=10:
            key='bed_heat' if bed else 'hot_heat'
            self.info[key]=[round(initial,1),round(self.clock.monotonic()-start,1)]

    def wait(self, target, bed=False):
        name = 'heater_bed' if bed else 'extruder'
        cooling = not bed and self.status(name)['temperature'] > target+3
        self.run(('M140' if bed else 'M104')+' S%.2f' % target)
        if cooling and self.p['fan']:
            self.run('M106 S%d' % round(self.p['fan']*2.55))
        now = self.clock.monotonic()
        deadline = now + (1200 if bed else self.p['timeout'])
        stable = 0
        while True:
            st = self.status(name)
            if self.printer.is_shutdown() or abs(st['target']-target) > .1:
                raise self.g.error('KPM: нагрев прерван')
            if abs(st['temperature']-target) <= 2:
                stable += 1
                if stable >= 4:
                    break
            else:
                stable = 0
            if now > deadline:
                raise self.g.error('KPM: тайм-аут '+name)
            now = self.clock.pause(now+.5)
        if cooling:
            self.run('M107')

    def base(self):
        self.check()
        self.reset_offset()
        self.run('G90\nM107\nBED_MESH_CLEAR')
        if self.p['tap'] and not self.mesh_is_clear():
            raise self.g.error('KPM: после BED_MESH_CLEAR карта не пуста')
        if any(abs(x) > .0001 for x in self.status('gcode_move')['homing_origin'][:3]):
            raise self.g.error('KPM: сбросьте прежний SET_GCODE_OFFSET перед стартом')

    def sd(self,external=False):
        obj = self.printer.lookup_object('virtual_sdcard',None)
        if obj is None or (not external and not obj.is_cmd_from_sd()):
            return {}
        sd = obj.get_status(self.clock.monotonic())
        if not sd.get('file_path') or not obj.current_file:
            return {}
        try:
            if not os.path.samestat(os.stat(sd['file_path']),os.fstat(obj.current_file.fileno())):
                return {}
        except (AttributeError, OSError, ValueError):
            return {}
        return sd

    def start(self, cmd, report, skip):
        cfg = self.status('configfile')['settings']
        hot, bed = cmd.get_float('EXTRUDER'),cmd.get_float('BED')
        e = cfg['extruder']
        if not (max(180, e['min_extrude_temp']) <= hot < e['max_temp']
                and 0 <= bed < cfg['heater_bed']['max_temp']):
            raise cmd.error('KPM: проверьте BED и EXTRUDER')
        self.profile(hot)
        self.base()
        self.active = False
        self.info.update(hot=hot,target=bed)
        self.start_air()
        self.signal('heat')
        self.note('Прогрев стола')
        studio=getattr(self,'studio',None)
        options=studio.p if studio and studio.p['automation'] else {}
        late=options.get('late') and bed and self.p['soak'] and not skip
        self.run('M104 S%d' % (0 if late else self.warm))
        if bed:
            self.timed_heat(bed,True)
        else:
            self.run('M140 S0')
        if not options.get('after'):
            self.soak(bed,skip)
            if studio:
                studio.heated()
            if late:
                self.run('M104 S%d' % self.warm)
        self.signal('warm')
        self.note('Хоуминг и выравнивание')
        self.lab.hook('before_home')
        self.home_and_level()
        if self.p['level']!=2:
            self.signal('level')
        self.lab.hook('after_level')
        if options.get('after'):
            self.soak(bed,skip)
            studio.heated()
            if late:
                self.run('M104 S%d' % self.warm)
        self.lab.stability(bed,skip)
        if self.p['double']:
            mat=self.info.get('material')
            if options.get('boost') and mat and mat!='Общий' and studio.data['material'] not in ('',mat):
                self.info['extra_wipe']=True
            self.prepare(eddy=self.p['tap'] and not self.p['sensor'])
        self.lab.hook('after_wipe')
        self.info.update(self.readings_now())
        self.info['nozzle']=round(self.status('extruder')['temperature'],2)
        if self.p['tap']:
            driver(self.p).zero(self)
            self.signal('tap')
        self.note('Карта стола')
        self.scan_bed()
        self.signal('mesh')
        self.lab.hook("after_mesh")
        self.bucket()
        self.note('Рабочая температура')
        self.timed_heat(hot)
        if self.pending:
            d = self.pending
            self.persist(self.p,0.)
            if self.p['recover']:
                self.run('SAVE_GCODE_STATE NAME=kpm_e\nM83\nG1 E%.4f F120\nM400\n'
                         'RESTORE_GCODE_STATE NAME=kpm_e MOVE=0' % d)
        correction = self.correction(hot, self.g.respond_info)
        mode=self.p['line_mode']
        amount=self.p['line_bucket_e'] if mode==5 else 0
        if mode in range(1,5) and self.p['line_prime'] and self.line_ready(report,correction):
            amount=self.p['line_prime']
        if amount:
            e=self.status('extruder')
            if not e['can_extrude'] or abs(e['temperature']-hot)>5:
                raise self.g.error('KPM: сопло вне допуска температуры продувки')
            if self.p['line_log']:
                self.g.respond_info('KPM: подача в корзину %.2f мм филамента'%amount)
            self.lower(self.p['bz'])
            self.run('SAVE_GCODE_STATE NAME=kpm_bucket')
            try:
                self.run('M83\nG1 E%.4f F120\nM400'%amount)
            finally:
                self.run('RESTORE_GCODE_STATE NAME=kpm_bucket MOVE=0')
            self.info['bucket_e']=amount
            self.book['purged']+=amount
            self.save_book()
            self.lift()
        if self.p['hotwipe']:
            self.wipe(parked=True)
        if correction:
            self.run('SET_GCODE_OFFSET Z=%.7f MOVE=0' % correction)
            self.offset = correction
        self.lab.hook("before_line")
        self.trace_line(report)
        self.run('G90\nG92 E0')
        if studio:
            if studio.job:
                studio.job.update(phase='print',applied=self.offset)
            if (options.get('boost') or options.get('track')) and self.info.get('material')!='Общий':
                studio.data['material']=self.info.get('material','')
                studio.commit()
        self.active = True
        self.note('Готов к печати')
        self.signal('start')

    def end(self, cmd):
        paired = self.active
        self.active = False
        self.run('M400\nM107\nM140 S0')
        h = self.status('toolhead')
        if not paired or not set('xyz') <= set(h['homed_axes']):
            self.note('Нет парного старта или координат · без перемещений')
            return
        parts=self.lab.p['retracts']
        d = sum(v[0] for v in parts) if parts else self.p['retract']
        if d and self.status('extruder')['can_extrude']:
            moves=''.join('G1 E-%.4f F%d\n'%(length,speed*60)+('G4 P%d\n'%delay if delay else '')
                          for length,speed,delay in (parts or [(d,25,0)]))
            self.run('SAVE_GCODE_STATE NAME=kpm_e\nM83\n'+moves+'M400\nRESTORE_GCODE_STATE NAME=kpm_e MOVE=0')
            self.persist(self.p,d)
        zmax = h['axis_maximum'][2]
        move = self.status('gcode_move')
        z = max(h['position'][2],move['gcode_position'][2])
        origin = move['homing_origin']
        target=self.status('extruder')['target']
        first=target if self.p['end_hot'] else self.p['first']
        second=self.p['end_second']
        targets=tuple(t or target for t,*_ in self.lab.p['stages']) or (first,second)
        if not self.p['finish']:
            why='очистка выключена'
        elif getattr(self,'line_conflict',False):
            why='Линия продувки в зоне головы'
        elif not pathcheck.measured(self.p):
            why='нет размеров'
        elif not pathcheck.rear_route(self.p):
            why='станция за пределами сервисной зоны'
        elif not target:
            why='нагрев сопла уже выключен'
        elif not (110<=targets[-1] and all(x>=y for x,y in zip((target,)+targets,targets))) or not target < self.status('configfile')['settings']['extruder']['max_temp']:
            why='проверьте температуры завершения и уставку сопла'
        elif (abs(origin[2]-self.offset)>.0001 or any(origin[:2]) or
              any(abs(move['gcode_position'][i]-h['position'][i])>.001 for i in (0,1))):
            why='смещение координат'
        elif ((self.p['approach'] in (0,3) and not h['axis_minimum'][0]<=self.p['waypoint_x']<=h['axis_maximum'][0])
              or (self.p['approach'] in (1,3) and not h['axis_minimum'][1]<=self.p['waypoint_y']<=h['axis_maximum'][1])):
            why='Промежуточная точка вне хода'
        elif z+5.1>zmax:
            why='нет запаса для подъёма на 5 мм'
        else:
            report=self.review.verify(self.sd())
            why='' if report.get('ok') else report['reason']
            if not why:
                top = report.get('top')
                if not isinstance(top,(int,float)) or not math.isfinite(top) or top<=0:
                    why='неизвестна высота экструзии'
                elif move['gcode_position'][2] < top-0.001:
                    why='текущий Z ниже верха печати'
        park=self.p['park'] and (not self.p['finish'] or self.p['park_skip'] or self.p['park_after'])
        destination_z=z+self.p['park_lift']
        if park:
            parking=self.review.park_report(self.sd())
            blocked=self.park_context(parking,h,move)
            if parking.get('bounds'):
                self.info['park_file']={k:parking[k] for k in ('bounds','last','top','end_z','ok')}
        if park and why:
            self.run('M104 S0')
        lift = min(5.,zmax-z-.1)
        if lift > 0:
            self.run('G91\nG1 Z%.4f F300\nG90\nM400' % lift)
        self.reset_offset(end_print=True)
        self.run('BED_MESH_CLEAR')
        if not why:
            # Re-read commanded toolhead Z after lift, offset removal and clearing mesh.
            actual=self.status('toolhead')['position'][2]
            if not math.isfinite(actual) or actual < top+3.0:
                why='не подтверждён зазор над деталью'
        cleaned=not why and lift >= 4.99
        if cleaned:
            old=self.p
            try:
                self.p=dict(old,**getattr(getattr(self,'studio',None),'wipe_recipe',{}))
                self.prepare(ending=targets)
            finally:
                self.p=old
            self.note('Очистка завершена')
        else:
            self.note('Очистка пропущена · '+why)
        if park and (self.p['park_after'] if cleaned else (not self.p['finish'] or self.p['park_skip'])):
            self.run('TURN_OFF_HEATERS')
            if blocked:
                self.park_skip(blocked)
            else:
                self.park_high(parking,destination_z)

    def execute(self, fn, final=False):
        if self.busy:
            raise self.g.error('KPM занят')
        self.busy = True
        paired_end = final and self.active
        self.ending = final
        self.last = ''
        try:
            fn()
        except Exception as exc:
            final = True
            self.active = False
            self.last = str(exc)
            self.stage = 'Ошибка'
            self.signal('error')
            logging.exception('KPM')
            raise
        finally:
            self.busy = False
            self.ending = False
            if final:
                try:
                    self.printer.lookup_object('heaters').turn_off_all_heaters()
                finally:
                    if not self.printer.is_shutdown():
                        try:
                            self.run('M107')
                        finally:
                            self.reset_offset(end_print=paired_end)

    def cmd_START(self,cmd):
        self.lab.stop_cooling()
        if hasattr(self,'eddy') and self.eddy.running():
            raise cmd.error('KPM: Eddy calibration active')
        self.signal('prep')
        if self.busy:
            raise cmd.error('KPM busy')
        try:
            self.execute(lambda:self.run_start(cmd))
        except Exception as exc:
            if hasattr(self,'studio'):
                self.studio.finish('error',exc)
            raise

    def cmd_END(self,cmd):
        paired=self.active
        try:
            self.execute(lambda:self.end(cmd),True)
            self.after_air()
            self.lab.after(paired)
            if hasattr(self,'studio') and self.studio.job:
                self.studio.job['phase']='end'
                if self.status('print_stats')['state'] not in ('printing','paused'):
                    self.studio.finish('ended')
            if paired and hasattr(self,'sound') and self.status('print_stats')['state']=='standby':
                self.signal('done')
        except Exception as exc:
            if hasattr(self,'studio'):
                self.studio.finish('error',exc)
            self.stop_air()
            raise

    def manual(self,mode,cmd):
        self.idle()
        def work():
            self.homed()
            self.base()
            hot = cmd.get_float('EXTRUDER',None)
            if hot is None:
                self.source = self.clean = self.warm = None
            else:
                if not 180 <= hot < self.status('configfile')['settings']['extruder']['max_temp']:
                    raise cmd.error('Проверьте EXTRUDER')
                self.profile(hot)
            if mode == 'tap':
                self.check_tap()
                if not self.levelled():
                    raise self.g.error('KPM: сначала выравнивание')
            self.prepare(eddy=mode=='tap')
            if mode == 'tap':
                self.tap(True)
            self.note('Проверка завершена')
        self.execute(work,True)

    def cmd_PREPARE(self,cmd):
        self.manual('clean',cmd)

    def cmd_DRY_RUN(self,cmd):
        self.idle()
        self.busy = True
        self.ending = False
        try:
            self.wipe(contact=False,speed=20)
            self.note('Сухой проход завершён')
        finally:
            self.busy = False
            self.ending = False

    def cmd_TAP_TEST(self,cmd):
        self.lab.allow_contact()
        self.manual('tap',cmd)


