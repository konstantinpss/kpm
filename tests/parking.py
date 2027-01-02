import os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_kpm import Machine
from kpm.analyzer import Review
from kpm.settings import migrate
from kpm.parking import destination

class ParkingTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.m=m=Machine(str(Path(tmp.name)/'kpm.json'))
        m.active=True
        m.review=Review()
        m.p.update(park=True,finish=False,park_cancel=True,head_f=0)
        m.state['extruder'].update(temperature=240,target=240)
        m.state['print_stats']=dict(state='printing')
        m.state['pause_resume']=dict(is_paused=False)
        m.state['virtual_sdcard']=dict(is_active=True)
        self.file=Path(tmp.name)/'file.gcode'
        self.load()

    def load(self,z=10):
        m=self.m
        data=('; print_sequence = by layer\nPRINT_START BED=90 EXTRUDER=240\nG90\nM83\nG1 X80 Y80 Z0.2\nG1 X85 E1\nG1 Z%g\nG1 X90 E2\nPRINT_END\n'%z).encode()
        self.file.write_bytes(data)
        sd=self.sd=dict(is_active=True,file_path=str(self.file),file_position=data.index(b'PRINT_START'))
        m.sd=lambda **kw:sd
        m.review.begin(sd,dict(m.p,_plan=True))
        m.review.proc.wait(timeout=5)
        m.review.poll()
        sd['file_position']=data.index(b'PRINT_END')
        m.state['toolhead']['position'][:3]=[90,80,z]
        m.state['gcode_move']['gcode_position'][:3]=[90,80,z]

    def finish(self):
        self.m.cmd_END(self.m.command())
        return self.m.info.get('parking',{})

    def xy(self):
        return [v for v in self.m.log if v.startswith(('G1 X','G1 Y'))]

    def test_bucket(self):
        self.assertEqual(self.finish(),dict(ok=True,xy=[50.,355.],z=30.))
        self.assertEqual(self.xy(),['G1 X0.000 F6000','G1 Y355.000 F6000','G1 X50.000 F6000'])
        self.assertLess(self.m.log.index('TURN_OFF_HEATERS'),self.m.log.index(self.xy()[0]))
        self.assertEqual(self.m.pending,2)

    def test_tall(self):
        self.load(200)
        self.assertEqual(self.finish()['z'],205)
    def test_skip(self):
        self.m.p['finish']=True
        self.assertTrue(self.finish()['ok'])
    def test_no_skip(self):
        self.m.p.update(finish=True,park_skip=False)
        self.finish()
        self.assertFalse(self.xy())
    def test_after(self):
        m=self.m
        m.p.update(finish=True,head_f=30,park_after=True)
        self.load(180)
        def wipe(**kw):
            m.state['toolhead']['position'][2]=15
            m.state['gcode_move']['gcode_position'][2]=15
        m.prepare=wipe
        self.assertEqual(self.finish()['z'],185)
    def test_limit(self):
        self.load(298)
        self.assertFalse(self.finish()['ok'])
        self.assertFalse(self.xy())
    def test_changed(self):
        self.file.write_bytes(b'changed')
        self.assertFalse(self.finish()['ok'])
        self.assertFalse(self.xy())
    def test_invalid_position(self):
        self.sd['file_position']-=1
        self.assertFalse(self.finish()['ok'])
        self.assertFalse(self.xy())
    def test_offset(self):
        self.m.state['gcode_move']['homing_origin'][2]=.12
        self.assertFalse(self.finish()['ok'])
        self.assertFalse(self.xy())
    def test_bounds(self):
        self.m.p.update(park_mode=3,park_x=600)
        self.assertFalse(self.finish()['ok'])
        self.assertFalse(self.xy())
    def test_corners(self):
        for i,point in enumerate([(50,355),(5,352),(345,352),(50,355),(345,352)]):
            self.assertEqual(destination(dict(self.m.p,park_mode=i),[0,0],[350,357],[80,80,100,100]),point)
    def test_cancel(self):
        m=self.m
        self.sd['file_position']=self.file.read_bytes().index(b'G1 Z10')
        m.state['gcode_move']['gcode_position'][2]=m.state['toolhead']['position'][2]=.2
        m.cmd_CANCEL_CAPTURE(None)
        self.assertFalse(self.xy())
        m.state['print_stats']['state']='cancelled'
        m.state['virtual_sdcard']['is_active']=False
        m.cmd_CANCEL_PARK(None)
        self.assertEqual(len(self.xy()),3)
        m.cmd_CANCEL_PARK(None)
        self.assertEqual(len(self.xy()),3)
    def test_cancel_without_capture(self):
        m=self.m
        m.state['print_stats']['state']='cancelled'
        m.cmd_CANCEL_PARK(None)
        self.assertFalse(self.xy())
    def test_cancel_from_pause(self):
        m=self.m
        m.state['pause_resume']['is_paused']=True
        m.cmd_CANCEL_CAPTURE(None)
        m.state['print_stats']['state']='cancelled'
        m.state['virtual_sdcard']['is_active']=False
        m.cmd_CANCEL_PARK(None)
        self.assertFalse(self.xy())

    def test_cancel_before_first_extrusion(self):
        self.sd['file_position']=self.file.read_bytes().index(b'G1 X85')
        self.m.cmd_CANCEL_CAPTURE(None)
        self.assertIsNone(self.m.cancel_capture)

    def test_no_homing(self):
        self.m.state['toolhead']['homed_axes']='xy'
        self.finish()
        self.assertFalse(self.xy())

    def test_park_file_without_adaptation(self):
        self.sd['file_position']=self.file.read_bytes().index(b'PRINT_START')
        self.m.p.update(material=0,adaptive=False,line_mode=0)
        import time
        self.m.clock.monotonic=time.monotonic
        self.m.clock.pause=lambda t:time.sleep(.01) or time.monotonic()
        self.assertEqual(self.m.plan_file()['top'],10)

    def test_migration(self):
        old={k:v for k,v in self.m.p.items() if not k.startswith('park')}
        new=migrate(old)
        self.assertFalse(new['park'] or new['park_cancel'])
        self.assertEqual(new['park_speed'],100)
if __name__=='__main__':unittest.main()
