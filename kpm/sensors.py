"""Sensor-specific commands. Native drivers own their contact result and Z origin."""
import math


class Generic:
    home = 'G28'
    rehome = 'G28 Z'
    mesh = 'BED_MESH_CALIBRATE'
    level_args = ''


class Eddy(Generic):
    def __init__(self,p):
        self.mesh = 'BED_MESH_CALIBRATE METHOD='+('rapid_scan' if p['rapid'] else 'scan')

    def check(self,m,p):
        m.check_tap(p)

    def zero(self,m):
        z=m.tap()
        m.tap_record(z)
        m.set_contact_zero(z)


class Native(Generic):
    def check(self,m,p):
        cfg=m.status('configfile')['settings']
        ref=(p['ref_x'],p['ref_y'])
        if (self.section not in cfg or self.required not in m.g.get_status(m.clock.monotonic())['commands']
                or any(k.lower() in ('gcode_macro g28','homing_override','scanner') for k in cfg)):
            raise m.g.error('KPM: нужен штатный модуль '+self.section+' без переопределения G28')
        if tuple(cfg.get('bed_mesh',{}).get('zero_reference_position') or [])!=ref:
            raise m.g.error('KPM: проверьте zero_reference_position %g, %g'%ref)
        if not (p['bed_x']<=ref[0]<=p['bed_x']+p['bed_w'] and
                p['bed_y']<=ref[1]<=p['bed_y']+p['bed_d']):
            raise m.g.error('KPM: точка касания вне стола')
        if p['second']>160:
            raise m.g.error('KPM: выше 160 °C только для Eddy Tap')
        self.check_driver(m,cfg,p,ref)

    def zero(self,m):
        self.check(m,m.p)
        m.samples=[]
        m.note(self.title)
        m.lift()
        m.run('M400')
        def verify():
            m.homed()
            if not m.levelled() or not m.mesh_is_clear():
                raise m.g.error('KPM: проверьте выравнивание и сброс карты')
            if not all(math.isfinite(x) and abs(x)<.0001 for x in
                       m.status('gcode_move')['homing_origin'][:3]):
                raise m.g.error('KPM: обнаружено дополнительное смещение XYZ')
        verify()
        t=m.status('extruder')
        if not (abs(t['temperature']-m.p['second'])<=2 and
                abs(t['target']-m.p['second'])<.1 and t['temperature']<self.limit):
            raise m.g.error('KPM: проверьте температуру касания')
        m.run(self.contact+'\nM400\nG90')
        verify()
        m.info.update(contact=self.title,tap_xy=[m.p['ref_x'],m.p['ref_y']])


class Cartographer(Native):
    section='cartographer'
    title='Cartographer Touch'
    required='CARTOGRAPHER_TOUCH_HOME'
    contact='CARTOGRAPHER_TOUCH_HOME EXPERIMENTAL_RANDOM_RADIUS=0'
    limit=150.

    def check_driver(self,m,cfg,p,ref):
        if not cfg['cartographer'].get('register_as_probe',True):
            raise m.g.error('KPM: требуется Cartographer в качестве основного датчика')
        if p['second']>147:
            raise m.g.error('KPM: Cartographer Touch · задайте до 147 °C в том числе в профиле материала')


class Beacon(Native):
    section='beacon'
    title='Beacon Contact'
    required='BEACON_AUTO_CALIBRATE'
    rehome='G28 Z METHOD=PROXIMITY CALIBRATE=0'
    home='G28 X Y\n'+rehome
    level_args=' PROBE_METHOD=proximity'
    contact='G28 Z METHOD=CONTACT CALIBRATE=0'
    mesh='BED_MESH_CALIBRATE METHOD=beacon PROBE_METHOD=proximity'

    def check_driver(self,m,cfg,p,ref):
        b=cfg['beacon']
        if tuple(b.get('home_xy_position') or [])!=ref:
            raise m.g.error('KPM: [beacon] home_xy_position должен совпадать с zero_reference_position')
        self.limit=float(b.get('contact_max_hotend_temperature',180))
        if not p['second']+2<self.limit:
            raise m.g.error('KPM: превышен предел температуры Beacon Contact')


def driver(p):
    if p['sensor']==0:
        return Eddy(p)
    if p['tap']:
        if p['sensor']==1:
            return Cartographer()
        if p['sensor']==2:
            return Beacon()
        raise ValueError('KPM: unsupported contact sensor')
    return Generic()
