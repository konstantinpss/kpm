import io
from kpm import analyzer as kpm_path
import os
import tempfile
import unittest
from types import SimpleNamespace
from print_manager import PrintManager
from kpm.settings import validate, OPTIONS, temperatures, migrate, BANDS, resolve_trim

class Machine(PrintManager):
    def __init__(self,path):
        self.p = {k:v[0] for k,v in OPTIONS.items()}
        self.p.update(tap=True,finish=True,head_l=35,head_r=35,head_f=30)
        self.review=SimpleNamespace(begin=lambda *_:None,stop=lambda:None,
                 verify=lambda sd:dict(ok=True,top=5),poll=lambda:{})
        self.sd=lambda:{}
        self.samples=[]; self.slot=0; self.clean=None
        self.path=path
        self.init_cycle()
        self.pending=self.rev=self.offset=0
        self.busy=self.active=False
        self.g=SimpleNamespace(error=ValueError,respond_info=lambda x:None)
        self.printer=SimpleNamespace(is_shutdown=lambda:False,lookup_objects=lambda name:[],
              lookup_object=lambda x: SimpleNamespace(turn_off_all_heaters=lambda:self.run('OFF')))
        self.clock=SimpleNamespace(monotonic=lambda:0,pause=lambda t:t)
        self.log=[]
        self.readings=iter([.042,.044,.043])
        self.state={'quad_gantry_level':dict(applied=True),
         'extruder':dict(temperature=25,can_extrude=True,target=0),
         'heater_bed':dict(temperature=25),
         'toolhead':dict(homed_axes='xyz',axis_minimum=[0,0,-1],axis_maximum=[350,357,300],position=[10,10,5]),
         'gcode_move':dict(gcode_position=[10,10,5],homing_origin=[0,0,0]),
         'bed_mesh':dict(mesh_matrix=[[]],probed_matrix=[[]]),
         'configfile':dict(settings={'force_move':dict(enable_force_move=True),'probe_eddy_current btt_eddy':dict(tap_threshold=2),
            'bed_mesh':dict(zero_reference_position=[175,175]),
            'stepper_z':dict(position_min=-1),'stepper_y':dict(position_max=357),
            'extruder':dict(min_extrude_temp=170,max_temp=290),'heater_bed':dict(max_temp=125)})}
    def status(self,k):return self.state[k]
    def run(self,s):
        for line in s.splitlines():
            self.log.append(line)
            if line.startswith('G1 X175 Y175 '):
                self.state['toolhead']['position'][:2]=[175.,175.]
                self.state['gcode_move']['gcode_position'][:2]=[175.,175.]
            if line.startswith('SET_KINEMATIC_POSITION Z='):
                v=float(line.split('=')[1].split()[0])
                self.state['toolhead']['position'][2]=v
                self.state['gcode_move']['gcode_position'][2]=v
            if line=='G91':self.relative=True
            if line=='G90':self.relative=False
            if line.startswith('G1 Z'):
                val=float(line.split()[1][1:])
                for obj,attr in [('toolhead','position'),('gcode_move','gcode_position')]:
                    a=self.state[obj][attr]
                    a[2]=val+(a[2] if getattr(self,'relative',False) else 0)
            if line.startswith('M104') or line.startswith('M140'):
                self.state['extruder' if line.startswith('M104') else 'heater_bed'].update(
                    target=float(line[6:]),temperature=float(line[6:]))
            if line.startswith('PROBE'):
                self.state['probe']=dict(last_probe_position=[175,175,next(self.readings)])
            if line.startswith('SET_GCODE_OFFSET Z_ADJUST='):
                self.state['gcode_move']['homing_origin'][2]+=float(line.split('=')[1].split()[0])
            if line.startswith('SET_GCODE_OFFSET Z='):
                self.state['gcode_move']['homing_origin'][2]=float(line.split('=')[1].split()[0])
    def command(self,height=5):
        return SimpleNamespace(error=ValueError,get_float=lambda k,*a:dict(
            BED=100,EXTRUDER=255,MAX_Z=height)[k])

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.m=Machine(os.path.join(tmp.name,'kpm.json'))
    def test_setup_info(self):
        m=self.m
        cfg=m.state['configfile']['settings']
        cfg['quad_gantry_level']={}
        cfg['extruder']['nozzle_diameter']=.4
        cfg['gcode_macro PRIVATE']={'gcode':'private text'}
        s=m.machine_data()['setup']
        self.assertEqual(s['hints'],dict(ref_x=175,ref_y=175,sensor=0,level=0))
        self.assertTrue(s['threshold'] and s['force'] and s['qgl'])
        self.assertEqual(s['nozzle'],.4)
        self.assertNotIn('private text',repr(s))
        self.assertNotIn('bed_d',s['hints'])

    def test_setup_ambiguous(self):
        m=self.m
        self.assertNotIn('sensor',m.setup_data({'probe':{}})['hints'])
        self.assertNotIn('sensor',m.setup_data({'bltouch':{},'beacon':{}})['hints'])
        self.assertNotIn('level',m.setup_data({'quad_gantry_level':{},'z_tilt':{}})['hints'])
        s=m.setup_data({'scanner':{'sensor':'cartographer'},'z_tilt':{}})
        self.assertEqual(s['hints'],dict(level=1,sensor=1))
        m.macros=dict(home='K_HOME',mesh='K_MESH',level='K_LEVEL')
        self.assertEqual(m.setup_data({})['hints'],dict(level=3,sensor=7))

    def test_feature_migration(self):
        from kpm.features import SPECS
        old={k:v for k,v in self.m.p.items() if k not in SPECS}
        old.update(trim=.135,z1_on=True,rapid=False)
        new=migrate(old)
        validate(new)
        self.assertTrue(all(new[k]==v for k,v in old.items()))
        self.assertFalse(any(new[k] for k in ('soak','adaptive','guard','material','air','alternate','line_mode')))
        for patch in [dict(line_mode=5,hotwipe=False),dict(window_s=60,soak_min=1),
                      dict(abs_z=-.136),dict(pla_tap=261)]:
            with self.assertRaises(ValueError):
                validate(dict(new,**patch))

    def test_analyze_without_head(self):
        from io import BytesIO
        p=dict(self.m.p,head_l=0,_plan=True)
        data=b'; filament_type = PETG\n; print_sequence = by layer\nPRINT_START\nG90\nM83\nG1 X165 Y155 Z0.2\nG1 X180 Y175 E1\nPRINT_END\n'
        r=kpm_path.scan(BytesIO(data),p)
        self.assertEqual(r['material'],'PETG')
        self.assertEqual(r['first'],[165,155])
        self.assertFalse(r['ok'])
        self.assertFalse(kpm_path.scan(BytesIO(data+b'; filament_type = ABS\n'),p)['material'])

    def test_grid_config(self):
        from kpm.features import grid
        p=dict(self.m.p,adaptive=True,grid_min=7,grid_max=21,pitch=10)
        reg=[50,50,300,300]
        self.assertEqual(grid(p,[51,165,299,185],reg)[4:],[21,7])
        self.assertIsNone(grid(p,[51,165,299,185],reg,'lagrange'))
        self.assertIsNone(grid(dict(p,grid_min=31,grid_max=31,border=2),[175,175,176,176],reg))
        for bad in (dict(grid_min=8),dict(grid_max=5),dict(grid_max=33)):
            with self.assertRaises(ValueError):validate(dict(p,**bad))
        legacy={k:v for k,v in p.items() if k not in ('local_tap','grid_min','grid_max')}
        restored=migrate(legacy)
        self.assertEqual(restored,dict(legacy,local_tap=False,grid_min=5,grid_max=15))

    def local_fixture(self):
        m=self.m
        m.p.update(adaptive=True,local_tap=True,finish=False,rapid=False)
        cfg=m.state['configfile']['settings']
        cfg['bed_mesh'].update(mesh_min=[50,50],mesh_max=[300,300],algorithm='bicubic',
                              speed=200,probe_count=[15,15],faulty_region_1_min=None)
        cfg['probe_eddy_current btt_eddy']['y_offset']=28.06
        mgr=SimpleNamespace(zero_ref_pos=(175.,175.))
        mgr.get_zero_ref_pos=lambda:mgr.zero_ref_pos
        bm=SimpleNamespace(bmc=SimpleNamespace(probe_mgr=mgr),get_mesh=lambda:SimpleNamespace(calc_z=lambda x,y:0))
        lookup=m.printer.lookup_object
        m.printer.lookup_object=lambda name:bm if name=='bed_mesh' else lookup(name)
        return m,mgr,bm

    def test_local_fractional_start(self):
        m,mgr,bm=self.local_fixture()
        m.plan_file=lambda:dict(bounds=[131.36,129.435,161.36,159.435],first=[131.36,129.435])
        m.readings=iter([-.14832,-.14560,-.14288])
        run=m.run
        def handler(script):
            run(script)
            if 'PROBE METHOD=tap' in script:
                x,y=m.contact_point()
                step=40/(200*16)
                a,b=[round(v/step)*step for v in (x+y,x-y)]
                xy=[(a+b)/2,(a-b)/2]
                m.state['probe']['last_probe_position'][:2]=xy
                m.state['toolhead']['position'][:2]=xy
                m.state['gcode_move']['gcode_position'][:2]=xy
            if script.startswith('BED_MESH_CALIBRATE'):
                self.assertAlmostEqual(mgr.zero_ref_pos[0],146.3625)
                self.assertAlmostEqual(mgr.zero_ref_pos[1],144.4375)
                a,b,c,d,nx,ny=m.area
                m.state['bed_mesh'].update(mesh_min=[a,b],mesh_max=[c,d],probed_matrix=[[0]*nx for _ in range(ny)])
        m.run=handler
        m.cmd_START(m.command())
        self.assertTrue(m.active)
        self.assertEqual(m.info['tap_xy'],[146.36,144.435])
        self.assertAlmostEqual(m.info['tap_actual_xy'][0],146.3625)
        self.assertEqual(m.info['spread'],.00544)
        self.assertIn('SET_KINEMATIC_POSITION Z=5.1456000 SET_HOMED=Z',m.log)
        self.assertEqual(mgr.zero_ref_pos,(175.,175.))

    def test_local_xy_guard(self):
        m=self.m
        m.samples=[.04]*3
        m.area=[50,50,300,300,15,15]
        for local,x,y,z,gx,px in [(True,175.02,175,5,175.02,175.02),
            (True,175,175.02,5,175,175),(True,175,175,5.002,175,175),
            (True,175,175,5,175.002,175),(True,175,175,5,175,175.003),
            (False,175.002,175,5,175.002,175.002)]:
            m.local_ref=(175,175) if local else None
            m.state['toolhead']['position']=[x,y,z]
            m.state['gcode_move']['gcode_position']=[gx,y,z]
            m.tap_positions=[(px,y),(x,y),(x,y)]
            with self.assertRaisesRegex(ValueError,'Tap [XYZ]'):m.set_contact_zero(.04)
        self.assertFalse(any(l.startswith('SET_KINEMATIC_POSITION') for l in m.log))

    def test_local_contact_cycle(self):
        m,mgr,bm=self.local_fixture()
        m.plan_file=lambda:dict(bounds=[60,60,90,90],first=[60,60])
        m.p.update(trim=.135)
        run=m.run
        def handler(script):
            run(script)
            if 'G1 X75 Y75 ' in script:
                m.state['toolhead']['position'][:2]=[75,75]
                m.state['gcode_move']['gcode_position'][:2]=[75,75]
            if 'PROBE METHOD=tap' in script:
                m.state['probe']['last_probe_position'][:2]=[75,75]
            if script.startswith('BED_MESH_CALIBRATE'):
                self.assertEqual(mgr.zero_ref_pos,(75.,75.))
                self.assertIn('MESH_MIN=50,50 MESH_MAX=100,100 PROBE_COUNT=5,5',script)
                m.state['bed_mesh'].update(mesh_min=[50,50],mesh_max=[100,100],probed_matrix=[[0]*5 for _ in range(5)])
        m.run=handler
        m.cmd_START(m.command())
        self.assertEqual(m.offset,.135)
        self.assertEqual(mgr.zero_ref_pos,(175.,175.))
        self.assertEqual(m.contact_point(),(175.,175.))
        self.assertEqual(m.info['tap_plan_xy'],[75,75])
        self.assertTrue(m.info['tap_local'])
        self.assertEqual(m.info['tap_actual_xy'],[75,75])
        self.assertEqual(m.info['tap_xy'],[75,75])
        self.assertEqual(m.info['area'],[50,50,100,100,5,5])

    def test_restore_local_failure(self):
        m,mgr,bm=self.local_fixture()
        m.planning(dict(bounds=[60,60,90,90],first=[60,60]))
        m.state['bed_mesh'].update(mesh_min=[50,50],mesh_max=[100,100],probed_matrix=[[0]*5 for _ in range(5)])
        bm.get_mesh=lambda:SimpleNamespace(calc_z=lambda x,y:.003)
        with self.assertRaisesRegex(ValueError,'не привязана'):m.scan_bed()
        self.assertEqual(mgr.zero_ref_pos,(175,175))
        self.assertEqual(m.log[-1],'BED_MESH_CLEAR')
        def fail(script):
            if 'CALIBRATE' in script:raise RuntimeError('probe error')
        m.run=fail
        with self.assertRaisesRegex(RuntimeError,'probe error'):m.scan_bed()
        self.assertEqual(mgr.zero_ref_pos,(175,175))

    def test_local_fallback(self):
        m,mgr,bm=self.local_fixture()
        r=dict(bounds=[60,60,90,90],first=[60,60])
        m.planning(dict(r,bounds=[20,60,90,90]))
        self.assertIsNone(m.area)
        self.assertIsNone(m.local_ref)
        m.p.update(line_mode=1)
        m.planning(dict(r,bounds=[210,210,240,240]))
        self.assertEqual(m.local_ref,(225,225))
        self.assertEqual(m.area[1],50)
        m.p.update(line_mode=0)
        m.state['configfile']['settings']['probe_eddy_current btt_eddy']['y_offset']=100
        m.planning(dict(r,bounds=[240,250,250,260]))
        self.assertIsNone(m.local_ref)
        del bm.bmc
        m.planning(r)
        self.assertEqual(m.area,[50,50,185,185,9,9])
        self.assertIsNone(m.local_ref)

    def test_adaptive_limits_and_purge(self):
        from kpm.features import grid,line
        p=dict(self.m.p,adaptive=True)
        reg=[50,50,300,300]
        for mode in range(1,5):
            xy=line(dict(p,line_mode=mode),[145,140,200,215],[145,140],reg)
            self.assertTrue(xy)
            self.assertEqual(abs(xy[0]-xy[2])+abs(xy[1]-xy[3]),80)
        self.assertIsNone(line(dict(p,line_mode=4),reg,[60,60],reg))
        self.assertIsNone(grid(p,[45,160,190,170],reg))
        area=grid(p,[60,70,100,100],reg)
        self.assertTrue(area[0]>=50 and area[2]>=175 and area[3]>=175)
        self.assertTrue(all(5<=v<=15 and v%2 for v in area[4:]))

    def test_purge_migration_and_limits(self):
        old=dict(self.m.p,line_mode=1)
        for k in ('line_prime','line_log','line_passes'):
            del old[k]
        new=migrate(old)
        validate(new)
        self.assertEqual(new,dict(old,line_prime=0.,line_log=False,line_passes=1))
        for patch in [dict(line_prime=-1),dict(line_prime=21),dict(line_prime=.2),
                      dict(line_passes=4),dict(line_passes=0),dict(line_prime=3,hotwipe=False)]:
            with self.assertRaises(ValueError):
                validate(dict(new,**patch))

    def test_purge_tracks(self):
        from kpm.features import passes
        for mode in range(1,5):
            p=dict(self.m.p,line_mode=mode,line_passes=3)
            rows=passes(p,[145,145,205,205],[145,145],[50,50,300,300])
            self.assertEqual(len(rows),3)
            for i,(a,b,c,d) in enumerate(rows):
                self.assertAlmostEqual(c-a+d-b,(-1)**i*80)
                if i:
                    self.assertAlmostEqual(abs(a-rows[i-1][2])+abs(b-rows[i-1][3]),1.05)
        p.update(line_mode=1)
        self.assertFalse(passes(p,[145,65,205,205],[145,65],[50,50,300,300]))

    def run_purge(self,mode=1,valid=True,**changes):
        m=self.m
        m.p.update(line_mode=mode,line_prime=3.5,line_log=True,line_passes=3,adaptive=True)
        m.p.update(changes)
        m.pending=2
        cfg=m.state['configfile']['settings']
        cfg['extruder']['filament_diameter']=1.75
        cfg['bed_mesh'].update(mesh_min=[50,50],mesh_max=[300,300])
        m.plan_file=lambda:dict(bounds=[145,145,205,205],first=[145,145])
        m.valid_file=lambda r:valid
        messages=[]
        m.g.respond_info=messages.append
        original=m.run
        def run(script):
            original(script)
            if script.startswith('BED_MESH_CALIBRATE'):
                m.state['bed_mesh'].update(probed_matrix=[[0]*5 for _ in range(5)],mesh_min=[50,50],mesh_max=[300,300])
        m.run=run
        m.cmd_START(m.command())
        return m,messages

    def test_prime_before_brush_and_three_lines(self):
        m,notes=self.run_purge()
        moves=[s for s in m.log if s.startswith('G1 X') and ' E' in s]
        self.assertEqual(moves,['G1 X215.000 Y53.000 E4.12716 F1200','G1 X135.000 Y54.050 E4.12716 F1200',
                                'G1 X215.000 Y55.100 E4.12716 F1200'])
        self.assertLess(m.log.index('G1 E2.0000 F120'),m.log.index('G1 E3.5000 F120'))
        self.assertIn('SAVE_GCODE_STATE NAME=kpm_brush',m.log[m.log.index('G1 E3.5000 F120'):m.log.index(moves[0])])
        self.assertEqual(m.book['purged'],3.5)
        self.assertEqual(m.info['volume'],29.78)
        self.assertTrue(any('3 × 4.127' in s for s in notes))

    def test_invalid_file_no_prime(self):
        m,_=self.run_purge(valid=False)
        self.assertNotIn('G1 E3.5000 F120',m.log)
        self.assertNotIn('volume',m.info)

    def test_bucket_only_once(self):
        m,_=self.run_purge(mode=5)
        self.assertEqual(m.book['purged'],8)
        self.assertNotIn('volume',m.info)

    def test_prime_off(self):
        m,notes=self.run_purge(line_prime=0.,line_passes=1,line_log=False)
        self.assertEqual(m.book['purged'],0)
        self.assertEqual(m.info['volume'],9.93)
        self.assertFalse(any('мм филамента' in s for s in notes))

    def test_material_automatic_cycle(self):
        import json,time
        m=self.m
        m.p.update(material=1,petg_own=True,petg_z=.135,petg_tap=145,adaptive=True,
                   line_mode=1,finish=False,guard=True,alternate=True)
        m.pending=2
        cfg=m.state['configfile']['settings']
        cfg['extruder']['filament_diameter']=1.75
        cfg['bed_mesh'].update(mesh_min=[50,50],mesh_max=[300,300])
        path=m.path+'.gcode'
        data=b'; filament_type = PETG\n; print_sequence = by layer\nPRINT_START\nG90\nM83\nG1 X165 Y155 Z0.2\nG1 X185 Y155 E1\nPRINT_END\n'
        with open(path,'wb') as f:f.write(data)
        sd=dict(file_path=path,is_active=True,file_position=data.index(b'PRINT_START'))
        m.sd=lambda:sd
        m.review=kpm_path.Review()
        m.clock.monotonic=time.monotonic
        m.clock.pause=lambda t:time.sleep(.005) or t
        old=m.run
        def run(script):
            old(script)
            if script.startswith('BED_MESH_CALIBRATE'):
                m.state['bed_mesh'].update(probed_matrix=[[0]*5 for _ in range(5)],mesh_min=[50,50],mesh_max=[300,300])
        m.run=run
        m.cmd_START(m.command())
        self.assertEqual(m.offset,.135)
        self.assertIn('M104 S145.00',m.log)
        self.assertTrue(any('PROBE_COUNT=' in s for s in m.log))
        self.assertTrue(any('Y53.000 E' in s for s in m.log))
        self.assertEqual(m.book['brush'],3)
        self.assertEqual(m.book['runs'][-1]['material'],'PETG')
        with open(m.path) as f:saved=json.load(f)
        self.assertEqual(saved['settings']['second'],150)
        self.assertEqual(saved['settings']['trim'],0)
        self.assertEqual(m.p['second'],150)
        with open(path,'ab') as f:f.write(b';change')
        self.assertFalse(m.valid_file(m.review.report))
        m.cmd_END(m.command())
        self.assertEqual(m.offset,0)

    def test_soak_timeout_and_skip(self):
        m=self.m
        m.p.update(soak=True,window_s=20,soak_min=1,chamber=45)
        m.state['heater_bed'].update(target=100,temperature=100)
        m.state['temperature_sensor Chamber']=dict(temperature=41)
        m.state['temperature_probe btt_eddy']=dict(temperature=73)
        with self.assertRaisesRegex(ValueError,'лимит'):
            m.soak(100,False)
        m.soak(100,True)
        m.state['temperature_sensor Chamber']['temperature']=45
        m.soak(100,False)
        del m.state['temperature_probe btt_eddy']
        with self.assertRaisesRegex(ValueError,'показаний'):
            m.soak(100,False)

    def test_diagnostics(self):
        m=self.m
        m.p.update(guard=True)
        m.area=m.stripe=None
        m.state['bed_mesh']['probed_matrix']=[[0,0,0],[0,.2,0],[0,0,0]]
        with self.assertRaisesRegex(ValueError,'повторная карта'):
            m.scan_bed()
        self.assertEqual(m.info['scans'],2)
        m.book['runs']=[dict(tap=.20,ok=True)]
        m.samples=[0.,0.,0.]
        m.tap_record(0.)
        self.assertIn('warn',m.info)

    def test_fan_roles(self):
        import json
        m=self.m
        m.state['print_stats']=dict(state='standby')
        m.printer.lookup_objects=lambda k:[('fan_generic '+x,None) for x in ('Exhaust','Vent_2','Evenmore')]+[('heater_fan hotend',None),('fan_generic Bad;X',None)]
        self.assertEqual(m.fan_names(),['Evenmore','Exhaust','Vent_2'])
        self.assertEqual(m.assignments(),dict(nevermore='',evenmore='Evenmore',exhaust='Exhaust'))
        mapping=dict(nevermore='Exhaust',evenmore='',exhaust='Vent_2')
        m.cmd_SET(SimpleNamespace(get_int=lambda k:m.rev,error=ValueError,get_command_parameters=lambda:dict(
            REV='0',FANS=json.dumps(mapping).encode().hex().upper())))
        m.persist(m.p,2.)
        with open(m.path) as f:self.assertEqual(json.load(f)['fan_map'],mapping)
        m.p.update(air=True,base_exhaust=90,base_nevermore=75,chamber=45,after_min=2)
        m.info['material']='Общий'
        for name in ['Exhaust','Vent_2']:m.state['fan_generic '+name]=dict(speed=.2)
        m.state['temperature_sensor Chamber']=dict(temperature=46.)
        m.clock.register_timer=lambda fn,t:None
        m.start_air()
        self.assertIn('SET_FAN_SPEED FAN=Vent_2 SPEED=0.300',m.log)
        self.assertIn('SET_FAN_SPEED FAN=Exhaust SPEED=0.750',m.log)
        m.stop_air()
        self.assertIn('SET_FAN_SPEED FAN=Vent_2 SPEED=0.200',m.log)
        self.assertIn('SET_FAN_SPEED FAN=Exhaust SPEED=0.200',m.log)
        m.printer.lookup_objects=lambda k:[('fan_generic Evenmore',None)]
        m.log.clear()
        m.start_air()
        self.assertFalse(m.log)

    def test_invalid_fan_assignments(self):
        import json
        m=self.m
        m.printer.lookup_objects=lambda k:[('fan_generic F',None)]
        m.state['print_stats']=dict(state='standby')
        for bad in ['F','Missing','F\nG28','F SPEED=1',1]:
            mapping=dict(nevermore='F',evenmore=bad,exhaust='')
            with self.assertRaises(ValueError):
                m.cmd_SET(SimpleNamespace(get_int=lambda k:m.rev,error=ValueError,get_command_parameters=lambda:dict(
                    FANS=json.dumps(mapping).encode().hex())))
            self.assertIsNone(m.fan_map)
            self.assertEqual(m.rev,0)

    def test_filter_restore(self):
        m=self.m
        m.p.update(air=True,base_exhaust=90,base_nevermore=75,chamber=45,after_min=2)
        m.info['material']='Общий'
        m.printer.lookup_objects=lambda k:[('fan_generic Exhaust',None),('heater_fan Nevermore',None)][:1]
        m.state['fan_generic Exhaust']=dict(speed=.2)
        m.state['temperature_sensor Chamber']=dict(temperature=46.)
        m.clock.register_timer=lambda fn,t:None
        m.start_air()
        self.assertIn('SET_FAN_SPEED FAN=Exhaust SPEED=0.300',m.log)
        m.after_air()
        self.assertTrue(m.air_state)
        m.clock.monotonic=lambda:121
        m.drive_air()
        self.assertIsNone(m.air_state)
        self.assertEqual(m.log[-1],'SET_FAN_SPEED FAN=Exhaust SPEED=0.200')
        self.assertFalse(any('Nevermore' in l for l in m.log))

    def test_brush_wear(self):
        m=self.m
        m.p['alternate']=True
        m.wipe(contact=False)
        m.wipe(contact=False,test=5)
        self.assertEqual(m.book['brush'],0)
        m.wipe()
        m.wipe()
        self.assertEqual(m.book['brush'],2)
        self.assertGreater(m.book['mm'],65)
        self.assertIn('G1 X116.000 Y354.250 F3000',m.log)
        m.init_cycle()
        self.assertEqual(m.book['brush'],2)

    def test_fail_record(self):
        m=self.m
        m.p.update(soak=True,material=4,abs_soak=True,abs_tap=140)
        with self.assertLogs(level='ERROR'), self.assertRaises(ValueError):
            m.cmd_START(m.command())
        self.assertEqual(m.p['second'],150)
        self.assertFalse(m.book['runs'][-1]['ok'])
        self.assertIn('OFF',m.log)

    def test_cycle(self):
        m=self.m
        m.cmd_START(m.command())
        self.assertIn('SET_KINEMATIC_POSITION Z=4.9570000 SET_HOMED=Z',m.log)
        self.assertIn('BED_MESH_CALIBRATE METHOD=rapid_scan',m.log)
        m.cmd_END(m.command())
        self.assertEqual(sum(l.startswith('SAVE_GCODE_STATE NAME=kpm_brush') for l in m.log),5)
        self.assertEqual(m.pending,2.)
        self.assertEqual(m.offset,0)
        m.p.update(tap=False)
        m.cmd_START(m.command())
        self.assertEqual(m.pending,0)
        self.assertEqual(m.log.count('G1 E2.0000 F120'),1)
    def test_abs_contact(self):
        m=self.m
        m.readings=iter([-.090009908,-.095034627,-.089403753])
        m.p.update(rapid=False,finish=False)
        m.cmd_START(m.command())
        key='SET_KINEMATIC_POSITION Z=5.0900099 SET_HOMED=Z'
        self.assertEqual(m.log.count(key),1)
        self.assertLess(m.log.index(key),m.log.index('BED_MESH_CALIBRATE METHOD=scan'))
        m.cmd_END(m.command())
        self.assertFalse(any(l.startswith('SET_GCODE_OFFSET') for l in m.log))
        self.assertEqual(m.status('gcode_move')['homing_origin'][2],0)
    def test_no_tap(self):
        m=self.m
        m.p.update(tap=False,trim=.05)
        m.cmd_START(m.command())
        self.assertFalse(any(l.startswith(('SET_KINEMATIC_POSITION','SET_GCODE_OFFSET')) for l in m.log))
    def test_trim_only(self):
        m=self.m
        m.p.update(trim=.035)
        m.cmd_START(m.command())
        self.assertEqual(m.offset,.035)
        m.run('SET_GCODE_OFFSET Z=0 MOVE=0')
        m.cmd_END(m.command())
        self.assertEqual(m.status('gcode_move')['homing_origin'][2],0)
    def test_test_does_not_rebase(self):
        m=self.m
        m.state['print_stats']=dict(state='standby')
        m.cmd_TAP_TEST(m.command())
        self.assertFalse(any(l.startswith('SET_KINEMATIC_POSITION') for l in m.log))
    def test_no_force_move(self):
        m=self.m
        del m.state['configfile']['settings']['force_move']
        with self.assertLogs(level='ERROR'),self.assertRaises(ValueError):
            m.cmd_START(m.command())
        self.assertNotIn('G28',m.log)
    def test_block_unsafe_zero(self):
        m=self.m
        m.samples=[.04,.04,.04]
        for x,z,mesh in [(1,5,[]),(175,0,[]),(175,5,[[1]])]:
            m.state['bed_mesh']['mesh_matrix']=mesh
            for key,field in [('toolhead','position'),('gcode_move','gcode_position')]:
                m.state[key][field]=[x,175,z]
            with self.assertRaises(ValueError):m.set_contact_zero(.04)
        self.assertFalse(any(l.startswith('SET_KINEMATIC_POSITION') for l in m.log))
    def test_ignore_failed_rebase(self):
        m=self.m
        run=m.run
        m.run=lambda s: None if s.startswith('SET_KINEMATIC_POSITION') else run(s)
        with self.assertLogs(level='ERROR'),self.assertRaises(ValueError):
            m.cmd_START(m.command())
        self.assertFalse(any(l.startswith('BED_MESH_CALIBRATE') for l in m.log))
        self.assertIn('OFF',m.log)

    def test_empty_klipper_mesh(self):
        m=self.m
        m.readings=iter([-.013172,-.01160,-.006242])
        m.p.update(rapid=False)
        m.cmd_START(m.command())
        key='SET_KINEMATIC_POSITION Z=5.0116000 SET_HOMED=Z'
        self.assertEqual(m.log.count(key),1)
        self.assertLess(m.log.index(key),m.log.index('BED_MESH_CALIBRATE METHOD=scan'))
    def test_status_klipper_mesh(self):
        m=self.m
        for empty in ([],[[]]):
            m.state['bed_mesh']={'mesh_matrix':empty,'probed_matrix':empty}
            messages=[]
            m.cmd_CHECK(SimpleNamespace(respond_info=messages.append))
            self.assertIn('KPM: карта пуста',messages)
            self.assertEqual(m.log,[])
    def test_flat_mesh_is_active(self):
        m=self.m
        for bad in ([[0.]],[[0.,0.],[0.,0.]],None,[[],[]]):
            for key in ('mesh_matrix','probed_matrix'):
                m.state['bed_mesh']=dict(mesh_matrix=[[]],probed_matrix=[[]])
                m.state['bed_mesh'][key]=bad
                with self.assertRaisesRegex(ValueError,'BED_MESH_CLEAR'):
                    m.run_start(m.command())
        self.assertFalse(any(l.startswith(('G28','SET_KINEMATIC','PROBE ')) for l in m.log))
    def test_no_mesh_data(self):
        m=self.m
        m.state['bed_mesh']={}
        with self.assertRaisesRegex(ValueError,'mesh_matrix'):m.mesh_is_clear()
    def test_specific_reasons(self):
        m=self.m
        m.samples=[0.,0.,0.]
        m.state['quad_gantry_level']['applied']=False
        with self.assertRaisesRegex(ValueError,'QGL'):m.set_contact_zero(0.)
        m.state['quad_gantry_level']['applied']=True
        m.state['gcode_move']['homing_origin'][2]=.09501
        with self.assertRaisesRegex(ValueError,'смещение XYZ'):m.set_contact_zero(0.)
        self.assertFalse(any(l.startswith('SET_KINEMATIC') for l in m.log))

    def test_bands_start_and_cleanup(self):
        m=self.m
        m.p.update(trim=.035,z1_on=True)
        cmd=m.command()
        cmd.get_float=lambda k:dict(EXTRUDER=262,BED=100)[k]
        m.cmd_START(cmd)
        self.assertEqual(m.offset,.135)
        self.assertEqual(m.status('gcode_move')['homing_origin'][2],.135)
        self.assertEqual(sum(l.startswith('SET_GCODE_OFFSET ') for l in m.log),1)
        m.cmd_END(m.command())
        self.assertEqual(m.status('gcode_move')['homing_origin'][2],0)
        self.assertEqual(m.offset,0)

    def test_bands_limits(self):
        p=dict(self.m.p,trim=.05,z1_on=True,z1_lo=260,z1_hi=265,
               z2_on=True,z2_lo=235,z2_hi=245,z2_mm=0.)
        validate(p)
        for t,z in [(260,.135),(265,.135),(260.4,.135),(265.1,.05),(240,0),(250,.05)]:
            self.assertEqual(resolve_trim(p,t)[0],z)
        self.assertEqual(resolve_trim(dict(p,tap=False),262)[0],0)
        self.assertEqual(resolve_trim(dict(p,z1_mm=-.025),262)[0],-.025)

    def test_bands_invalid(self):
        p=dict(self.m.p,z1_on=True,z2_on=True,z2_hi=261)
        for patch in [dict(z2_hi=262),dict(z2_hi=270),dict(z1_hi=261),
                      dict(z1_lo=252.5),dict(z1_mm=.151),dict(z1_mm=.132),
                      dict(z2_mm=float('nan')),dict(z1_on=1)]:
            with self.assertRaises(ValueError):
                validate(dict(p,**patch))

    def test_bands_legacy(self):
        old={k:v for k,v in self.m.p.items() if k not in BANDS}
        old.update(trim=.075)
        p=migrate(old)
        validate(p)
        self.assertEqual(resolve_trim(p,262)[0],.075)
        with self.assertRaises(ValueError):
            validate(migrate(dict(old,z1_on=True)))

    def test_preview_readonly(self):
        m=self.m
        m.p.update(z1_on=True,z1_lo=255)
        out=[]
        cmd=m.command()
        cmd.respond_info=out.append
        m.cmd_Z_PREVIEW(cmd)
        self.assertIn('+0.135',out[0])
        self.assertEqual(m.log,[])
        self.assertEqual(m.offset,0.)
        cmd.get_float=lambda k:float('nan')
        with self.assertRaises(ValueError):
            m.cmd_Z_PREVIEW(cmd)

    def test_skip(self):
        for z,approved in [(5,False),(12,False),(298,True)]:
            m=self.m
            m.state['toolhead']['position'][2]=z
            m.state['extruder'].update(temperature=250,target=250)
            m.review.verify=lambda sd:dict(ok=approved, reason='отказ')
            m.active=True
            m.cmd_END(m.command())
            self.assertFalse(any('X50' in l for l in m.log))
            self.assertIn('OFF',m.log)

    def test_tall(self):
        m=self.m
        m.state['toolhead']['position'][2]=230
        m.state['gcode_move']['gcode_position'][2]=230
        m.state['extruder'].update(temperature=250,target=250)
        m.active=True
        m.cmd_END(m.command())
        park=m.log.index('G1 X50.000 F3000')
        self.assertLess(m.log.index('G1 Z5.0000 F300'),park)
        self.assertLess(park,m.log.index('G1 Z15.000 F300'))
        self.assertEqual(m.log.count('SAVE_GCODE_STATE NAME=kpm_brush'),2)

    def file(self,moves):
        return ('; print_sequence = by layer\nPRINT_START BED=100 EXTRUDER=260\nG90\nM83\n'
                'G1 X165 Y155 Z0.2\n'+moves+'\nPRINT_END\n').encode()

    def scan(self,moves):
        return kpm_path.scan(io.BytesIO(self.file(moves)),self.m.p)

    def test_cable_path(self):
        m=self.m
        m.p.update(bx=44,by=354)
        m.state['toolhead']['position']=[300,110,45]
        m.state['gcode_move']['gcode_position']=[300,110,45]
        m.state['extruder'].update(temperature=250,target=250)
        m.active=True
        m.cmd_END(m.command())
        first=m.log.index('G1 X0 F3000')
        self.assertEqual(m.log[first-1:first+6],['M400','G1 X0 F3000','M400',
            'G1 Y354.000 F3000','M400','G1 X44.000 F3000','M400'])
        self.assertFalse(any(l.startswith(('G1 X','G1 Y')) for l in m.log[:first]))
        self.assertEqual(m.log.count('G1 X0 F3000'),1)
        self.assertFalse(any(l.startswith('G28') for l in m.log))
        self.assertIn('G1 X44.000 Y354.000 F3000',m.log[first+6:])
        self.assertLess(first+5,m.log.index('G1 Z15.000 F300'))

    def test_no_x_zero(self):
        m=self.m
        m.state['toolhead']['axis_minimum'][0]=1
        m.state['extruder'].update(temperature=250,target=250)
        m.active=True
        m.cmd_END(m.command())
        self.assertFalse(any(l.startswith(('G1 X','G1 Y')) for l in m.log))
        self.assertIn('OFF',m.log)

    def test_head(self):
        r=self.scan('G1 X75 Y300\nG1 X100 Y330 E1')
        self.assertFalse(r['ok'])
        self.assertIn('голова',r['reason'])

    def test_rear_right_clear(self):
        r=self.scan('G1 X290 Y345\nG1 X310 Y345 E.3')
        self.assertTrue(r['ok'])

    def test_guard_rear(self):
        for k in ('front','by'):
            p=dict(self.m.p)
            p[k]=351.9
            with self.assertRaises(ValueError): validate(p)
            self.assertFalse(kpm_path.scan(io.BytesIO(self.file('G1 X185 E1')),p)['ok'])

    def test_migrate_beam(self):
        old=dict(self.m.p,beam_min=-10,beam_max=20)
        new=migrate(old)
        validate(new)
        self.assertFalse(new['finish'])
        self.assertNotIn('beam_min',new)
        self.assertEqual(new['head_f'],old['head_f'])

    def test_rear_profile(self):
        old=dict(self.m.p,head_b=40)
        new=migrate(old)
        validate(new)
        self.assertEqual(new,self.m.p)
        self.assertIn('head_b',old)
        self.assertEqual(migrate(new),new)

    def test_gap(self):
        self.assertFalse(self.scan('G1 X90 Y317\nG1 X110 E.5')['ok'])
        self.assertTrue(self.scan('G1 X90 Y316\nG1 X110 E.5')['ok'])

    def test_crossing(self):
        self.assertFalse(self.scan('G1 X5 Y330\nG1 X318 Y330 E1')['ok'])

    def test_separate(self):
        r=self.scan('G1 X25 Y100\nG1 X50 Y125 E1\nG1 X300 Y330\nG1 X315 Y340 E1')
        self.assertTrue(r['ok'])
        self.assertEqual(r['bounds'],[25,100,315,340])

    def test_upper_support(self):
        self.assertFalse(self.scan('G1 X190 Y185 E1\nG1 Z100\n;TYPE:Support\nG1 X80 Y325\nG1 Y326 E1')['ok'])

    def test_arc(self):
        self.assertFalse(self.scan('G1 X75 Y300\nG2 X115 Y300 I20 J0 E1')['ok'])

    def test_bad_file(self):
        for m in ['G91\nG1 X35 E1','G1 X150','G1 X140 E2\nUNKNOWN',
                  'G1 X100 Y300 E1\nG92 X200','G1 X120 E.1\n; print_sequence = by object']:
            self.assertFalse(self.scan(m)['ok'])
        for bad in (b'',b'by object'):
            self.assertFalse(kpm_path.scan(io.BytesIO(self.file('G1 X180 E2').replace(b'by layer',bad)),self.m.p)['ok'])

    def test_actual_process(self):
        path=self.m.path+'.gcode'
        data=self.file('G1 X200 Y185 E1')
        with open(path,'wb') as f:f.write(data)
        sd=dict(file_path=path,is_active=True,file_position=data.index(b'PRINT_START'))
        review=kpm_path.Review()
        review.begin(sd,self.m.p)
        review.proc.wait(timeout=8)
        sd['file_position']=data.index(b'PRINT_END')
        self.assertTrue(review.verify(sd)['ok'])
        self.assertFalse(review.verify(dict(sd,file_position=0))['ok'])
        with open(path,'ab') as f:f.write(b';changed')
        self.assertFalse(review.verify(sd)['ok'])

    def test_old_limit(self):
        old={k:v for k,v in self.m.p.items() if k not in kpm_path.DIMS}
        old['limit']=10
        new=migrate(old)
        validate(new)
        self.assertNotIn('limit',new)
        self.assertFalse(new['finish'])
    def test_retry(self):
        m=self.m
        m.readings=iter([.02,.08,.04,.01,.012,.011])
        m.cmd_START(m.command())
        self.assertIn('SET_KINEMATIC_POSITION Z=4.9890000 SET_HOMED=Z',m.log)
    def test_fault(self):
        m=self.m
        m.readings=iter([.6])
        with self.assertLogs(level='ERROR'),self.assertRaises(ValueError):
            m.cmd_START(m.command())
        self.assertIn('OFF',m.log)
        self.assertFalse(m.active)
        self.assertFalse(any('CALIBRATE' in x for x in m.log))
    def test_invalid(self):
        for patch in [dict(first=501),dict(finish=True,head_l=0),dict(trim=float('nan')),
                      dict(tap=True,double=False),dict(cycles=9)]:
            with self.assertRaises(ValueError):validate(dict(self.m.p,**patch))
    def test_timeout(self):
        m=self.m
        m.run=lambda x:None
        m.state['extruder'].update(target=150)
        with self.assertRaisesRegex(ValueError,'тайм-аут'):m.wait(150)
    def test_reference(self):
        self.m.state['configfile']['settings']['bed_mesh'].clear()
        with self.assertRaises(ValueError): self.m.check_tap()
    def native_sensor(self,sensor):
        m=self.m
        m.p.update(sensor=sensor,second=145,trim=.025,tap=True)
        cfg=m.state['configfile']['settings']
        del cfg['probe_eddy_current btt_eddy'],cfg['force_move']
        cfg['cartographer' if sensor==1 else 'beacon']=dict(home_xy_position=[175,175])
        m.g.get_status=lambda t:dict(commands={'CARTOGRAPHER_TOUCH_HOME':{},'BEACON_AUTO_CALIBRATE':{}})
        return m

    def test_cartographer_start(self):
        m=self.native_sensor(1)
        m.cmd_START(m.command())
        touch=m.log.index('CARTOGRAPHER_TOUCH_HOME EXPERIMENTAL_RANDOM_RADIUS=0')
        self.assertLess(m.log.index('QUAD_GANTRY_LEVEL'),touch)
        self.assertLess(touch,m.log.index('BED_MESH_CALIBRATE'))
        self.assertFalse(any(x.startswith(('SET_KINEMATIC_POSITION','PROBE METHOD')) for x in m.log))
        self.assertEqual(m.offset,.025)
        self.assertEqual(m.samples,[])

    def test_beacon_start(self):
        m=self.native_sensor(2)
        m.cmd_START(m.command())
        contact=m.log.index('G28 Z METHOD=CONTACT CALIBRATE=0')
        self.assertLess(m.log.index('QUAD_GANTRY_LEVEL PROBE_METHOD=proximity'),contact)
        self.assertEqual(m.log.count('G28 Z METHOD=PROXIMITY CALIBRATE=0'),2)
        self.assertLess(contact,m.log.index('BED_MESH_CALIBRATE METHOD=beacon PROBE_METHOD=proximity'))
        self.assertFalse(any(x.startswith('SET_KINEMATIC_POSITION') for x in m.log))
        self.assertEqual(m.offset,.025)

    def test_cartographer_reject(self):
        m=self.native_sensor(1)
        m.p['second']=150
        with self.assertRaises(ValueError): m.check()
        m.p['second']=145
        m.g.get_status=lambda t:dict(commands={})
        with self.assertRaises(ValueError): m.check()
        self.assertFalse(m.log)

    def test_beacon_reject(self):
        m=self.native_sensor(2)
        cfg=m.state['configfile']['settings']['beacon']
        cfg.update(home_xy_position=[150,150])
        with self.assertRaises(ValueError):m.check()
        cfg.update(home_xy_position=[175,175],contact_max_hotend_temperature=145)
        with self.assertRaises(ValueError):m.check()
        self.assertFalse(m.log)

    def test_native_disabled(self):
        m=self.native_sensor(2)
        m.p['tap']=False
        m.cmd_START(m.command())
        self.assertIn('BED_MESH_CALIBRATE',m.log)
        self.assertFalse(any('CONTACT' in x or 'TOUCH_HOME' in x for x in m.log))

    def test_hot_eddy_limits(self):
        m=self.m
        notices=[]
        m.g.respond_info=notices.append
        for temp in (110,160,180,181,260):
            m.p['eddy_temp']=temp
            validate(m.p)
            notices.clear()
            m.check()
            self.assertEqual(any('ВНИМАНИЕ' in n for n in notices),temp>180)
        for temp in (109,261,180.5):
            with self.assertRaises(ValueError):validate(dict(m.p,eddy_temp=temp))
        m.state['configfile']['settings']['extruder']['max_temp']=260
        with self.assertRaises(ValueError):m.check()
        self.assertFalse(m.log)

    def test_hot_eddy_cycle(self):
        m=self.m
        m.p.update(eddy_temp=260,first=180,second=150)
        m.cmd_START(m.command())
        heat=m.log.index('M104 S260.00')
        self.assertLess(m.log.index('M104 S150.00'),heat)
        self.assertLess(heat,m.log.index('PROBE METHOD=tap SAMPLES=1'))
        self.assertEqual(m.info['tap_temp'],260)
        self.assertEqual(m.warm,148)
        self.assertEqual(m.clean,179)
        m.log.clear()
        m.cmd_END(m.command())
        self.assertNotIn('M104 S260.00',m.log)
        self.assertIn('M104 S255.00',m.log)
        self.assertIn('M104 S150.00',m.log)

    def test_hot_eddy_profile(self):
        m=self.m
        m.p.update(material=4,abs_tap=240,eddy_temp=150)
        m.cmd_START(m.command())
        self.assertEqual(m.info['tap_temp'],240)
        self.assertIn('M104 S240.00',m.log)
        self.assertEqual(m.p['eddy_temp'],150)
        self.assertEqual(m.p['second'],150)

    def test_hot_eddy_off(self):
        m=self.m
        m.p.update(tap=False,eddy_temp=260,material=4,abs_tap=240)
        m.cmd_START(m.command())
        self.assertNotIn('M104 S260.00',m.log)
        self.assertNotIn('M104 S240.00',m.log)
        self.assertFalse(any('METHOD=tap' in line for line in m.log))

    def test_old_eddy_temperature(self):
        p=dict(self.m.p,second=142)
        del p['eddy_temp']
        self.assertEqual(migrate(p)['eddy_temp'],142)

    def test_hot_clean(self):
        m=self.m
        m.p.update(clean_pct=100,clean2_pct=100)
        m.cmd_START(m.command())
        before=m.log[:m.log.index('PROBE METHOD=tap SAMPLES=1')]
        self.assertEqual(before.count('M104 S255.00'),2)
        self.assertGreater(before.index('M104 S150.00'),max(i for i,v in enumerate(before) if v=='M104 S255.00'))
        self.assertEqual(temperatures(m.p,262)[1],262)
        self.assertEqual(temperatures(m.p,240)[1],240)

    def test_transfer_bounds(self):
        m=self.m
        for z in (0,-1):
            m.p.update(station_z=z,bz=z)
            validate(m.p)
            m.log.clear()
            m.wipe()
            move=m.log.index('G1 Z%.3f F60'%z)
            self.assertLess(m.log.index('G1 X50.000 F3000'),move)
            self.assertLess(move,m.log.index('G1 X82.000 Y355.000 F1200'))
            self.assertIn('G1 Z15.000 F300',m.log)
            m.log.clear()
            m.wipe(contact=False)
            self.assertFalse(any(x.endswith('F60') for x in m.log))
        m.p.update(station_z=-1.001)
        with self.assertRaises(ValueError):m.geometry(m.p)
        with self.assertRaises(ValueError):validate(dict(m.p,station_z=0,by=349,finish=False))

    def test_migrate_transfer(self):
        old=dict(self.m.p,clearance=18)
        del old['station_z'],old['clean2_pct']
        new=migrate(old)
        validate(new)
        self.assertEqual(new['station_z'],18)
        self.assertEqual(new['clean2_pct'],0)

    def test_profile(self):
        p=self.m.p
        self.assertEqual(temperatures(p,260),(150,182))
        self.assertEqual(temperatures(p,240),(139,168))
        self.assertEqual(temperatures(p,205),(119,160))
        self.assertEqual(temperatures(p,255),(148,179))
        self.assertEqual(temperatures(p,320),(150,224))
    def test_end_targets(self):
        m=self.m
        m.p.update(end_second=165)
        m.cmd_START(m.command())
        m.state['extruder'].update(target=240,temperature=239)
        m.log.clear()
        m.cmd_END(m.command())
        self.assertEqual([x for x in m.log if x.startswith('M104')],['M104 S240.00','M104 S165.00'])
        self.assertEqual(m.p['second'],150)

    def test_fixed_end_targets(self):
        m=self.m
        m.p.update(end_hot=False,first=220,end_second=170)
        m.cmd_START(m.command())
        m.log.clear()
        m.cmd_END(m.command())
        self.assertEqual([x for x in m.log if x.startswith('M104')],['M104 S220.00','M104 S170.00'])
        with self.assertRaises(ValueError):validate(dict(m.p,end_second=221))

    def test_end_no_reheat(self):
        m=self.m
        for target in (0,140):
            m.active=True
            m.state['extruder'].update(target=target,temperature=240)
            m.log.clear()
            m.cmd_END(m.command())
            self.assertFalse(any(x.startswith(('M104','G1 X','G1 Y')) for x in m.log))
            self.assertIn('OFF',m.log)

    def test_end_manual_z_and_restart(self):
        m=self.m
        m.p.update(finish=False,trim=.135)
        m.cmd_START(m.command())
        m.run('SET_GCODE_OFFSET Z_ADJUST=0.020 MOVE=0')
        m.log.clear()
        m.cmd_END(m.command())
        self.assertEqual(m.state['gcode_move']['homing_origin'][2],0)
        self.assertIn('SET_GCODE_OFFSET Z=0.0000000 MOVE=0',m.log)
        self.assertFalse(any(x.startswith(('G1 X','G1 Y')) for x in m.log))
        self.assertEqual(m.p['trim'],.135)
        m.readings=iter([.042,.044,.043])
        m.cmd_START(m.command())
        self.assertAlmostEqual(m.state['gcode_move']['homing_origin'][2],.135)

    def test_end_offset_scope(self):
        m=self.m
        origin=m.state['gcode_move']['homing_origin']
        for paired,axes in [(False,'xyz'),(True,'xyz'),(True,'')]:
            m.active=paired
            m.state['toolhead']['homed_axes']=axes
            origin[:]=[1,2,-.08]
            m.cmd_END(m.command())
            self.assertEqual(origin,[1,2,0 if paired else -.08])

    def test_end_migration(self):
        p=dict(self.m.p,second=145)
        del p['end_second'],p['end_hot']
        q=migrate(p)
        self.assertEqual(q['end_second'],145)
        self.assertTrue(q['end_hot'])

    def test_auto_temperatures(self):
        m=self.m
        m.cmd_START(m.command())
        self.assertIn('M104 S179.00',m.log)
        self.assertNotIn('M104 S180.00',m.log)
        m.cmd_END(m.command())
        self.assertIn('M104 S255.00',m.log)
    def test_brush_patterns(self):
        import json,subprocess
        from pathlib import Path
        from kpm.patterns import brush_path
        jobs=[]
        for w,h in [(34,3),(2,6),(15.5,2.7)]:
            for n in range(1,9):
                for mode in range(4):
                    p=dict(self.m.p,pattern=mode,left=0,right=w,margin=0,front=0,back=h)
                    path=brush_path(p,n)
                    self.assertTrue(all(-1e-8<=x<=w+1e-8 and -1e-8<=y<=h+1e-8 for x,y in path))
                    self.assertEqual(len(path),[2*n+1,n+1,25*n+2,24*n+1][mode])
                    jobs.append([[mode,n,w,h],[[x,h-y] for x,y in path]])
        if os.environ.get('KPM_WEB_TEST')=='1':
            app=Path(__file__).parent/'web/app.js'
            js=app.read_text().split('function brushPoints')[1].split('function drawBrush')[0]
            cmd='function brushPoints'+js+"""
            for(const [args,expected] of JSON.parse(require('fs').readFileSync(0,'utf8'))){
              const points=brushPoints(...args)
              if(points.length!==expected.length||points.some(([x,y],i)=>Math.hypot(x-expected[i][0],y-expected[i][1])>1e-7))throw Error(args)
            }"""
            subprocess.run(['node','-e',cmd],input=json.dumps(jobs).encode(),check=True)

    def test_patterns_motion(self):
        from kpm.patterns import brush_path
        m=self.m
        for mode in range(4):
            m.p.update(pattern=mode,cycles=3)
            for contact in (False,True):
                m.log.clear()
                m.wipe(contact=contact)
                points=brush_path(m.p,3)
                xy=[line.split(' F')[0] for line in m.log if line.startswith('G1 X') and ' Y' in line]
                self.assertEqual(xy,['G1 X%.3f Y%.3f'%pt for pt in points])
                self.assertEqual('G1 Z0.500 F60' in m.log,contact)
                self.assertFalse(any(l.startswith('G1 E') for l in m.log))
                self.assertLess(m.log.index('G1 X0 F3000'),m.log.index('G1 Y355.000 F3000'))

    def test_pattern_profile(self):
        old=self.m.p.copy()
        del old['pattern']
        self.assertEqual(migrate(old)['pattern'],0)
        for val in [-1,4,0.5,True]:
            with self.assertRaises(ValueError):validate(dict(old,pattern=val))

    def test_native_brush(self):
        m=self.m
        m.p.update(finish=False,bx=44,by=354,left=85,right=119,front=351,back=354,wz=.75)
        m.bucket()
        m.wipe(cycles=2)
        for expected in ['G1 X44.000 F3000','G1 X87.000 Y354.000 F3000',
                         'G1 Z0.750 F60','G1 X94.500 Y351.000 F2400',
                         'G1 X117.000 Y354.000 F2400']:
            self.assertIn(expected,m.log)
        self.assertFalse(any(l.startswith('G1 E') for l in m.log))
    def test_dry(self):
        self.m.wipe(contact=False)
        self.assertFalse(any(l.startswith(('G1 E','G1 Z0.')) for l in self.m.log))
    def test_bounds(self):
        m=self.m
        for changes in [dict(left=115),dict(front=356),dict(bx=65),dict(clearance=6,wz=5)]:
            with self.assertRaises(ValueError):validate(dict(m.p,**changes))
        m.p['back']=358
        with self.assertRaises(ValueError):m.bucket()
        self.assertFalse(m.log)
    def test_slots(self):
        m=self.m
        m.state['extruder'].update(temperature=240,target=240)
        for _ in range(7):m.wipe(purge=True,retract=2)
        self.assertEqual(m.slot,0)
        self.assertEqual([int(float(l.split()[1][1:])) for l in m.log
                          if l.startswith('G1 X') and 0<float(l.split()[1][1:])<80],
                         [20,40,25,45,30,50,35])
    def test_cold(self):
        with self.assertRaises(ValueError): self.m.wipe(purge=True)
        self.assertFalse(self.m.log)
    def test_migration(self):
        old=dict(self.m.p,preheat=150,cycles=7)
        for k in ['clean_pct','warm_pct','speed','bx','left']:old.pop(k)
        new=migrate(old)
        validate(new)
        self.assertEqual(new['cycles'],7)
        self.assertFalse(new['tap'] or new['finish'])
    def test_web(self):
        m=self.m
        m.state['print_stats']=dict(state='standby')
        cmd=SimpleNamespace(error=ValueError,get_int=lambda k:0,
              get_command_parameters=lambda:dict(REV='0',BX='45',PATTERN='2',CLEAN_PCT='72',FINISH='0'))
        m.cmd_SET(cmd)
        self.assertEqual(m.p['bx'],45)
        self.assertEqual(m.p['pattern'],2)
        self.assertEqual(temperatures(m.p,250)[1],180)
        with self.assertRaises(ValueError):m.cmd_SET(cmd)
    def test_refuse_lowered_file(self):
        m=self.m
        report=self.scan('G1 X180 Y175 Z100\nG1 X200 Y175 E1\nG1 X300 Y175\nG1 Z5')
        self.assertEqual((report['top'],report['end_z']),(100,5))
        self.assertFalse(report['ok'])
        m.review.verify=lambda sd:report
        m.state['extruder'].update(temperature=260,target=260)
        m.active=True
        m.cmd_END(m.command())
        self.assertFalse(any(l.startswith(('G1 X','G1 Y')) for l in m.log))

    def test_live_lower_than_file(self):
        m=self.m
        m.review.verify=lambda sd:dict(ok=True,top=100)
        m.state['extruder'].update(temperature=260,target=260)
        m.active=True
        m.cmd_END(m.command())
        self.assertNotIn('G1 X0 F3000',m.log)
        self.assertIn('текущий Z',m.stage)

    def test_lift_not_confirmed(self):
        m=self.m
        run=m.run
        def shim(s):
            run(s)
            m.state['toolhead']['position'][2]=5
        m.run=shim
        m.active=True
        m.state['extruder'].update(temperature=260,target=260)
        m.cmd_END(m.command())
        self.assertNotIn('G1 X0 F3000',m.log)
        self.assertIn('зазор',m.stage)

    def test_dry_keeps_state(self):
        m=self.m
        m.state['print_stats']=dict(state='standby')
        m.cmd_DRY_RUN(m.command())
        self.assertIn('G1 X0 F3000',m.log)
        self.assertFalse(any(l.startswith(('BED_MESH','OFF','M10','M14','G1 E')) for l in m.log))
        self.assertIn('RESTORE_GCODE_STATE NAME=kpm_brush MOVE=0',m.log)

    def test_no_background_when_disabled(self):
        m=self.m
        m.p.update(finish=False)
        m.review.begin=lambda *_:self.fail('Unexpected background process')
        m.cmd_START(m.command())
        self.assertEqual(len([s for s in m.log if s.startswith('M140 ')]),1)
        self.assertEqual(m.log.count('G1 X0 F3000'),2)
        self.assertEqual(m.log.count('G1 Y355.000 F3000'),2)

    def test_sides_and_cross_platform(self):
        import json,subprocess
        from pathlib import Path
        sides=[({},(70,340)),(dict(side=1,front=-6,back=-3,by=-4),(70,10)),
               (dict(side=2,left=-6,right=-3,bx=-5,by=50,front=80,back=118),(10,70)),
               (dict(side=3,left=353,right=356,bx=354,by=50,front=80,back=118),(340,70))]
        for params,(x,y) in sides:
            for axis in (0,1):
                p=dict(self.m.p,head_rear=30,beam=True,axis=axis,beam_lo=30,beam_hi=30,beam_z=40,**params)
                validate(p)
                data=[];expected=[]
                for a,b,h in [(x,y,1),(175,175,5),(300,340,5),(300,340,80),(345,300,120),(30,70,100)]:
                    g='; print_sequence = by layer\nPRINT_START\nG90\nM83\nG1 X%d Y%d Z%g\nG1 X%d E1\nPRINT_END\n'%(a,b,h,a+1)
                    data.append(g)
                    r=kpm_path.scan(io.BytesIO(g.encode()),p)
                    expected.append([r.get(k) for k in ('ok','top','end_z','bounds')])
                self.assertFalse(expected[0][0])
                self.assertTrue(expected[1][0])
                if os.environ.get('KPM_WEB_TEST')=='1':
                    js=Path(__file__).parent/'tests/compare.cjs'
                    actual=json.loads(subprocess.check_output(['node',str(js)],input=json.dumps(dict(files=data,p=p)).encode()))
                    self.assertEqual(expected,actual)

    def test_beam_clearance(self):
        m=self.m
        m.p.update(beam=True,beam_lo=25,beam_hi=10,beam_z=40)
        def probe(z):
            return self.scan('G1 X245 Y340 Z%.3f\nG1 X265 E1'%z)
        self.assertTrue(probe(35)['ok'])
        self.assertIn('балка',probe(35.5)['reason'])
        self.assertIn('балка',probe(125)['reason'])
        m.p['beam']=False
        self.assertTrue(probe(125)['ok'])
        m.p.update(beam=True,axis=1)
        self.assertIn('балка',self.scan('G1 X95 Y180 Z55\nG1 X100 E1')['reason'])

    def test_left_station_and_paths(self):
        m=self.m
        m.state['toolhead']['axis_minimum'][0]=-10
        m.p.update(head_rear=35,side=2,left=-7,right=-2,front=80,back=118,bx=-5,by=50,waypoint_x=21.,waypoint_y=31.)
        validate(m.p)
        for mode,legs in enumerate([['X21.000','Y50.000','X-5.000'],['Y31.000','X-5.000','Y50.000'],
                                     ['X-5.000 Y50.000'],['X21.000 Y31.000','X-5.000 Y50.000']]):
            m.log.clear()
            m.p.update(approach=mode)
            m.bucket()
            self.assertEqual([s for s in m.log if s.startswith(('G1 X','G1 Y'))],['G1 '+s+' F3000' for s in legs])
        m.wipe()
        self.assertIn('G1 X-2.000 Y82.000 F3000',m.log)
        m.p['head_rear']=0.
        with self.assertRaises(ValueError):validate(m.p)

    def test_profile_catalog(self):
        from kpm import catalog
        import json
        m=self.m
        mat=dict(name='ПЭТГ белый',match='ПЭТГ · 0.4',simple=False,use=False,lo=220,hi=240,own=True,
                 z=.135,tap=145,soak=True,target=34,nevermore=50,evenmore=0,exhaust=-1)
        book=dict(mode=1,rows=[mat,dict(mat,name='Лето',match='',use=True,simple=True,z=.065)])
        catalog.validate(book,m.p)
        hotbook=dict(mode=2,rows=[dict(mat,tap=260)])
        catalog.validate(hotbook,m.p)
        hotp,_=catalog.apply(m.p,hotbook,262)
        self.assertEqual((hotp['eddy_temp'],hotp['second']),(260,150))
        with self.assertRaises(ValueError):catalog.validate(dict(mode=2,rows=[dict(mat,tap=261)]),m.p)
        self.assertEqual(catalog.apply(m.p,book,240,'PETG','ПЭТГ · 0.4')[0]['trim'],.135)
        self.assertEqual(catalog.apply(m.p,book,240,'PLA')[0]['trim'],.065)
        self.assertEqual(catalog.apply(m.p,book,241,'PLA')[0]['trim'],0)
        self.assertEqual(catalog.apply(m.p,dict(book,mode=2),235,'ABS')[0]['second'],145)
        with self.assertRaises(ValueError):
            catalog.validate(dict(book,rows=[dict(mat,use=True),book['rows'][1]]),m.p)
        m.state['print_stats']=dict(state='standby')
        cmd=SimpleNamespace(get_int=lambda k:m.rev,error=ValueError,get_command_parameters=lambda:dict(
            REV='0',CATALOG=json.dumps(book,ensure_ascii=False).encode().hex().upper()))
        m.cmd_SET(cmd)
        with open(m.path) as f:self.assertEqual(json.load(f)['catalog'],book)

    def test_other_probes(self):
        for opt in range(1,7):
            m=self.m
            m.p.update(tap=False,level=2,sensor=opt)
            m.log.clear()
            m.cmd_START(m.command())
            self.assertIn('G28',m.log)
            self.assertIn('BED_MESH_CALIBRATE',m.log)
            self.assertFalse(any('QUAD_GANTRY' in x or 'METHOD=' in x for x in m.log))
            m.cmd_END(m.command())
        m.p['level']=1
        m.state['z_tilt']=dict(applied=True)
        m.home_and_level()
        self.assertIn('Z_TILT_ADJUST',m.log)
        m.p.update(level=3,sensor=7)
        with self.assertRaises(ValueError):m.check()
        m.macros=dict(home='MY_HOME',level='MY_LEVEL',mesh='MY_MESH')
        for key in m.macros.values():m.state['configfile']['settings']['gcode_macro '+key]={}
        m.check()
        m.home_and_level()
        self.assertEqual(m.mesh_command(),'MY_MESH')
        self.assertIn('MY_LEVEL',m.log)

    def test_other_mesh(self):
        from kpm.features import grid
        m=self.m
        p=dict(m.p,ref_x=115.,ref_y=109.,adaptive=True)
        area=grid(p,[40,35,80,75],[15,10,205,202])
        self.assertEqual(area[:4],[30,25,125,119])
        m.p.update(ref_x=115,ref_y=109)
        with self.assertRaises(ValueError):m.check_tap()
        m.state['configfile']['settings']['bed_mesh']['zero_reference_position']=[115,109]
        m.check_tap()
        self.assertEqual(m.machine_data()['ref'],[115,109])

    def test_common_cases(self):
        import json,subprocess,shutil
        from pathlib import Path
        root=Path(__file__).resolve().parent/'tests'
        p=dict(self.m.p)
        files=[]
        results=[]
        for name,moves,expected,*header in json.loads((root/'cases.json').read_text()):
            text=(header or ['; print_sequence = by layer'])[0]+'\nPRINT_START EXTRUDER=260 BED=105\nG90\nM83\n'+moves+'\nPRINT_END\n'
            files.append(text)
            r=kpm_path.scan(io.BytesIO(text.encode()),p)
            self.assertEqual(r['ok'],expected,name)
            results.append([r.get(k) for k in ('ok','top','end_z','bounds')])
        if os.environ.get('KPM_WEB_TEST')=='1':
            actual=json.loads(subprocess.check_output(['node',str(root/'compare.cjs')],
                input=json.dumps(dict(files=files,p=p)).encode()))
            self.assertEqual(results,actual)


    def test_registration_and_profile(self):
        commands={}
        def register(name,fn,**kwargs):
            commands[name]=fn
        g=SimpleNamespace(register_command=register,register_output_handler=lambda cb:None)
        printer=SimpleNamespace(lookup_objects=lambda k:[],lookup_object=lambda name:g,get_reactor=lambda:None,
                                register_event_handler=lambda *a:None)
        config=SimpleNamespace(get_printer=lambda:printer,get=lambda k,d:self.m.path if k=='settings_path' else d,error=ValueError)
        self.m.persist(self.m.p,2.)
        m=PrintManager(config)
        self.assertIn('CLEAN_NOZZLE',commands)
        self.assertIn('KPM_DRY_RUN',commands)
        self.assertIn('KPM_EDDY',commands)
        self.assertIn('KPM_STUDIO',commands)
        self.assertIn('KPM_CANCEL_CAPTURE',commands)
        self.assertIn('KPM_CANCEL_PARK',commands)
        self.assertEqual(len(commands),25)
        state=m.get_status(0)
        self.assertEqual(state['pending'],2.)
        self.assertEqual(state['settings'],self.m.p)
        self.assertEqual(state['version'],'0.22.0')

if __name__=='__main__':unittest.main()
