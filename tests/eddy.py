"""Exercise the same KPM_EDDY dispatcher used by Moonraker, without hardware."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_kpm import Machine
from kpm.eddy import Eddy, REQUIRED, TAP, HEIGHT

class Cases(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        m=self.m=Machine(str(Path(d.name)/'kpm.json'))
        self.s=m.state
        self.s.update(print_stats=dict(state='standby'),manual_probe=dict(is_active=False),
                      gcode=dict(commands={c:{} for c in REQUIRED.values() if c not in ('TESTZ','ACCEPT','ABORT')}),
                      probe_accuracy=dict(samples=[[0,0,x] for x in (.02,.03,.01)]))
        self.temp='temperature_probe btt_eddy'
        self.s[self.temp]=dict(temperature=31.,in_calibration=False)
        self.cfg=self.s['configfile']['settings']
        self.cfg[self.temp]=dict(calibration_position=[175,175,1],max_validation_temp=110)
        self.cfg['stepper_z']['endstop_pin']='probe:z_virtual_endstop'
        self.section='probe_eddy_current btt_eddy'
        self.sensor=self.cfg[self.section]
        self.sensor.update(calibrate='points',reg_drive_current=15,y_offset=28.)
        self.s['heater_bed']['target']=0
        self.commands=self.s['gcode']['commands']
        m.g.register_output_handler=lambda cb:None
        old=m.printer.lookup_object
        m.printer.lookup_object=lambda k,*d:SimpleNamespace(get_status=lambda t:self.s[k]) if k in self.s else old(k)
        self.e=m.eddy=Eddy(m)

    def send(self,a,**kw):
        opts=dict(ACTION=a,SESSION=self.e.session,SEQ=self.e.seq,REV=self.m.rev)
        opts.update(kw)
        def number(k,d=None,**bounds):
            v=opts.get(k,d)
            if not bounds.get('minval',-1e9)<=v<=bounds.get('maxval',1e9):
                raise ValueError(k)
            return v
        self.e.run(SimpleNamespace(get=opts.get,get_float=number,get_int=number))

    def test_discovery(self):
        self.assertEqual(self.e.status()['chip'],'btt_eddy')
        self.assertEqual(self.e.status()['offsets'],[0.,28.])
        self.assertEqual(self.e.status()['current'],15)
        self.assertFalse(self.e.status()['enabled'])
        self.cfg['probe_eddy_current extra']={}
        self.assertEqual(self.e.status(),{})
        with self.assertRaises(ValueError):self.send('HOME')
    def test_idle_only(self):
        for state in ('printing','paused'):
            self.s['print_stats']['state']=state
            with self.assertRaises(ValueError):self.send('HOME')
        self.s['print_stats']['state']='standby'
        self.s['virtual_sdcard']={'is_active':True}
        with self.assertRaises(ValueError):self.send('HEAT',BED=60,HOT=150)
        self.s['virtual_sdcard']['is_active']=False
        self.m.active=True
        with self.assertRaises(ValueError):self.send('CENTER')
        self.assertFalse(self.m.log)
    def test_stale(self):
        for kv in [dict(REV=1),dict(SESSION='dead'),dict(SEQ=10)]:
            with self.assertRaises(ValueError):self.send('HOME',**kv)
        self.commands.pop(TAP)
        with self.assertRaises(ValueError):self.send('GUESS')
        self.m.p['sensor']=1
        with self.assertRaises(ValueError):self.send('HOME')
        self.assertFalse(self.m.log)
    def test_first(self):
        self.sensor.pop('calibrate')
        self.s['toolhead']['homed_axes']=''
        with self.assertRaises(ValueError):self.send('HOME')
        with self.assertRaises(ValueError):self.send('DRIVE')
        self.send('DRIVE',MANUAL=1)
        self.assertEqual(self.m.log,['LDC_CALIBRATE_DRIVE_CURRENT CHIP=btt_eddy'])
        with self.assertRaises(ValueError):self.send('PAPER')
    def test_position(self):
        self.m.p['ref_y']=340
        with self.assertRaises(ValueError):self.send('CENTER')
        self.m.p['ref_y']=175
        self.s['bed_mesh']['mesh_matrix']=[[1]]
        with self.assertRaises(ValueError):self.send('CENTER')
        self.s['bed_mesh']['mesh_matrix']=[[]]
        self.s['gcode_move']['homing_origin'][2]=.135
        with self.assertRaises(ValueError):self.send('CENTER')
        self.assertFalse(self.m.log)
    def test_confirm(self):
        self.s['extruder'].update(temperature=200,target=200)
        with self.assertRaises(ValueError):self.send('GUESS')
        self.send('GUESS',HOT_OK=1)
        self.assertIn(TAP+' TAP=guess',self.m.log)
    def test_order(self):
        with self.assertRaises(ValueError):self.send('VERIFY')
        for a in ('GUESS','REFINE','VERIFY'):
            self.send(a)
            self.assertEqual(self.e.phase,a)
        self.assertEqual([x for x in self.m.log if x.startswith(TAP)],[TAP+' TAP='+v for v in ('guess','refine','verify')])
        self.assertEqual(self.m.log.count('G1 Z5.0000 F300'),3)
        self.assertNotIn('SAVE_CONFIG',self.m.log)
    def test_thermal(self):
        with self.assertRaises(ValueError):self.send('DRIFT',TARGET=33,STEP=2)
        self.send('DRIFT',TARGET=56,STEP=2)
        self.assertIn('TEMPERATURE_PROBE_CALIBRATE PROBE=btt_eddy TARGET=56 STEP=2',self.m.log)
        self.s[self.temp]['in_calibration']=True
        self.send('COMPLETE')
        self.assertIn('TEMPERATURE_PROBE_COMPLETE',self.m.log)
    def test_manual(self):
        self.send('PAPER')
        self.assertIn(HEIGHT+' CHIP=btt_eddy',self.m.log)
        self.s['manual_probe']['is_active']=True
        self.commands.update(TESTZ={},ACCEPT={},ABORT={})
        with self.assertRaises(ValueError):self.send('CENTER')
        with self.assertRaises(ValueError):self.send('STEP',DZ=-5)
        with self.assertRaises(ValueError):self.m.cmd_START(self.m.command())
        self.send('STEP',DZ=-.005)
        self.send('ACCEPT')
        self.assertEqual(self.m.log[-2:],['TESTZ Z=-0.005','ACCEPT'])
        with self.assertRaises(ValueError):self.send('ABORT')
    def test_contact(self):
        self.send('CONTACT')
        self.assertIn(HEIGHT+' CHIP=btt_eddy MANUAL_METHOD=tap',self.m.log)
    def test_results(self):
        for dist in (3,4,5):self.send('TEST',DIST=dist,COUNT=3,TAP=1)
        self.assertEqual([r['dist'] for r in self.e.rows],[3,4,5])
        self.assertAlmostEqual(self.e.rows[0]['spread'],.02)
        self.assertAlmostEqual(self.e.rows[0]['mean'],.02)
        self.assertIn('PROBE_ACCURACY METHOD=tap SAMPLES=3 SAMPLE_RETRACT_DIST=4.000',self.m.log)
        with self.assertRaises(ValueError):self.send('TEST',DIST=0,COUNT=3)
    def test_legacy_samples(self):
        del self.s['probe_accuracy']
        run=self.m.run
        def emit(script):
            run(script)
            if script.startswith('PROBE_ACCURACY'):
                for z in (-.001,.002,.003):
                    self.e.capture('// probe: at 175.000,175.000 bed will contact at z=%.6f'%z)
                self.e.capture('// probe accuracy results: maximum 0.003000')
        self.m.run=emit
        self.send('TEST',DIST=4,COUNT=3,TAP=1)
        self.assertEqual(self.e.rows[0]['values'],[-.001,.002,.003])
        self.m.run=run
        with self.assertRaises(ValueError):self.send('TEST',DIST=4,COUNT=3,TAP=1)
        self.assertEqual(len(self.e.rows),1)
    def test_pending(self):
        conf=self.s['configfile']
        conf.update(save_config_pending=True,save_config_pending_items={self.section:dict(tap_threshold=2),'other':{'password':'test'}})
        with self.assertRaises(ValueError):self.send('SAVE')
        self.assertNotIn('password',str(self.e.status()))
        del conf['save_config_pending_items']['other']
        self.send('SAVE')
        self.assertEqual(self.m.log,['TURN_OFF_HEATERS','SAVE_CONFIG'])
    def test_heaters(self):
        with self.assertRaises(ValueError):self.send('HEAT',HOT=240,BED=125)
        self.send('HEAT',HOT=150,BED=90)
        self.assertEqual(self.m.log[-2:],['M140 S90','M104 S150'])
        self.send('OFF')
        self.assertEqual(self.m.log[-1],'TURN_OFF_HEATERS')

if __name__=='__main__':unittest.main()
