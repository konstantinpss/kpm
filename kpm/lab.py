"""Optional, supervised printer diagnostics and cycle extensions."""
import json, math, os, re, statistics, tempfile, time


SLOTS=('before_home','after_level','after_wipe','after_mesh','before_line')
DEFAULT=dict(plates=[],plate='',hooks={},stages=[],retracts=[],curve=[],apply=False,
             stable=False,rate_limit=1.,window=300,limit=.005,timeout=30,dense=False,verify=False,
             alert=.08,cool=False,bed=45,hot=45,post=0,exhaust=0,shutdown=False)


def check(valid,msg):
    if not valid:
        raise ValueError(msg)


def number(x,lo,hi,integer=False):
    check(type(x) in ((int,) if integer else (int,float)) and lo<=x<=hi,'Range %s … %s'%(lo,hi))


def validate(p):
    if isinstance(p,dict):
        p.setdefault('rate_limit',0.)  # Preserve the range-only gate on older installations.
    check(isinstance(p,dict) and p.keys()==DEFAULT.keys(),'Lab settings')
    for k in ('apply','stable','dense','verify','cool','shutdown'):
        check(type(p[k]) is bool,k)
    for k,a,b in [('window',30,900),('timeout',2,90),('hot',30,65),('bed',25,70),
                  ('post',0,120),('exhaust',0,100)]:
        number(p[k],a,b,True)
    number(p['rate_limit'],0,100)
    number(p['limit'],.002,.1)
    number(p['alert'],.01,1)
    check(p['window']+15<p['timeout']*60,'Window / timeout')
    check(not p['shutdown'] or p['cool'],'Cooling required')
    check(not p['exhaust'] or p['post'],'Set exhaust time')
    for k,n in [('plates',12),('stages',5),('retracts',5),('curve',12)]:
        check(isinstance(p[k],list) and len(p[k])<=n,k)
    ids={''}
    for plate in p['plates']:
        check(isinstance(plate,dict) and set(plate)=={'id','name','trim','tap','temp','max'},'Plate')
        key=plate['id']
        check(isinstance(key,str) and re.fullmatch('[A-Z][A-Z0-9_]{0,15}',key) and key not in ids,'Plate ID')
        ids.add(key)
        check(isinstance(plate['name'],str) and 0<len(plate['name'].strip())<=40 and plate['name'].isprintable(),'Name')
        check(type(plate['tap']) is bool,'Tap')
        number(plate['trim'],-.15,.15)
        number(plate['temp'],110,260,True)
        number(plate['max'],0,180,True)
    check(p['plate'] in ids,'Choose a plate')
    last=501
    for i,(t,mode,speed,cycles) in enumerate(p['stages']):
        if t!=0 or i:
            number(t,110,last,True)
            last=t
        else:
            number(t,0,0,True)
        number(mode,0,3,True)
        number(speed,5,80,True)
        number(cycles,1,8,True)
    for d,speed,delay in p['retracts']:
        number(d,.01,3)
        number(speed,1,35,True)
        number(delay,0,2000,True)
    check(sum(v[0] for v in p['retracts'])<=3,'Total retract > 3 mm')
    check(type(p['hooks']) is dict and set(p['hooks'])<=set(SLOTS),'Hook slot')
    for h in p['hooks'].values():
        check(isinstance(h,str) and re.fullmatch('KPM_HOOK_[A-Z0-9_]{1,48}',h),'KPM_HOOK_*')
    prev=99
    for t,z in p['curve']:
        number(t,110,260,True)
        number(z,-.3,.3)
        check(t>prev,'Sort temperatures')
        prev=t
    check(not p['apply'] or len(p['curve'])>=2,'Two samples required')
    return p


def interpolate(curve,t):
    for (a,x),(b,y) in zip(curve,curve[1:]):
        if a<=t<=b:
            return x+(y-x)*(t-a)/(b-a)
    raise ValueError('Temperature outside measured interval')


def save(path,data):
    name=None
    try:
        with tempfile.NamedTemporaryFile('w',dir=os.path.dirname(path),delete=False) as f:
            name=f.name
            json.dump(data,f,allow_nan=False)
        os.replace(name,path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def spot(grid):
    marks=[]
    for y,row in enumerate(grid):
        for x,z in enumerate(row):
            neighbors=[v for j,line in enumerate(grid[max(0,y-1):y+2],max(0,y-1))
                       for i,v in enumerate(line[max(0,x-1):x+2],max(0,x-1)) if (i,j)!=(x,y)]
            marks.append((abs(z-statistics.median(neighbors)),x,y))
    return max(marks)


def value_at(mesh,x,y):
    a,b,c,d=mesh['bounds']
    if not a<=x<=c or not b<=y<=d:
        return None
    grid=mesh['grid']
    u=(x-a)*(len(grid[0])-1)/(c-a)
    v=(y-b)*(len(grid)-1)/(d-b)
    i,j=min(int(u),len(grid[0])-2),min(int(v),len(grid)-2)
    def row(k):
        return grid[k][i]*(1-u+i)+grid[k][i+1]*(u-i)
    return row(j)*(1-v+j)+row(j+1)*(v-j)


def drift_window(points,settings):
    # Include the last reading at or before the window boundary.
    cutoff=points[-1][0]-settings['window']
    while len(points)>1 and points[1][0]<=cutoff:
        points.pop(0)
    times,z=zip(*points)
    center=sum(times)/len(times)
    denom=sum((t-center)**2 for t in times)
    rate=None
    if len(points)>=3 and denom>0:
        rate=60000*sum((t-center)*(v-z[0]) for t,v in points)/denom
    span=max(z)-min(z)
    if times[0]>cutoff or rate is None:
        reason='window'
    elif span>settings['limit']+1e-12:
        reason='span'
    elif settings['rate_limit'] and abs(rate)>settings['rate_limit']+1e-9:
        reason='rate'
    else:
        reason='ready'
    return span,rate,reason


def drift_eta(points,settings,interval,remaining):
    # Conditional forecast only. Synthetic readings never enter the real gate.
    future=points.copy()
    now,z=points[-1]
    for i in range(1,math.ceil(settings['window']/interval)+3):
        wait=i*interval
        if wait>=remaining:
            break
        future.append((now+wait,z))
        if drift_window(future,settings)[2]=='ready':
            return math.ceil(wait)


class Lab:
    def __init__(self,m):
        self.m=m
        self.path=m.path+'.lab'
        self.rev=0
        self.p=dict(DEFAULT)
        self.store=dict(maps=[],refs={},tests=[])
        self.trace=[]
        self.cooling=None
        self.last=''
        self.pinned=''
        self.current=''
        self.runplate=None
        self.seq=0
        self.collecting=False
        self.temps=[]
        self.drift={}
        self.start_time=0
        self.fault=''
        if os.path.isfile(self.path):
            try:
                with open(self.path) as f:
                    data=json.load(f)
                self.p=validate(data['settings'])
                self.rev=data['revision']
                pinned=data.get('pinned','')
                check(pinned=='' or any(v['id']==pinned for v in self.p['plates']),'Unknown active plate')
                self.pinned=pinned
                self.current=self.default_plate()
            except Exception:
                self.fault='Invalid kpm.json.lab'
        if os.path.isfile(self.path+'.history'):
            try:
                with open(self.path+'.history') as f:
                    stored=json.load(f)
                    check(isinstance(stored.get('maps'),list) and isinstance(stored.get('refs'),dict)
                          and isinstance(stored.get('tests'),list),'History')
                    for v in stored['maps']+list(stored['refs'].values()):
                        check(len(v['bounds'])==4 and isinstance(v['plate'],str),'Map')
                        check(len(v['grid'])>1 and len(v['grid'][0])>1,'Grid')
                    self.store=stored
            except Exception:
                self.last='Invalid lab history'

    def status(self):
        try:
            caps=self.capabilities()
        except Exception:
            caps={}
        return dict(caps=caps,settings=self.p,rev=self.rev,last=self.last,fault=self.fault,
                    plate=self.current,pinned=self.pinned,cooling=bool(self.cooling),seq=self.seq,
                    drift=self.drift.copy(),progress=self.temps[:-1:max(1,math.ceil(len(self.temps)/120))]+self.temps[-1:],trace=list(self.trace[-32:]))

    def get_status(self,eventtime):
        return dict(self.store,trace=list(self.trace),seq=self.seq)

    def commit(self):
        self.seq+=1
        try:
            save(self.path+'.history',self.store)
        except OSError:
            self.last='Lab history write failed'

    def log(self,script,when):
        ops=[x.split()[0].upper() for x in script.splitlines() if x.strip()]
        self.trace=(self.trace+[[int(time.time()),round(self.m.clock.monotonic()-when,3),ops[:10]]])[-120:]

    def capture(self,msg):
        if not self.collecting or 'Making the following Z adjustments' not in msg:
            return
        vals=re.findall(r'\bstepper_z(\d*) = (-?\d+\.\d+)',msg)
        if vals:
            self.m.info.setdefault('drives',[]).append({n or '0':float(z) for n,z in vals})

    def capabilities(self):
        cfg=self.m.status('configfile')['settings']
        macros=[k.split(' ',1)[1].upper() for k in cfg if k.startswith('gcode_macro ')]
        issues=[]
        for name,expected in [('PRINT_START','KPM_START'),('PRINT_END','KPM_END')]:
            code=next((v.get('gcode','') for k,v in cfg.items() if k.upper()=='GCODE_MACRO '+name),'')
            if expected not in code.upper():
                issues.append(name+' → '+expected+' ?')
        issues+=[k for k in ('G28','SET_GCODE_OFFSET','BED_MESH_CALIBRATE','CLEAN_NOZZLE') if k in macros]
        return dict(home=cfg.get('safe_z_home',{}).get('home_xy_position'),hooks=sorted(n for n in macros if n.startswith('KPM_HOOK_')),
                    shutdown='QUIET_SHUTDOWN' in macros,review=issues,
                    qgl=cfg.get('quad_gantry_level',{}).get('points',[]))

    def default_plate(self):
        return self.pinned or self.p['plate']

    def plate_key(self,cmd,preview=False):
        if self.fault:
            raise self.m.g.error(self.fault)
        if self.pinned:
            return self.pinned
        supplied=cmd.get('PLATE','').strip().upper() if hasattr(cmd,'get') else ''
        if supplied:
            return supplied
        studio=getattr(self.m,'studio',None)
        index=getattr(studio,'selection' if preview else 'next',{}).get('plate')
        if index:
            if not 1<=index<=len(self.p['plates']):
                raise self.m.g.error('KPM: unknown plate index')
            return self.p['plates'][index-1]['id']
        return self.p['plate']

    def checked_plate(self,key,bed=None,tap=False):
        if not key:
            return None
        plate=next((v for v in self.p['plates'] if v['id']==key),None)
        if not plate:
            raise self.m.g.error('KPM: Неизвестная пластина %s. Проверьте ID в KPM Lab → Пластины.' % key[:40])
        if bed is not None and bed>plate['max']:
            raise self.m.g.error('KPM: Пластина %s · предел температуры стола %g °C, запрошено %g °C.' %
                                 (key,plate['max'],bed))
        if tap and not plate['tap']:
            raise self.m.g.error('KPM: Пластина %s запрещает Tap. Отключите Tap или проверьте профиль пластины.' % key)
        return plate

    def select(self,cmd):
        m=self.m
        self.temps=[]
        self.drift={}
        self.last=''
        self.stop_cooling()
        self.trace=[]
        self.start_time=m.clock.monotonic()
        self.runplate=None
        if self.fault:
            raise m.g.error(self.fault)
        key=self.plate_key(cmd)
        if self.pinned:
            m.g.respond_info('KPM: пластина %s · ручной выбор, PLATE из файла игнорируется'%key)
        self.current=key
        m.info['plate']=key
        if key:
            self.runplate=self.checked_plate(key,cmd.get_float('BED'),m.p['tap'])
            if not m.p['sensor']:
                m.p=dict(m.p,eddy_temp=self.runplate['temp'])
        if self.p['apply']:
            if m.p['sensor'] or not m.p['tap']:
                raise m.g.error('KPM: curve requires Eddy Tap')
            from .settings import resolve_trim
            hot=cmd.get_float('EXTRUDER')
            self.trim(hot,resolve_trim(m.p,hot)[0])
        if self.p['stable'] and (m.p['sensor'] or not cmd.get_float('BED')):
            raise m.g.error('KPM: stability requires Eddy and heated bed')
        if self.p['hooks'] and not set(self.p['hooks'].values())<=set(self.capabilities()['hooks']):
            raise m.g.error('KPM: missing KPM_HOOK macro')
        if m.p['finish'] and self.p['stages']:
            maximum=m.status('configfile')['settings']['extruder']['max_temp']
            if any(row[0]>=maximum for row in self.p['stages']):
                raise m.g.error('KPM: end wipe exceeds max_temp')

    def preview(self,cmd,q,hot,base):
        key=self.plate_key(cmd,preview=True)
        bed=cmd.get_float('BED') if hasattr(cmd,'get') and cmd.get('BED',None) is not None else None
        plate=self.checked_plate(key,bed,q['tap'])
        if self.p['apply'] and (not q['tap'] or q['sensor']):
            raise self.m.g.error('KPM: curve requires Eddy Tap')
        if not q['tap']:
            return 0.
        return self.adjust(hot,plate['trim'] if plate else base,
                           plate['temp'] if plate else q['eddy_temp'])

    def trim(self,hot,base):
        z=self.runplate['trim'] if self.runplate else base
        return self.adjust(hot,z,self.m.p['eddy_temp'])

    def adjust(self,hot,z,tap):
        if self.p['apply']:
            try:
                curve=self.p['curve']
                z+=interpolate(curve,hot)-interpolate(curve,tap)
            except ValueError as exc:
                raise self.m.g.error(str(exc))
        if abs(z)>.15:
            raise self.m.g.error('KPM: |trim| > 0.15')
        return round(z,6)

    def hook(self,slot):
        name=self.p['hooks'].get(slot)
        if not name:
            return
        m=self.m
        before=[list(m.status('toolhead')['position'][:4]),list(m.status('gcode_move')['homing_origin'][:3])]
        targets=[m.status(n)['target'] for n in ('extruder','heater_bed')]
        m.run('SAVE_GCODE_STATE NAME=kpm_hook\n'+name+'\nM400\nRESTORE_GCODE_STATE NAME=kpm_hook MOVE=0')
        after=[list(m.status('toolhead')['position'][:4]),list(m.status('gcode_move')['homing_origin'][:3])]
        if before!=after or targets!=[m.status(n)['target'] for n in ('extruder','heater_bed')]:
            raise m.g.error('KPM: hook changed position or heaters')

    def record_mechanics(self):
        # Keep a compact successful preparation, never a full probe matrix.
        m=self.m
        try:
            info=m.info
            row={k:info[k] for k in ('time','hot','target','bed','chamber','eddy',
                 'material','tap_temp','tap','spread','scan_bounds','scan_method',
                 'shape','surface','span','spike','qglTemp','bed_heat','hot_heat')
                 if k in info}
            row.update(id=str(time.time_ns()),plate=self.current,sensor=m.p['sensor'],
                       level=m.p['level'],xy=info.get('tap_actual_xy',info.get('tap_xy')),
                       drives=(info.get('drives') or [{}])[0])
            self.store['mechanics']=(self.store.get('mechanics',[])+[row])[-120:]
            self.commit()
        except Exception:
            self.last='Mechanical history unavailable'

    def snapshot(self,state,meta):
        m=self.m
        grid=state.get('probed_matrix')
        bounds=list(state.get('mesh_min') or [])+list(state.get('mesh_max') or [])
        if not grid or not grid[0] or len(bounds)!=4 or not all(bounds[i]<bounds[i+2] for i in range(2)):
            return
        if max(len(grid),len(grid[0]))>101:
            return
        grid=[[round(v,5) for v in row] for row in grid]
        a,b,c,d=bounds
        dx=statistics.mean(r[-1]-r[0] for r in grid)*100/(c-a)
        dy=statistics.mean(y-x for x,y in zip(grid[0],grid[-1]))*100/(d-b)
        item=dict(id=str(time.time_ns()),time=int(time.time()),plate=self.current,bounds=bounds,
                  grid=grid,tilt=[round(dx,4),round(dy,4)],span=meta['span'],spike=meta['spike'],
                  **m.readings_now(),tap=m.info.get('tap'),xy=m.info.get('tap_actual_xy',m.info.get('tap_xy')))
        ref=self.store['refs'].get(self.current)
        if ref:
            diffs=[]
            for j,row in enumerate(grid):
                for i,z in enumerate(row):
                    x=a+(c-a)*i/(len(row)-1)
                    y=b+(d-b)*j/(len(grid)-1)
                    old=value_at(ref,x,y)
                    if old is not None:
                        diffs.append((z-old,x,y))
            if len(diffs)>=9:
                center=statistics.median(v[0] for v in diffs)
                z,x,y=max(diffs)
                if z-center>self.p['alert']:
                    m.info['bump']=[round(x,2),round(y,2),round(z-center,4)]
                    m.g.respond_info('KPM: inspect plate X%.1f Y%.1f delta %.3f'%(x,y,z-center))
        self.store['maps']=(self.store['maps']+[item])[-20:]
        self.commit()

    def density(self):
        prev=next((v for v in reversed(self.store['maps']) if v['plate']==self.current),None)
        if self.p['dense'] and prev and prev['span']>self.p['alert']:
            return max(3,self.m.p['pitch']*.65)
        return self.m.p['pitch']

    def probe(self,x,y):
        m=self.m
        th=m.status('toolhead')
        ox,oy=m.machine_data()['eddy_offset']
        a,b=x-ox,y-oy
        if not all(th['axis_minimum'][i]<=v<=th['axis_maximum'][i] for i,v in enumerate((a,b,5))):
            raise m.g.error('KPM: probe outside travel')
        p=m.p
        if not all(p['bed_'+k]+2<=v<=p['bed_'+k]+p[w]-2 for k,w,v in (
                ('x','bed_w',x),('y','bed_d',y),('x','bed_w',a),('y','bed_d',b))):
            raise m.g.error('KPM: probe outside plate')
        m.homed()
        m.lift()
        m.run('G1 X%.5f Y%.5f F3000\nG1 Z5 F300\nM400\nPROBE SAMPLES=1\nG1 Z5 F300\nM400'%(a,b))
        pos=m.status('probe').get('last_probe_position')
        if not pos or not all(math.isfinite(v) for v in pos[:3]) or abs(pos[0]-x)>.1 or abs(pos[1]-y)>.1 or abs(pos[2])>.8:
            raise m.g.error('KPM: check Eddy measurement')
        return pos[2]

    def ready_probe(self):
        m=self.m
        if m.p['sensor'] or not m.mesh_is_clear() or not m.levelled():
            raise m.g.error('KPM: Eddy / G28 / QGL / BED_MESH_CLEAR')
        m.eddy.guard_position()
        if not m.machine_data().get('eddy_offset'):
            raise m.g.error('KPM: missing Eddy')

    def stability(self,bed,skip):
        if not self.p['stable'] or skip:
            return
        m=self.m
        self.drift=dict(state='window',window=self.p['window'],limit=self.p['limit'],
                        rate_limit=self.p['rate_limit'],eta=None)
        try:
            self.ready_probe()
            m.note('Контроль стабильности Z')
            self.monitor_drift(bed)
        except Exception:
            self.drift.update(state='error',eta=None)
            raise

    def monitor_drift(self,bed):
        m=self.m
        start=now=m.clock.monotonic()
        end=start+self.p['timeout']*60
        delay=min(30,self.p['window']/5)
        samples=[]

        def check_heat():
            if m.printer.is_shutdown():
                raise m.g.error('KPM: heating interrupted')
            h=m.status('heater_bed')
            if not abs(h['target']-bed)<=.1 or not math.isfinite(h['temperature']):
                raise m.g.error('KPM: heating interrupted')
            return abs(h['temperature']-bed)<=2

        while now<end:
            check_heat()
            z=self.probe(m.p['ref_x'],m.p['ref_y'])
            hot=check_heat()
            now=m.clock.monotonic()
            if now>=end:
                break
            if not math.isfinite(z):
                raise m.g.error('KPM: check Eddy measurement')
            interval=now-samples[-1][0] if samples else delay+now-start
            samples.append((now,z))
            self.temps.append([round(now-start,1),round(z,6)])
            span,rate,state=drift_window(samples,self.p)
            if not hot:
                state='bed'
            eta=0 if state=='ready' else None
            if hot and state!='ready':
                eta=drift_eta(samples,self.p,max(delay,interval),end-now)
            m.info.update(stable_span=round(span,6),stable_seconds=round(now-start,1),
                          stable_rate=None if rate is None else round(rate,4))
            self.drift.update(state=state,eta=eta,span=m.info['stable_span'],
                              rate=m.info['stable_rate'],count=len(self.temps))
            if state=='ready':
                return
            now=m.clock.pause(min(end,now+delay))
        raise m.g.error('KPM: Z stability timeout')

    def verify_spot(self,state):
        m=self.m
        grid=state['probed_matrix']
        z,i,j=spot(grid)
        a,b=state['mesh_min']
        c,d=state['mesh_max']
        x=a+(c-a)*i/(len(grid[0])-1)
        y=b+(d-b)*j/(len(grid)-1)
        m.run('BED_MESH_CLEAR')
        self.ready_probe()
        samples=[self.probe(x,y) for _ in range(3)]
        m.info['spot']=[round(x,2),round(y,2),round(max(samples)-min(samples),6)]
        if m.info['spot'][2]>m.p['tolerance']:
            raise m.g.error('KPM: unstable mesh point')

    def stop_cooling(self):
        c,self.cooling=self.cooling,None
        if c and c.get('fan'):
            name=c['fan']
            if abs(self.m.status('fan_generic '+name)['speed']-c['speed'])<.005:
                self.m.run('SET_FAN_SPEED FAN=%s SPEED=%.4f'%(name,c['old']))
        if c:
            self.last='Stopped'

    def after(self,paired):
        m=self.m
        if not paired or not self.p['cool'] or m.status('print_stats')['state']!='printing':
            return
        now=m.clock.monotonic()
        c=self.cooling=dict(start=now,ready=False,file=m.status('print_stats').get('filename'))
        self.last='Cooling'
        def timer(t):
            if self.cooling is not c or m.printer.is_shutdown():
                return m.clock.NEVER
            try:
                m.g.run_script('KPM_LAB ACTION=TICK')
            except Exception:
                self.stop_cooling()
                self.last='Cooling aborted'
            return t+3 if self.cooling is c else m.clock.NEVER
        m.clock.register_timer(timer,now+3)

    def tick(self):
        m,p,c=self.m,self.p,self.cooling
        if not c:
            return
        elapsed=m.clock.monotonic()-c['start']
        stats=m.status('print_stats')['state']
        hot,bed=[m.status(n) for n in ('extruder','heater_bed')]
        if (m.status('print_stats').get('filename')!=c['file'] or m.busy or m.active or m.eddy.running() or hot['target'] or bed['target']
                or m.status('pause_resume').get('is_paused') or elapsed>9000):
            return self.stop_cooling()
        for heater in m.eddy.optional('heaters').get('available_heaters',[]):
            if m.status(heater).get('target',0):
                return self.stop_cooling()
        if not c['ready'] and stats=='printing' and elapsed<30:
            return
        if stats!='complete' or m.status('virtual_sdcard')['is_active']:
            return self.stop_cooling()
        if not c['ready']:
            c['ready']=True
            if p['exhaust']:
                m.stop_air()
                name=m.assignments()['exhaust']
                check(name and name in m.fan_names(),'Exhaust')
                c.update(fan=name,old=m.status('fan_generic '+name)['speed'],speed=p['exhaust']/100)
                m.run('SET_FAN_SPEED FAN=%s SPEED=%.3f'%(name,c['speed']))
        if c.get('fan') and elapsed>6 and abs(m.status('fan_generic '+c['fan'])['speed']-c['speed'])>.01:
            return self.stop_cooling()
        if elapsed<p['post']*60 or m.air_state:
            return
        if not (hot['temperature']<=p['hot'] and bed['temperature']<=p['bed']):
            return
        if p['shutdown'] and m.status('idle_timeout')['state'] not in ('Ready','Idle'):
            return
        self.stop_cooling()
        self.last='Cooled'
        if p['shutdown'] and self.capabilities()['shutdown'] and not m.eddy.optional('gcode_macro QUIET_SHUTDOWN').get('mode'):
            m.run('QUIET_SHUTDOWN')
            self.last='QUIET_SHUTDOWN'

    def test(self,cmd,action):
        m=self.m
        self.ready_probe()
        old=m.p
        x,y=old['ref_x'],old['ref_y']
        m.busy=True
        heating=False
        try:
            if action=='EXPAND':
                t=cmd.get_int('HOT',minval=110,maxval=260)
                check(t<=180 or cmd.get_int('HOT_OK',0)==1,'Confirm PEI risk')
                self.allow_contact()
                m.p=dict(old,eddy_temp=t,tap=True)
                m.check_tap()
                m.bucket()
                heating=True
                m.wait(t)
                z=m.tap(test=True)
                values=list(m.samples)
                m.lift()
            else:
                values=[]
                for dx,dy in ((-5,0),(5,0),(0,-5),(0,5)):
                    self.probe(x+dx,y+dy)
                    values.append(self.probe(x,y))
                z=statistics.median(values)
                t=None
            row=dict(time=int(time.time()),plate=self.default_plate(),kind=action,temp=t,
                     values=values,z=z,**m.readings_now())
            self.store['tests']=(self.store['tests']+[row])[-60:]
            self.commit()
            m.note('KPM Z %.5f'%z)
        finally:
            m.p=old
            m.busy=False
            if heating and not m.printer.is_shutdown():
                m.run('M104 S0\nM107')

    def allow_contact(self):
        plate=next((v for v in self.p['plates'] if v['id']==self.default_plate()),None)
        if self.fault or (plate and not plate['tap']):
            raise self.m.g.error('KPM: plate / Tap disabled')

    def command(self,cmd):
        m=self.m
        a=cmd.get('ACTION').upper()
        try:
            if a=='STOP':
                return self.stop_cooling()
            if a=='TICK':
                return self.tick()
            m.idle()
            check(not m.active and not self.cooling and not m.eddy.optional('virtual_sdcard').get('is_active'),'Busy')
            if a=='PLATE':
                check(not self.fault and cmd.get_int('REV')==self.rev,'Reload settings')
                check(not m.eddy.optional('pause_resume').get('is_paused'),'Paused')
                key=cmd.get('ID').upper()
                if key=='-':
                    key=''
                else:
                    check(any(v['id']==key for v in self.p['plates']),'Unknown plate ID')
                save(self.path,dict(settings=self.p,revision=self.rev+1,pinned=key))
                self.pinned=key
                self.rev+=1
                self.current=self.default_plate()
                if hasattr(m,'studio'):
                    m.studio.selection.pop('plate',None)
            elif a=='SAVE':
                check(cmd.get_int('REV')==self.rev,'Reload settings')
                raw=cmd.get('DATA')
                check(len(raw)<24000,'Data size')
                p=validate(json.loads(bytes.fromhex(raw)))
                caps=self.capabilities()
                check(not p['shutdown'] or caps['shutdown'],'QUIET_SHUTDOWN')
                check(set(p['hooks'].values())<=set(caps['hooks']),'Hook')
                check(not p['exhaust'] or m.assignments()['exhaust'] in m.fan_names(),'Exhaust')
                check(not self.pinned or any(v['id']==self.pinned for v in p['plates']),
                      'Switch to Auto before removing the active plate')
                save(self.path,dict(settings=p,revision=self.rev+1,pinned=self.pinned))
                self.p,self.rev,self.fault=p,self.rev+1,''
                self.current=self.default_plate()
                if hasattr(m,'studio'):
                    m.studio.selection.pop('plate',None)
                    m.studio.checkpoint()
            elif a=='MECHANICS':
                check(not m.eddy.optional('pause_resume').get('is_paused'),'Paused')
                key=cmd.get('ID')
                row=next((v for v in self.store.get('mechanics',[]) if v['id']==key),None)
                check(row is not None,'Unknown run')
                refs=dict(self.store.get('mechanical_refs',{}))
                plate=row['plate']
                check(cmd.get('PREVIOUS','-')==refs.get(plate,{}).get('id','-'),'Reload reference')
                refs.pop(plate,None)
                refs[plate]=row
                while len(refs)>13:
                    del refs[next(iter(refs))]
                save(self.path+'.history',dict(self.store,mechanical_refs=refs))
                self.store['mechanical_refs']=refs
                self.seq+=1
            elif a=='REF':
                key=cmd.get('ID')
                row=next((v for v in self.store['maps'] if v['id']==key),None)
                check(row is not None,'Map ID')
                self.store['refs'][row['plate']]=row
                while len(self.store['refs'])>13:
                    del self.store['refs'][next(iter(self.store['refs']))]
                self.commit()
            elif a in ('EXPAND','BACKLASH'):
                check(cmd.get_int('REV')==self.rev and cmd.get_int('MAIN')==m.rev,'Reload settings')
                check(m.status('print_stats')['state'] in ('standby','complete','cancelled'),'Printer busy')
                check(not m.eddy.optional('pause_resume').get('is_paused'),'Paused')
                self.test(cmd,a)
            else:
                raise ValueError('ACTION')
        except (ValueError,TypeError,KeyError,OSError) as exc:
            raise cmd.error('KPM Lab: '+str(exc)[:120])
