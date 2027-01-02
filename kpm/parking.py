"""Optional high parking. Never homes or lowers Z."""
import math
import logging
from . import geometry


def destination(p,lo,hi,bounds):
    mode=p['park_mode']
    if mode==0:
        return p['bx'],p['by']
    if mode==3:
        return p['park_x'],p['park_y']
    gap=p['park_edge']
    left,front=lo[0]+gap,lo[1]+gap
    right,back=hi[0]-gap,hi[1]-gap
    if left>right or front>back:
        return None
    if mode<3:
        return (left if mode==1 else right),back
    a,b,c,d=bounds
    def distance(pt):
        x,y=pt
        return math.hypot(max(a-x,x-c,0),max(b-y,y-d,0))
    return max([(left,back),(right,back),(left,front),(right,front)],key=distance)


class Parking:
    def park_skip(self,reason):
        self.info['parking']=dict(ok=False,reason=reason)
        self.note('Парковка пропущена · '+reason)

    def park_high(self,report,requested):
        p=self.p
        top=report.get('top')
        if not top or not report.get('bounds'):
            return self.park_skip(report.get('reason','нет подтверждённого файла'))
        h=self.status('toolhead')
        lo,hi=h['axis_minimum'],h['axis_maximum']
        dest=destination(p,lo,hi,report['bounds'])
        if not dest:
            return self.park_skip('слишком большой отступ')
        legs=geometry.route(p,*dest)
        if any(not lo[i]<=round(x,3)<=hi[i] for leg in legs for i,x in enumerate(leg) if x is not None):
            return self.park_skip('маршрут вне хода осей')
        if p['park_mode']==0 and not geometry.rear_route(p):
            return self.park_skip('станция не вынесена за край')
        def ready():
            th=self.status('toolhead')
            m=self.status('gcode_move')
            return (set('xyz')<=set(th['homed_axes']) and not self.printer.is_shutdown()
                    and self.mesh_is_clear() and all(abs(v)<1e-6 for v in m['homing_origin'][:3])
                    and all(abs(m['gcode_position'][i]-th['position'][i])<=.001 for i in range(3)))
        if not ready():
            return self.park_skip('не подтверждены координаты XYZ')
        z=max(h['position'][2],requested,p['park_min'],p['clearance'])
        if not math.isfinite(z) or z>hi[2]-.1 or z<top+3:
            return self.park_skip('недостаточно хода Z')
        if z>h['position'][2]+.00001:
            self.run('G90\nG1 Z%.5f F300\nM400'%z)
        actual=self.status('toolhead')['position'][2]
        if not ready() or not (max(top+3,z-.001)<=actual<=hi[2]):
            return self.park_skip('не подтверждён подъём')
        self.run('G90')
        for leg in legs:
            words=['%s%.3f'%(axis,v) for axis,v in zip('XY',leg) if v is not None]
            self.run('G1 '+' '.join(words)+' F%d\nM400'%(p['park_speed']*60))
        self.info['parking']=dict(ok=True,xy=list(dest),z=actual)
        self.note('Парковка · X%.2f Y%.2f Z%.2f'%(*dest,actual))

    def park_context(self,report,h,m,cancel=False):
        top=report.get('top')
        if not isinstance(top,(int,float)) or not math.isfinite(top) or top<=0:
            return report.get('reason','нет высоты печати')
        origin=m['homing_origin']
        if (any(origin[:2]) or abs(origin[2]-self.offset)>.0001 or
                any(abs(m['gcode_position'][i]-h['position'][i])>.001 for i in (0,1))):
            return 'смещение координат'
        z=m['gcode_position'][2]
        if not math.isfinite(z) or z<top-(1 if cancel else .001):
            return 'Z ниже верха печати'
        if not cancel and abs(z-report['end_z'])>.01:
            return 'фактический Z отличается от файла'
        return ''

    def cmd_CANCEL_CAPTURE(self,cmd):
        # Called immediately before CANCEL_PRINT_BASE. No motion from this command.
        self.cancel_capture=None
        if not (self.active and not self.busy and self.p['park'] and self.p['park_cancel']):
            return
        try:
            if (self.status('print_stats')['state']!='printing' or
                    self.status('pause_resume').get('is_paused')):
                return
            report=self.review.park_report(self.sd(external=True),cancel=True)
            if report.get('top'):
                self.cancel_capture=(self.clock.monotonic(),report,self.rev)
        except Exception:
            logging.exception('KPM cancel capture')

    def cmd_CANCEL_PARK(self,cmd):
        token=getattr(self,'cancel_capture',None)
        self.cancel_capture=None
        if self.busy or not self.active or self.status('print_stats')['state']!='cancelled':
            return
        self.active=False
        self.run('TURN_OFF_HEATERS\nM107\nM400')
        try:
            if not self.p['park'] or not self.p['park_cancel']:
                return
            if (not token or token[2]!=self.rev or self.clock.monotonic()-token[0]>10
                    or self.status('virtual_sdcard')['is_active']):
                return self.park_skip('отмена без подтверждённого файла')
            h=self.status('toolhead')
            m=self.status('gcode_move')
            reason=self.park_context(token[1],h,m,True)
            if reason:
                return self.park_skip(reason)
            self.reset_offset(end_print=True)
            self.run('BED_MESH_CLEAR')
            self.park_high(token[1],max(h['position'][2],m['gcode_position'][2])+self.p['park_lift'])
        finally:
            self.reset_offset(end_print=True)
