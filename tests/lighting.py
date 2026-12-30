"""Simulate Klipper status and LED/PWM handlers without physical outputs."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kpm.lighting import Lighting, STATES, ROLES, validate, output

WHITE=(.4,.4,.4,0.)
BLACK=(0.,)*4


class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.mode=0
        self.rgb=[WHITE]*3
        self.pin={'value':.1}
        self.data={'configfile':{'settings':{'neopixel lcd':{},'output_pin beeper':{'pwm':True},
                                             'output_pin lights':{'pwm':True}}},
                   'neopixel lcd':{'color_data':self.rgb},'output_pin lights':self.pin,
                   'print_stats':{'state':'standby'},
                   'heater_bed':{'temperature':20,'target':0},
                   'extruder':{'temperature':20,'target':0}}
        self.hw={'neopixel lcd':NS(led_helper=NS(cmd_SET_LED=self.led)),
                 'output_pin lights':NS(gcrq=NS(send_async_request=lambda v:self.pin.update(value=v))),
                 'gcode_macro QUIET_SHUTDOWN':NS(get_status=lambda t:dict(mode=self.mode))}
        noop=lambda *a:None
        self.m=NS(path=tmp.name+'/settings',active=False,busy=False,stage='',last='',idle=noop,
                  status=self.data.__getitem__,clock=NS(register_timer=noop,monotonic=lambda:0),
                  g=NS(register_command=noop,create_gcode_command=lambda a,b,c:c),
                  printer=NS(lookup_object=self.hw.get,register_event_handler=noop,is_shutdown=lambda:False))
        self.l=Lighting(self.m)
        self.l.ready()
        self.cfg=dict(enabled=True,cool=45,zones=dict(screen=['lcd',3,50],left=['lcd',1,80],
                      right=['lcd',2,80],nozzle=['',1,100],camera=['lights',1,100]),
                      scenes={s:{r:['solid','#ff0000',80,3] for r in ROLES} for s in STATES})
        self.cfg['scenes']['error']['screen'][0]='off'

    def led(self,args):
        self.assertEqual(args['SYNC'],'0')
        self.rgb[int(args['INDEX'])-1]=tuple(float(args[k]) for k in ('RED','GREEN','BLUE','WHITE'))

    def cmd(self,action='SET',rev=0):
        self.l.command(action,NS(get_int=lambda k:rev,error=ValueError,
           get={'STATE':'ERROR','DATA':json.dumps(self.cfg).encode().hex()}.get))

    def test_enable_restore_persistence(self):
        self.l.tick(0)
        self.assertEqual(self.rgb,[WHITE]*3)
        self.cmd()
        self.assertEqual(Lighting(self.m).cfg,self.cfg)
        self.l.tick(1)
        self.assertEqual(self.rgb[2],(.5,0,0,0))
        self.assertEqual(self.pin['value'],.8)
        self.cfg['enabled']=False
        self.assertRaises(ValueError,self.cmd)
        self.cmd(rev=1)
        self.assertEqual(self.rgb,[WHITE]*3)
        self.assertEqual(self.pin['value'],.1)

    def test_save_after_print(self):
        self.m.active=True
        for state in ('standby','printing','paused'):
            self.data['print_stats']['state']=state
            self.assertRaises(ValueError,self.cmd)
        for i,state in enumerate(('complete','cancelled','error')):
            self.data['print_stats']['state']=state
            self.cmd(rev=i)
            self.assertTrue(self.m.active)
            self.assertEqual(self.l.rev,i+1)
        self.assertRaises(ValueError,self.cmd,'TEST',3)

    def test_completed_trial(self):
        self.m.active=True
        self.data['print_stats']['state']='complete'
        self.cmd()
        self.l.tick(0)
        self.cmd('TEST',1)
        self.l.tick(1)
        self.assertEqual(self.rgb[2],BLACK)
        self.l.tick(11)
        self.assertEqual(self.rgb[2],(.5,0,0,0))

    def test_limits(self):
        self.assertNotIn('output_pin beeper',self.l.devices)
        for role,zone in [('camera',['beeper',1,100]),('nozzle',['lcd',3,100]),
                          ('screen',['lcd',4,100]),('screen',['lcd',2,101])]:
            with self.assertRaises(ValueError):
                validate(dict(self.cfg,zones=dict(self.cfg['zones'],**{role:zone})),self.l.devices)

    def test_manual(self):
        self.cmd()
        self.m.busy=True
        self.m.stage='Eddy Tap · серия 1'
        self.l.tick(0)
        self.assertEqual(self.l.state,'tap')
        self.rgb[1]=WHITE
        self.m.stage='Карта стола'
        self.l.tick(1)
        self.assertEqual(self.rgb[1],WHITE)
        self.assertIn('right',self.l.manual)
        self.m.busy=False
        self.data['print_stats']['state']='printing'
        self.l.tick(2)
        self.assertEqual(self.rgb[1],(.8,0,0,0))

    def test_quiet(self):
        self.cmd()
        self.l.tick(0)
        for self.mode in [1,2]:
            self.rgb[:]=[BLACK]*3
            self.pin['value']=0
            self.l.tick(1)
            self.assertRaises(ValueError,self.cmd,'TEST',1)
            self.mode=0
            self.l.tick(2)
            self.assertEqual(self.rgb,[BLACK]*3)
            self.assertEqual(self.pin['value'],0)
            self.cmd('RESUME')
            self.l.tick(3)
            self.assertNotEqual(self.rgb[0],BLACK)

    def test_test(self):
        self.cmd()
        self.l.tick(0)
        self.rgb[2]=WHITE
        self.l.tick(.1)
        self.cmd('TEST',1)
        self.l.tick(1)
        self.assertEqual(self.rgb[2],BLACK)
        self.l.tick(10)
        self.assertEqual(self.rgb[2],WHITE)
        self.assertIn('screen',self.l.manual)

    def test_cooling(self):
        self.cmd()
        self.data['print_stats']['state']='complete'
        for t,state in [(80,'cool'),(45,'cool'),(44,'done')]:
            self.data['extruder']['temperature']=t
            self.l.tick(0)
            self.assertEqual(self.l.state,state)
        self.assertEqual(output(['hot','#00ff00',100,2],100,0,{'hot':(260,260)}),(0,1,0,0))

if __name__=='__main__':
    unittest.main()
