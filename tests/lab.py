import json,sys,tempfile,unittest
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_kpm import Machine
from kpm.lab import Lab,validate,DEFAULT,interpolate,value_at,spot

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.m=m=Machine(str(Path(tmp.name)/'kpm.json'))
        self.l=m.lab
        m.state.update(print_stats=dict(state='standby'),pause_resume=dict(is_paused=False),
                       virtual_sdcard=dict(is_active=False),idle_timeout=dict(state='Ready'))
        m.eddy=SimpleNamespace(running=lambda:False,guard_position=m.homed,optional=lambda k:m.state.get(k,{}))
        self.plate=dict(id='PEI',name='Сталь',temp=150,trim=.135,max=105,tap=True)
    def cmd(self,**params):
        return SimpleNamespace(error=ValueError,get=params.get,get_int=lambda k,*a,**kw:dict(dict(REV=0,MAIN=0),**params).get(k,*a))
    def test_bounds(self):
        for d in [dict(plate='unknown'),dict(plates=[self.plate]*2),dict(curve=[[200,0],[150,.1]]),
                  dict(retracts=[[2,20,0],[2,20,0]]),dict(stages=[[160,0,20,2],[180,0,20,2]]),
                  dict(hooks={'before_home':'G28'}),dict(shutdown=True),dict(alert=float('nan'))]:
            with self.assertRaises(ValueError):validate(dict(DEFAULT,**d))
    def test_save(self):
        p=dict(DEFAULT,plates=[self.plate],plate='PEI')
        c=self.cmd(ACTION='SAVE',DATA=json.dumps(p).encode().hex(),REV=0)
        self.l.command(c)
        self.assertEqual(Lab(self.m).p,p)
        with self.assertRaises(ValueError):self.l.command(c)
    def test_plate(self):
        m=self.m
        self.l.p.update(plates=[self.plate],plate='PEI')
        m.cmd_START(m.command())
        self.assertEqual(m.offset,.135)
        m.cmd_END(m.command())
        self.assertEqual(m.offset,0)
        self.plate['max']=80
        with self.assertLogs(level="ERROR"),self.assertRaises(ValueError):m.cmd_START(m.command())
    def pin(self,key):
        self.l.command(self.cmd(ACTION='PLATE',ID=key,REV=self.l.rev))

    def test_pinned_plate_wins_and_survives_reload(self):
        second=dict(self.plate,id='SMOOTH',trim=.055,temp=145)
        self.l.p.update(plates=[self.plate,second],plate='PEI')
        self.pin('SMOOTH')
        self.assertEqual(self.m.log,[])
        self.m.lab=self.l=Lab(self.m)
        self.assertEqual(self.l.current,'SMOOTH')
        self.assertEqual(self.l.status()['pinned'],'SMOOTH')
        m=self.m
        m.p.update(trim=.135)
        cmd=m.command()
        cmd.get={'PLATE':'PEI'}.get
        notes=[]
        cmd.respond_info=notes.append
        m.cmd_Z_PREVIEW(cmd)
        self.assertIn('Z=+0.055',notes[-1])
        m.cmd_START(cmd)
        self.assertEqual(m.info['plate'],'SMOOTH')
        self.assertEqual(m.offset,.055)
        self.assertIn('M104 S145.00',m.log)
        with self.assertRaises(ValueError):self.pin('PEI')
        m.cmd_END(cmd)
        self.pin('-')
        self.assertEqual(Lab(m).pinned,'')
        self.assertEqual(self.l.plate_key(cmd),'PEI')
        m.cmd_Z_PREVIEW(cmd)
        self.assertIn('Z=+0.135',notes[-1])

    def test_manual_plate_safety(self):
        self.l.p.update(plates=[self.plate])
        with self.assertRaises(ValueError):self.pin('MISSING')
        self.pin('PEI')
        with self.assertRaises(ValueError):self.l.command(self.cmd(ACTION='PLATE',ID='-',REV=0))
        self.m.state['print_stats']['state']='paused'
        with self.assertRaises(ValueError):self.pin('-')
        self.m.state['print_stats']['state']='standby'
        with self.assertRaises(ValueError):
            self.l.command(self.cmd(ACTION='SAVE',DATA=json.dumps(DEFAULT).encode().hex(),REV=1))
        self.plate['tap']=False
        with self.assertRaisesRegex(ValueError,'Пластина PEI запрещает Tap'):self.l.select(self.m.command())
        self.plate.update(tap=True,max=75)
        with self.assertRaisesRegex(ValueError,'PEI .*75 °C, запрошено 100 °C'):self.l.select(self.m.command())
        self.assertEqual(self.m.log,[])

    def test_pinned_curve_and_studio(self):
        m=self.m
        self.l.p.update(plates=[dict(self.plate,trim=.05)],apply=True,curve=[[150,0],[255,.02]])
        self.pin('PEI')
        m.studio=SimpleNamespace(selection={},selected=lambda:dict(apply=True,trim=.12),trim=lambda mm:.12)
        cmd=m.command()
        notes=[]
        cmd.respond_info=notes.append
        m.cmd_Z_PREVIEW(cmd)
        self.assertIn('Z=+0.070',notes[-1])
        self.l.select(cmd)
        m.configured=m.p
        self.assertEqual(m.correction(255,notes.append),.07)
        self.l.p['apply']=False
        self.assertEqual(self.l.preview(cmd,dict(m.p,tap=False),255,.135),0.)

    def test_plate_catalog_edit(self):
        self.l.p.update(plates=[self.plate])
        self.pin('PEI')
        updated=dict(self.l.p,plates=[dict(self.plate,name='PEI 2',trim=.11)])
        self.l.command(self.cmd(ACTION='SAVE',DATA=json.dumps(updated).encode().hex(),REV=1))
        self.assertEqual(Lab(self.m).pinned,'PEI')
        self.assertEqual(self.l.preview(self.m.command(),self.m.p,255,.135),.11)

    def test_plate_error_details(self):
        m=self.m
        self.l.p.update(plates=[dict(self.plate,id='BLACK',max=100)])
        self.pin('BLACK')
        cmd=m.command()
        cmd.get={'BED':'110','PLATE':'WHITE'}.get
        cmd.get_float={'BED':110.,'EXTRUDER':240.}.get
        cmd.respond_info=lambda msg:None
        msg='Пластина BLACK · предел температуры стола 100 °C, запрошено 110 °C'
        with self.assertRaisesRegex(ValueError,msg):
            m.cmd_Z_PREVIEW(cmd)
        with self.assertLogs(level='ERROR'),self.assertRaisesRegex(ValueError,msg):
            m.cmd_START(cmd)
        self.assertIn(msg,m.last)
        self.assertFalse(any(op.startswith(('M104','M140','G28','G1 ')) for op in m.log))
        self.assertEqual(self.l.checked_plate('BLACK',100)['max'],100)
        self.pin('-')
        with self.assertRaisesRegex(ValueError,'Неизвестная пластина WHITE'):
            self.l.select(cmd)

    def test_expansion(self):
        m=self.m
        self.l.command(self.cmd(ACTION='EXPAND',HOT=150))
        self.assertEqual(self.l.store['tests'][0]['z'],.043)
        self.assertEqual(m.state['extruder']['target'],0)
        self.assertFalse(any('KINEMATIC' in x for x in m.log))
        with self.assertRaises(ValueError):self.l.command(self.cmd(ACTION='EXPAND',HOT=220))
    def test_curve(self):
        c=[[150,0],[250,.1]]
        self.assertEqual(interpolate(c,200),.05)
        self.l.p.update(curve=c,apply=True)
        self.assertAlmostEqual(self.l.trim(200,.01),.06)
        with self.assertRaises(ValueError):self.l.trim(262,0)
        with self.assertRaises(ValueError):self.l.trim(240,.135)
    def test_snapshot(self):
        state=dict(probed_matrix=[[0,0,0],[0,.1,0],[0,0,0]],mesh_min=[50,50],mesh_max=[300,300])
        for i in range(22):self.l.snapshot(state,dict(span=.1,spike=.1))
        maps=self.l.store['maps']
        self.assertEqual(len(maps),20)
        self.assertEqual(spot(maps[0]['grid']),(.1,1,1))
        self.assertAlmostEqual(value_at(maps[0],112.5,175),.05)
        self.assertIsNone(value_at(maps[0],0,0))
        self.l.command(self.cmd(ACTION='REF',ID=maps[0]['id']))
        self.l.p.update(dense=True)
        self.assertLess(self.l.density(),self.m.p['pitch'])
        state['probed_matrix'][1][1]=.25
        self.l.snapshot(state,dict(span=.25,spike=.25))
        self.assertEqual(self.m.info['bump'],[175,175,.15])
    def test_drives(self):
        self.l.collecting=True
        self.l.capture('Making the following Z adjustments:\nstepper_z = -0.003500\nstepper_z1 = 0.003500')
        self.assertEqual(self.m.info['drives'],[{'0':-.0035,'1':.0035}])
    def test_recipe(self):
        m=self.m
        self.l.p.update(stages=[[0,1,15,2],[170,2,20,3],[150,0,10,1]],retracts=[[.75,10,150],[1,15,0]])
        m.cmd_START(m.command())
        m.cmd_END(m.command())
        self.assertIn('G4 P150',m.log)
        self.assertEqual(m.pending,1.75)
        self.assertEqual(m.log.count('SAVE_GCODE_STATE NAME=kpm_brush'),6)
    def warm_fixture(self):
        m=self.m
        m.state['heater_bed'].update(target=90,temperature=90)
        self.l.p.update(stable=True,window=30,timeout=2)
        m.clock.now=0
        m.clock.monotonic=lambda:m.clock.now
        def pause(t):
            m.clock.now=t
            return t
        m.clock.pause=pause
        return m.clock

    def test_signed_rate_and_forecast(self):
        from kpm.lab import drift_window,drift_eta
        cfg=dict(DEFAULT,window=30)
        a=[(t,.1-t*.00005) for t in (0,5,16,30)]
        span,rate,state=drift_window(a,cfg)
        self.assertAlmostEqual(rate,-3)
        self.assertEqual(state,'rate')
        self.assertEqual(drift_eta(a,cfg,6,40),24)
        self.assertIsNone(drift_eta(a,cfg,6,15))
        self.assertEqual(len(a),4)

    def test_warm_plateau(self):
        c=self.warm_fixture()
        self.l.probe=lambda x,y:min(c.now,30)*.00005
        self.l.stability(90,False)
        self.assertEqual(c.now,54)
        self.assertEqual(self.l.drift['state'],'ready')
        self.assertEqual(self.l.drift['eta'],0)

    def test_warm_timeout(self):
        c=self.warm_fixture()
        self.l.probe=lambda x,y:c.now*.00005
        with self.assertRaisesRegex(ValueError,'timeout'):
            self.l.stability(90,False)
        self.assertEqual(self.l.drift['state'],'error')
        self.assertEqual(c.now,120)

    def test_warm_bed(self):
        c=self.warm_fixture()
        def probe(x,y):
            self.m.state['heater_bed']['temperature']=87 if c.now<48 else 90
            return 0
        self.l.probe=probe
        self.l.stability(90,False)
        self.assertEqual(c.now,48)

    def test_warm_interruption(self):
        c=self.warm_fixture()
        def probe(x,y):
            if c.now>=30:
                self.m.state['heater_bed']['target']=0
            return 0
        self.l.probe=probe
        self.l.stability(90,True)
        self.assertFalse(self.l.temps)
        with self.assertRaisesRegex(ValueError,'interrupted'):
            self.l.stability(90,False)

    def test_warm_legacy(self):
        old=dict(DEFAULT)
        del old['rate_limit']
        self.assertEqual(validate(old)['rate_limit'],0)
        for v in (-1,101,True,float('nan')):
            with self.assertRaises(ValueError):
                validate(dict(old,rate_limit=v))
        self.l.temps=[[i,0] for i in range(500)]
        graph=self.l.status()['progress']
        self.assertLessEqual(len(graph),121)
        self.assertEqual([graph[0][0],graph[-1][0]],[0,499])

    def test_stability(self):
        m=self.m
        m.state['heater_bed'].update(target=90,temperature=90)
        self.l.p.update(stable=True,window=30)
        self.l.probe=lambda x,y:.01
        now=[0]
        m.clock.monotonic=lambda:now[0]
        def pause(t):
            now[0]=t
            return t
        m.clock.pause=pause
        self.l.stability(90,False)
        self.assertGreaterEqual(now[0],30)
    def test_mesh_retry(self):
        m=self.m
        self.l.p.update(verify=True)
        calls=[]
        def scan(script):
            calls.append(script)
            v=.12 if len(calls)==1 else .001
            m.state['bed_mesh'].update(probed_matrix=[[0,0,0],[0,v,0],[0,0,0]],
                                       mesh_min=[50,50],mesh_max=[300,300])
        m.area=m.stripe=None
        m.calibrated_scan=scan
        run=m.run
        def move(s):
            run(s)
            if s=="BED_MESH_CLEAR":m.state["bed_mesh"]["probed_matrix"]=[[]]
        m.run=move
        self.l.probe=lambda x,y:.02
        m.scan_bed()
        self.assertEqual(len(calls),2)
        self.assertEqual(m.info['spot'],[175,175,0])
    def test_hook(self):
        m=self.m
        self.l.p.update(hooks={'after_level':'KPM_HOOK_INFO'})
        m.state['configfile']['settings']['gcode_macro KPM_HOOK_INFO']={}
        m.cmd_START(m.command())
        self.assertLess(m.log.index('KPM_HOOK_INFO'),m.log.index('PROBE METHOD=tap SAMPLES=1'))
    def test_repeat(self):
        self.m.readings=iter([.001]*8)
        self.l.probe=lambda x,y:x+y
        self.l.command(self.cmd(ACTION='BACKLASH'))
        self.assertEqual(self.l.store['tests'][0]['values'],[350]*4)
    def test_abort(self):
        m=self.m
        m.clock.register_timer=lambda *a:None
        m.state['heater_bed']['target']=0
        self.l.p.update(cool=True,shutdown=True)
        for key in ('heater_bed','extruder'):
            m.state['print_stats']['state']='printing'
            self.l.after(True)
            m.state[key]['target']=100
            self.l.tick()
            self.assertIsNone(self.l.cooling)
            m.state[key]['target']=0
            self.assertFalse('QUIET_SHUTDOWN' in m.log)
    def test_cooling(self):
        m=self.m
        m.clock.register_timer=lambda *a:None
        m.state['heater_bed']['target']=0
        m.state['configfile']['settings']['gcode_macro QUIET_SHUTDOWN']={}
        self.l.p.update(cool=True,shutdown=True)
        for end in ('paused','cancelled','error','complete'):
            m.state['print_stats']['state']='printing'
            self.l.after(True)
            self.l.tick()
            self.assertTrue(self.l.cooling)
            m.state['print_stats']['state']=end
            self.l.tick()
            self.assertIsNone(self.l.cooling)
            self.assertEqual('QUIET_SHUTDOWN' in m.log,end=='complete')

    def test_mechanics_cycle(self):
        m=self.m
        run=m.run
        def scan(script):
            run(script)
            if 'BED_MESH_CALIBRATE' in script:
                m.state['bed_mesh'].update(mesh_min=[50,50],mesh_max=[300,300],probed_matrix=[[.1]*5 for _ in range(5)])
        m.run=scan
        m.cmd_START(m.command())
        r=Lab(m).store['mechanics'][0]
        self.assertEqual(r['surface'],[.1]*25)
        self.assertEqual(r['bed_heat'][0],25)
        self.assertEqual(r['hot_heat'][0],150)
        self.assertEqual(r['target'],100)
        self.assertAlmostEqual(r['spread'],.002)
        self.assertEqual(len(self.l.store['mechanics']),1)

    def test_mechanics_recording_disabled(self):
        self.m.p['history']=False
        self.m.cmd_START(self.m.command())
        self.assertNotIn('mechanics',self.l.store)

    def test_mechanics_failed(self):
        self.m.readings=iter([])
        with self.assertLogs(level='ERROR'), self.assertRaises(Exception):
            self.m.cmd_START(self.m.command())
        self.assertNotIn('mechanics',self.l.store)

    def test_mechanics_heat(self):
        m=self.m
        m.state['extruder']['temperature']=180
        m.wait=lambda *a:None
        m.clock.monotonic=iter([10,42,45]).__next__
        m.timed_heat(250)
        self.assertEqual(m.info.pop('hot_heat'),[180,32])
        m.timed_heat(185)
        self.assertNotIn('hot_heat',m.info)

    def test_mechanics_baseline(self):
        m=self.m
        m.info=dict(time=1,drives=[{'0':.3},{'0':.01}],tap_actual_xy=[75,80],tap_xy=[175,175])
        self.l.current='PEI'
        self.l.record_mechanics()
        r=self.l.store['mechanics'][0]
        self.assertEqual(r['xy'],[75,80])
        self.assertEqual(r['drives'],{'0':.3})
        c=self.cmd(ACTION='MECHANICS',ID=r['id'])
        self.l.command(c)
        with self.assertRaises(ValueError):self.l.command(c)
        self.l.current='BLACK'
        self.l.store['mechanics']*=120
        self.l.record_mechanics()
        db=Lab(m).store
        self.assertEqual(len(db['mechanics']),120)
        self.assertEqual(db['mechanical_refs']['PEI'],r)
        self.assertEqual(db['mechanics'][-1]['plate'],'BLACK')
        self.assertEqual(m.log,[])

if __name__=='__main__':unittest.main()
