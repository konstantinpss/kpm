import math
import statistics


class Probing:
    def check_eddy_heat(self,p):
        target=p['eddy_temp']
        maximum=self.status('configfile')['settings']['extruder']['max_temp']
        if not 110<=target<=260 or target>=maximum:
            raise self.g.error('KPM: температура Eddy Tap вне допустимого диапазона хотэнда')
        if target>180:
            self.g.respond_info('KPM: ВНИМАНИЕ! Eddy Tap %d °C. Риск повреждения PEI, подтекания и ошибки Z.'%target)

    def check_tap(self,p=None):
        p=p or self.p
        if p['sensor']!=0:
            raise self.g.error('KPM: для этой команды нужен Eddy')
        self.check_eddy_heat(p)
        refxy=(p['ref_x'],p['ref_y'])
        if not (p['bed_x']<=refxy[0]<=p['bed_x']+p['bed_w'] and
                p['bed_y']<=refxy[1]<=p['bed_y']+p['bed_d']):
            raise self.g.error('KPM: точка Tap вне стола')
        cfg = self.status('configfile')['settings']
        if not cfg.get('force_move',{}).get('enable_force_move',False):
            raise self.g.error('KPM: для нуля Tap требуется [force_move] enable_force_move: True')
        ref = cfg.get('bed_mesh',{}).get('zero_reference_position')
        if not ref or tuple(ref) != refxy:
            raise self.g.error('KPM: проверьте zero_reference_position %g, %g'%refxy)
        if cfg['stepper_z']['position_min'] >= 0 or not any(
                k.startswith('probe_eddy_current ') and v.get('tap_threshold',0)
                for k,v in cfg.items()):
            raise self.g.error('KPM: проверьте position_min и калибровку tap_threshold')

    def contact_point(self):
        return getattr(self,'local_ref',None) or (self.p['ref_x'],self.p['ref_y'])

    def tap(self, test=False):
        self.check_tap()
        tx,ty=self.contact_point()
        target=self.p['eddy_temp']
        for attempt in range(self.p['retries']+1):
            self.note('Eddy Tap · серия %d' % (attempt+1))
            self.lift()
            self.run('G1 X%g Y%g F6000\nM400'%(tx,ty))
            self.samples = []
            self.tap_positions = []
            for i in range(3):
                heater=self.status('extruder')
                if not (abs(heater['temperature']-target)<=3 and abs(heater['target']-target)<.1):
                    raise self.g.error('KPM: температура Tap вне допуска')
                self.run('G1 Z5 F300\nM400\nPROBE METHOD=tap SAMPLES=1\nM400')
                pos = self.status('probe').get('last_probe_position')
                if pos is None or not all(math.isfinite(x) for x in pos[:3]) or (
                        abs(pos[0]-tx) > .1 or abs(pos[1]-ty) > .1 or abs(pos[2]) > .5):
                    raise self.g.error('KPM: проверьте результат Tap и базовый Z')
                self.tap_positions.append(tuple(pos[:2]))
                self.samples.append(pos[2])
                self.run('G1 Z5 F300\nM400')
            spread = max(self.samples)-min(self.samples)
            z = statistics.median(self.samples)
            self.g.respond_info('KPM: Z=%.5f range=%.5f' % (z,spread))
            if spread <= self.p['tolerance']:
                return z
            if test or attempt == self.p['retries']:
                raise self.g.error('KPM: разброс Tap выше допуска')
            self.signal('retry')
            self.prepare(eddy=True)

    def mesh_is_clear(self):
        # Klipper bed_mesh.update_status() uses [[]] when no mesh is loaded.
        # Do not accept missing data, arbitrary empty rows or a flat zero mesh.
        state = self.status('bed_mesh')
        empty = ([], [[]])
        if 'mesh_matrix' not in state:
            raise self.g.error('KPM: Klipper не вернул bed_mesh.mesh_matrix')
        return (state['mesh_matrix'] in empty and
                ('probed_matrix' not in state or state['probed_matrix'] in empty))

    def set_contact_zero(self, contact):
        # Last Tap has already lifted the nozzle; the head is NOT at contact.
        self.run('M400')
        self.homed()
        th = self.status('toolhead')
        xyz = th['position'][:3]
        move = self.status('gcode_move')
        if (len(self.samples) != 3 or not math.isfinite(contact)
                or abs(contact) > .5 or any(not math.isfinite(v) for v in self.samples)
                or contact != statistics.median(self.samples)):
            raise self.g.error('KPM: требуются три корректных касания и их медиана')
        if max(self.samples)-min(self.samples) > self.p['tolerance']:
            raise self.g.error('KPM: превышен допуск Tap перед установкой Z0')
        if not self.levelled():
            raise self.g.error('KPM: перед установкой Z0 отсутствует подтверждение QGL или Z Tilt')
        if not self.mesh_is_clear():
            raise self.g.error('KPM: перед установкой Z0 карта активна или данные карты некорректны')
        if any(not math.isfinite(v) or abs(v) > .0001
               for v in move['homing_origin'][:3]):
            raise self.g.error('KPM: перед установкой Z0 обнаружено смещение XYZ %s' %
                               (move['homing_origin'][:3],))
        local = getattr(self,'local_ref',None)
        expected = (*self.contact_point(),5.)
        # After probing, Klipper reconstructs XY from stepper positions.
        # Only the planned local XY may differ from the actual contact.
        for i,axis in enumerate('XYZ'):
            actual,gcode = xyz[i],move['gcode_position'][i]
            limit = .010 if local and i<2 else .001
            if (not all(math.isfinite(v) for v in (actual,gcode,expected[i]))
                    or abs(actual-expected[i])>limit or abs(actual-gcode)>.001):
                raise self.g.error('KPM: Tap %s expected=%.6f toolhead=%.6f gcode=%.6f target_limit=%.3f gcode_limit=0.001' %
                                   (axis,expected[i],actual,gcode,limit))
        if local:
            positions=getattr(self,'tap_positions',[])
            if len(positions)!=3:
                raise self.g.error('KPM: нет трёх координат локального Tap')
            for pos in positions:
                for i,axis in enumerate('XY'):
                    if not math.isfinite(pos[i]) or abs(pos[i]-xyz[i])>.001:
                        raise self.g.error('KPM: Tap %s contact=%.6f toolhead=%.6f limit=0.001' %
                                           (axis,pos[i],xyz[i]))
            point=tuple(xyz[:2])
            if not self.area or not all(self.area[i]<=v<=self.area[i+2] for i,v in enumerate(point)):
                raise self.g.error('KPM: точка Tap вне адаптивной карты')
            self.local_ref=point
            self.info['tap_actual_xy']=list(point)
            self.g.respond_info('KPM: Tap XY actual %.6f, %.6f'%point)
        new_z = xyz[2]-contact
        if not th['axis_minimum'][2] < new_z < th['axis_maximum'][2]:
            raise self.g.error('KPM: расчётный Z вне хода')
        self.run('SET_KINEMATIC_POSITION Z=%.7f SET_HOMED=Z' % new_z)
        self.homed()
        move = self.status('gcode_move')
        for pos in (self.status('toolhead')['position'],move['gcode_position']):
            for actual, expected in zip(pos,(xyz[0],xyz[1],new_z)):
                if not math.isfinite(actual) or abs(actual-expected)>.001:
                    raise self.g.error('KPM: ошибка привязки Z, повторите G28')
        if any(abs(v)>.0001 for v in move['homing_origin'][:3]):
            raise self.g.error('KPM: неожиданное смещение после Tap, повторите G28')
        self.g.respond_info('KPM: Tap %.6f -> Z0, текущий Z %.6f' % (contact,new_z))

    def reset_offset(self, *, end_print=False):
        if end_print:
            # Clear live babystepping too. Decimal zero also works with Eddy
            # wrappers that rewrite the literal Z=0 as a relative adjustment.
            z=self.status('gcode_move')['homing_origin'][2]
            if z != 0:
                self.run('SET_GCODE_OFFSET Z=0.0000000 MOVE=0')
                z=self.status('gcode_move')['homing_origin'][2]
                if not math.isfinite(z) or abs(z)>1e-7:
                    raise self.g.error('KPM: не удалось сбросить временное смещение Z')
            self.offset=0.
            return
        if self.offset:
            if abs(self.status('gcode_move')['homing_origin'][2]) > 1e-7:
                self.run('SET_GCODE_OFFSET Z_ADJUST=%.7f MOVE=0' % -self.offset)
            self.offset = 0.

