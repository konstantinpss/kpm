import os
import sys
import unittest
import copy
import tempfile
import json
from types import SimpleNamespace
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from test_kpm import Machine
from kpm.studio import Studio, DEFAULT,validate,estimate


class Workshop(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        m=self.m=Machine(tmp.name+'/kpm.json')
        m.g.register_command=lambda *a:None
        m.printer.register_event_handler=lambda *a:None
        m.state['print_stats']=dict(state='standby',filename='part.gcode')
        m.state['virtual_sdcard']=dict(is_active=False)
        m.state['configfile']['settings']['extruder']['nozzle_diameter']=.4
        m.state['heater_bed']['target']=0
        m.studio=self.s=Studio(m)
        self.s.p['track']=True
        self.tip=dict(name='V6',diameter=.4,metal='steel',trim=.135,apply=True)

    def send(self,op,v=None,**args):
        p=dict(ACTION=op,DATA=json.dumps(v).encode().hex(),REV=self.s.rev,**args)
        self.s.command(SimpleNamespace(error=ValueError,get=p.get,get_int=lambda k,d=None,**kw:p.get(k,d),
                                       get_float=p.get,respond_info=lambda x:None))

    def test_roundtrip(self):
        self.send('SAVE',dict(DEFAULT,nozzle='V6',tips=[self.tip]))
        self.assertEqual(Studio(self.m).p,self.s.p)
        self.assertEqual(len(self.s.data['backups']),1)
        self.assertFalse(self.m.log)

    def test_invalid(self):
        for delta in [dict(nozzle='missing'),dict(tasks=[{}]),dict(unknown=True),dict(flow=float('nan')),
                      dict(tips=[self.tip,self.tip]),dict(hidden=['studio']),dict(tips=[dict(self.tip,trim=.151)])]:
            with self.assertRaises(ValueError):
                validate(dict(DEFAULT,**delta))

    def test_cycle(self):
        m=self.m
        m.p.update(material=4,finish=False)
        self.s.p.update(nozzle='V6',tips=[self.tip],boost=True,
                        wipes=[dict(name='ABS',cycles=1,speed=15,pattern=1,retries=0)])
        self.s.data['material']='PLA'
        m.state['print_stats'].update(state='printing',filament_used=1000)
        m.cmd_START(m.command())
        self.assertEqual(m.offset,.135)
        self.assertEqual(self.s.job['brush'],4)
        self.assertEqual(m.p['speed'],40)
        m.cmd_END(m.command())
        m.state['print_stats']['state']='complete'
        self.s.tick(20)
        j=self.s.data['jobs'][0]
        self.assertAlmostEqual(j['kg'],.002982,places=5)
        self.assertEqual(j['state'],'complete')
        self.assertEqual(m.offset,0)
        self.assertEqual(self.s.data['counts']['V6']['jobs'],1)
        self.s.tick(22)
        self.assertEqual(len(self.s.data['jobs']),1)
        self.send('RATE',dict(id=j['id'],note='ok',delta=0,confirmed=True,rating=5))
        self.assertEqual(Studio(m).data['jobs'][0]['rating'],5)

    def test_mismatch(self):
        self.s.p.update(tips=[dict(self.tip,diameter=.6)],nozzle='V6')
        with self.assertLogs(level='ERROR'), self.assertRaisesRegex(ValueError,'diameter'):
            self.m.cmd_START(self.m.command())
        self.assertNotIn('G28',self.m.log)
        self.assertFalse(self.m.active)
        self.assertEqual(self.s.data['jobs'][0]['state'],'error')

    def test_next(self):
        self.send('SELECT',MATERIAL=2)
        self.m.cmd_START(self.m.command())
        self.assertEqual(self.s.job['material'],'PETG')
        self.assertFalse(self.s.selection)

    def test_cancel(self):
        self.m.state['print_stats']['state']='printing'
        self.m.cmd_START(self.m.command())
        self.m.state['print_stats']['state']='cancelled'
        self.s.tick(2)
        self.assertEqual(self.s.data['jobs'][0]['state'],'cancelled')

    def test_forecast(self):
        jobs=[dict(ready=600,initial=20,target=100)]
        self.assertEqual(estimate(jobs,100,28),540)
        self.assertIsNone(estimate(jobs,90,28))
        self.assertIsNone(estimate(jobs,100,28,40))

    def test_service(self):
        self.s.p['tasks']=[dict(name='Rails',unit='kg',limit=4)]
        self.send('SERVICE',dict(name='Rails',note='ok'))
        self.assertEqual(self.s.data['service'][0]['name'],'Rails')

    def test_guards(self):
        self.m.state['print_stats']['state']='printing'
        for op in ('HEAT','WIPE','SELECT','SAVE'):
            with self.assertRaises(ValueError):
                self.send(op)
        self.assertEqual(self.m.log,[])

    def test_preview(self):
        self.s.p.update(nozzle='V6',tips=[self.tip])
        messages=[]
        cmd=self.m.command()
        cmd.respond_info=messages.append
        self.m.cmd_Z_PREVIEW(cmd)
        self.assertIn('+0.135',messages[0])
        self.assertFalse(self.m.log)
        self.m.cmd_START(cmd)
        self.assertEqual(self.m.offset,.135)

    def test_heat(self):
        self.m.printer.lookup_object=lambda *a:None
        with self.assertRaises(ValueError):
            self.send('HEAT',BED=125)
        self.send('HEAT',BED=90)
        self.assertEqual(self.m.log,['M140 S90.00'])
        with self.assertRaises(ValueError):
            self.send('HEAT',BED=60)

    def test_order(self):
        self.s.p.update(after=True,late=True)
        self.m.p['soak']=True
        self.m.soak=lambda *a:self.m.log.append('SOAK')
        self.m.cmd_START(self.m.command())
        self.assertLess(self.m.log.index('M104 S0'), self.m.log.index('SOAK'))
        self.assertLess(self.m.log.index('SOAK'), self.m.log.index('M104 S%d'%self.m.warm))
        self.assertLess(next(i for i,s in enumerate(self.m.log) if s.startswith('QUAD_GANTRY_LEVEL')),self.m.log.index('SOAK'))

    def test_default(self):
        self.s.p=copy.deepcopy(DEFAULT)
        self.m.cmd_START(self.m.command())
        self.m.cmd_END(self.m.command())
        self.assertFalse(self.s.data['jobs'])

if __name__=='__main__':
    unittest.main()
