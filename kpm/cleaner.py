from . import geometry as geo
import math
from .patterns import brush_path
from .settings import temperatures, second_wipe


class Cleaner:
    def geometry(self, p):
        th = self.status('toolhead')
        rules=[['bx','left','right'],['by','front','back'],['bz','wz','clearance','station_z']]
        rules[int(p['side']>=2)]+=['bmin','bmax']
        if p['approach'] in (0,3):
            rules[0].append('waypoint_x')
        if p['approach'] in (1,3):
            rules[1].append('waypoint_y')
        if p['park']:
            rules[2].append('park_min')
            if p['park_mode']==3:
                rules[0].append('park_x')
                rules[1].append('park_y')
            if p['park_mode']==0 and not geo.rear_route(p):
                raise self.g.error('KPM: парковка над корзиной требует вынесенной станции')
        if p['tap']:
            rules[0].append('ref_x')
            rules[1].append('ref_y')
        for axis,keys in enumerate(rules):
            lo,hi=th['axis_minimum'][axis],th['axis_maximum'][axis]
            for k in keys:
                if not lo<=p[k]<=hi:
                    raise self.g.error('KPM: %s вне хода оси %s (%s…%s)'%(k,'XYZ'[axis],lo,hi))
        if not geo.dimensions(p):
            raise self.g.error('KPM: проверьте границы станции')
        if p['finish'] and not geo.rear_route(p):
            raise self.g.error('KPM: станция должна быть за выбранным краем')

    def lift(self):
        self.homed()
        self.geometry(self.p)
        m = self.status('gcode_move')
        if any(abs(x) > .0001 for x in m['homing_origin'][:3]):
            raise self.g.error('KPM: перед очисткой сбросьте смещения XYZ')
        th = self.status('toolhead')
        if any(abs(m['gcode_position'][i]-th['position'][i])>.001 for i in (0,1)):
            raise self.g.error('KPM: смещение XY')
        z = max(self.p['clearance'], m['gcode_position'][2])
        self.run('G90\nG1 Z%.4f F300' % z)

    def xy(self,x,y,speed=50):
        self.run('G1 X%.3f Y%.3f F%d' % (x,y,speed*60))

    def bucket(self, local=False, x=None, y=None):
        self.lift()
        x = self.p['bx'] if x is None else x
        y=self.p['by'] if y is None else y
        if local:
            # Already at the end of the brush; stay inside the checked zone.
            self.xy(x, y)
            self.run('M400')
            return
        self.run('M400')
        for a,b in geo.route(self.p,x,y):
            coords=[]
            for key,v in zip('XY',(a,b)):
                if v is not None:
                    coords.append(key+('0' if key=='X' and v==0 else '%.3f'%v))
            self.run('G1 '+' '.join(coords)+' F3000\nM400')

    def lower(self,z):
        self.run('G1 Z%.3f F300\nG1 Z%.3f F60' % (z+2,z))

    def wipe(self, contact=True, test=None, cycles=None, speed=None,
             purge=False, retract=0., parked=False):
        p = self.p
        testing = test is not None
        if testing and not max(p['bz'],p['wz']) <= test <= p['clearance']-2:
            raise self.g.error('KPM: неверная TEST_Z')
        count = p['cycles'] if cycles is None else cycles
        rate = 5 if testing else (speed if speed is not None else p['speed'])
        if not (1 <= count <= 8 and 5 <= rate <= 80 and 0 <= retract <= 5):
            raise self.g.error('KPM: CYCLES=1…8, SPEED=5…80, RETRACT=0…5')
        vertical=p['side']>=2
        q=dict(p,left=p['front'],right=p['back'],front=p['left'],back=p['right']) if vertical else p
        points = brush_path(q,count)
        if p['alternate']:
            n=self.book['brush']
            y0=q['front']+(n%3)*(q['back']-q['front'])/4
            points=[(x,y0+(y-q['front'])/2) for x,y in points]
            if n%2:
                points.reverse()
        if vertical:
            points=[(y,x) for x,y in points]
        if purge or retract:
            e = self.status('extruder')
            if not (e['can_extrude'] and min(e['target'],e['temperature']) >= 180
                    and abs(e['temperature']-e['target']) <= 5):
                raise self.g.error('KPM: нужна стабильная рабочая температура')
        if contact and not testing:
            self.signal('wipe')
        self.run('SAVE_GCODE_STATE NAME=kpm_brush')
        try:
            if not parked:
                x,y = p['bx'],p['by']
                if purge:
                    slot = (0,4,1,5,2,6,3)[self.slot]
                    pos = p['bmin'] + slot*(p['bmax']-p['bmin'])/6
                    if vertical:
                        y=pos
                    else:
                        x=pos
                self.bucket(x=x,y=y)
                if purge or retract:
                    self.lower(p['bz'])
                    self.run('M83')
                    if purge:
                        self.run('G1 E12 F120')
                    if retract:
                        self.run('G1 E-%.4f F1500' % retract)
                    self.run('G4 P200\nM400')
                    self.lift()
            transfer=contact and not testing and p['station_z']<p['clearance']
            if transfer:
                self.run('G1 Z%.3f F300\nG1 Z%.3f F60' %
                         (min(p['clearance'],p['station_z']+2),p['station_z']))
                self.run('M400')
                self.xy(*points[0],min(rate,20))
                self.run('M400')
                self.run('G1 Z%.3f F60' % p['wz'])
            else:
                self.xy(*points[0])
                if contact or testing:
                    self.lower(test if testing else p['wz'])
            for x,y in points[1:]:
                self.xy(x,y,rate)
            if contact or testing:
                self.run('G1 Z%.3f F300' % p['clearance'])
            self.run('M400')
            if contact and not testing:
                if hasattr(self,'studio'):
                    self.studio.wipe(n%3 if p['alternate'] else None)
                self.book['brush']+=1
                self.book['mm']+=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
                if purge:
                    self.book['purged']+=12
                self.save_book()
            if purge:
                self.slot = (self.slot+1)%7
                self.persist(p,self.pending)
        finally:
            if not self.printer.is_shutdown():
                self.run('RESTORE_GCODE_STATE NAME=kpm_brush MOVE=0')

    def cmd_CLEAN_NOZZLE(self, cmd):
        self.idle()
        args = cmd.get_command_parameters()
        if set(args)-{'PURGE','WIPE','CYCLES','SPEED','RETRACT','TEST_Z'}:
            raise cmd.error('CLEAN_NOZZLE: неизвестный параметр')
        purge = cmd.get_int('PURGE',0,minval=0,maxval=1)
        contact = cmd.get_int('WIPE',purge,minval=0,maxval=1)
        test = cmd.get_float('TEST_Z',None)
        r = cmd.get_float('RETRACT',5. if purge else 0.)
        if ((purge or r) and not contact) or (test is not None and contact):
            raise cmd.error('KPM: несовместимые WIPE, PURGE, TEST_Z, RETRACT')
        self.wipe(contact,test,cmd.get_int('CYCLES',self.p['cycles']),
                  cmd.get_int('SPEED',self.p['speed'] if contact else 20),purge,r)

    def profile(self, hot):
        self.source = hot
        self.warm, self.clean = temperatures(self.p,hot)
        self.g.respond_info('KPM: G-code %.1f C, preheat %d C, wipe %d C, Tap %d C'
                            % (hot,self.warm,self.clean,self.p['eddy_temp'] if self.p['tap'] and not self.p['sensor'] else self.p['second']))

    def prepare(self, ending=None, eddy=False):
        if ending:
            second=ending[-1]
        else:
            first = 180 if self.clean is None else self.clean
            second=second_wipe(self.p,self.source if self.clean is not None else None)
        for i,t in enumerate(ending or (first, second)):
            self.bucket(local=i>0)
            if ending:
                self.run('G1 Z%.3f F300\nM400' % self.p['clearance'])
                if not self.status('extruder')['target'] >= t:
                    raise self.g.error('KPM: уставка сопла снижена во время завершения')
            self.note('Очистка · %s °C' % t)
            self.wait(t)
            if ending and self.lab.p['stages']:
                _,pattern,speed,cycles=self.lab.p['stages'][i]
                old=self.p
                try:
                    self.p=dict(old,pattern=pattern)
                    self.wipe(parked=True,speed=speed,cycles=cycles)
                finally:
                    self.p=old
            else:
                self.wipe(parked=True)
                if not ending and not i and getattr(self,'info',{}).get('extra_wipe') is True:
                    self.info['extra_wipe']='done'
                    self.bucket(local=True)
                    self.wipe(parked=True)
        target=self.p['eddy_temp'] if eddy else self.p['second']
        if not ending and second!=target:
            self.bucket(local=True)
            self.note('Температура Eddy Tap' if target>second else 'Охлаждение перед измерением Z')
            self.wait(target)

