"""Fake reactor, PWM devices, print telemetry and persisted settings."""
import copy,json,sys,tempfile,unittest
from types import SimpleNamespace as NS
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kpm.sound import Sound,DEFAULT,EVENTS,TONES,validate,allows
from test_kpm import Machine

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        m=self.m=Machine(str(Path(tmp.name)/'kpm.json'))
        self.t=0.
        self.out=[]
        self.device='pwm_cycle_time beeper'
        self.pulse='output_pin buzzer_1'
        m.clock=NS(NEVER=99,pause=lambda t:t,monotonic=lambda:self.t,register_timer=lambda *a:None)
        m.g.register_command=lambda *a,**kw:None
        m.printer.register_event_handler=lambda *a:None
        pin=NS(turn_off_all_heaters=lambda:None,mcu_pin=NS(get_mcu=lambda:NS(estimated_print_time=lambda now:now)),
               _set_pin=lambda t,v,d:self.out.append((t,v,d)),default_cycle_time=.0005,
               gcrq=NS(send_async_request=lambda v:self.out.append(v)))
        m.printer.lookup_object=lambda *a:pin
        m.state['configfile']['settings'].update({self.device:{},self.pulse:dict(pwm=True),
            'output_pin lights':dict(pwm=True),'output_pin beeper_3':dict(pwm=True,shutdown_value=1)})
        m.state.update(print_stats=dict(state='standby'),virtual_sdcard=dict(progress=0),
                       heater_bed=dict(target=0,temperature=30))
        m.eddy=NS(optional=lambda k:m.state.get(k,{}),running=lambda:False)
        s=self.s=m.sound=Sound(m)
        s.ready()
        self.cfg=copy.deepcopy(DEFAULT)
        self.cfg.update(enabled=True,device=self.device)
        self.set_config()
    def cmd(self,**params):
        return NS(get=params.get,get_int=params.get,error=ValueError,respond_info=lambda *a:None)
    def set_config(self):
        self.s.command(self.cmd(REV=self.s.rev,DATA=json.dumps(self.cfg).encode().hex()))
    def run_ticks(self,n=50):
        for i in range(n):
            self.s.tick(self.t)
            self.t+=.05
    def test_allowed_devices(self):
        self.assertEqual(self.s.devices,{self.device:'tone',self.pulse:'pulse'})
        self.cfg['device']='output_pin lights'
        with self.assertRaises(ValueError):self.set_config()
    def test_master(self):
        self.s.command(self.cmd(PLAY='START'))
        self.run_ticks(2)
        self.assertTrue(self.s.pin_on)
        self.s.command(self.cmd(MUTE=1))
        self.assertFalse(Sound(self.m).cfg['enabled'])
        self.assertEqual(self.out[-1][1],0)
        self.out.clear()
        for e in EVENTS:self.s.event(e)
        self.s.command(self.cmd(PLAY='ERROR'))
        self.run_ticks()
        self.assertFalse(self.out)
    def test_each_event_off(self):
        self.cfg.update(events=dict.fromkeys(EVENTS,''),exceptions=['error','retry'])
        self.set_config()
        for e in EVENTS:self.s.event(e)
        self.run_ticks()
        self.assertEqual(self.out,[])
    def test_mute_tone(self):
        self.cfg.update(muted=list(TONES),events=EVENTS)
        self.set_config()
        for e in EVENTS:self.s.event(e)
        for k in TONES:self.s.command(self.cmd(PLAY=k))
        self.run_ticks()
        self.assertFalse(self.out)
    def test_night(self):
        c=dict(self.cfg,night=True,exceptions=['error'])
        for t in (1320,1439,0,479):
            self.assertFalse(allows(c,'BEEP','pause',t))
            self.assertTrue(allows(c,'ERROR','error',t))
            self.assertFalse(allows(dict(c,quiet=True),'ERROR','error',t))
            self.assertFalse(allows(dict(c,muted=['ERROR']),'ERROR','error',t))
        self.assertTrue(allows(c,'BEEP','pause',480))
    def test_night_permissions(self):
        for event,key in EVENTS.items():
            c=validate(dict(self.cfg,night=True,exceptions=[event]))
            self.assertTrue(allows(c,key,event,1380))
            self.assertFalse(allows(c,'BEEP','manual',1380))
            self.assertFalse(allows(c,'',event,1380))
            self.assertFalse(allows(dict(c,muted=[key]),key,event,1380))
            self.assertFalse(allows(dict(c,quiet=True),key,event,1380))
            self.assertFalse(allows(dict(c,enabled=False),key,event,1380))
            self.assertFalse(allows(dict(c,exceptions=[]),key,event,1380))
            self.assertTrue(allows(dict(c,exceptions=[]),key,event,900))
        with self.assertRaises(ValueError):
            validate(dict(self.cfg,exceptions=['unknown']))
    def test_existing_night_config(self):
        self.cfg.update(night=True,exceptions=['error','retry'])
        self.set_config()
        self.assertEqual(Sound(self.m).cfg,self.cfg)
        self.cfg['exceptions'].append('done')
        self.set_config()
        self.assertEqual(Sound(self.m).cfg['exceptions'],['error','retry','done'])
    def test_timing(self):
        self.s.event('start')
        self.run_ticks()
        self.assertEqual(len([v for t,v,d in self.out if v]),4)
        self.assertEqual(self.out[-1][1],0)
        self.assertFalse(self.m.log)
    def test_stop(self):
        self.s.event('start')
        self.s.event('done')
        self.run_ticks(2)
        self.s.command(self.cmd(STOP=1))
        self.run_ticks()
        self.assertEqual(len(self.out),2)
        self.assertTrue(self.s.cfg['enabled'])
    def test_fixed(self):
        self.cfg['device']=self.pulse
        self.set_config()
        self.s.command(self.cmd(PLAY='UP'))
        self.run_ticks()
        self.assertEqual(self.out,[.25,0,.25,0])
    def test_progress(self):
        self.cfg['rules']=[['percent',30,'BEEP'],['layer',2,'BEEP'],['remaining',10,'BEEP']]
        self.set_config()
        self.m.active=True
        self.m.state['print_stats'].update(state='printing',info=dict(current_layer=2),print_duration=60)
        self.m.state['virtual_sdcard']['progress']=.4
        self.run_ticks(100)
        self.assertEqual(sum(bool(v) for t,v,d in self.out),3)
    def test_states(self):
        states=[]
        play=self.s.event
        self.s.event=lambda k:(states.append(k),play(k))
        for state in ('printing','paused','printing','complete','complete'):
            self.m.state['print_stats']['state']=state
            self.s.observe()
        self.assertEqual(states,['pause','resume','done','cool'])
    def test_custom(self):
        self.cfg['custom']={'CUE':[[510,220,110],[740,150,0]]}
        self.set_config()
        self.s.command(self.cmd(PLAY='CUE'))
        self.run_ticks()
        self.assertAlmostEqual(self.out[0][2],1/510)
        self.assertEqual(self.out[-1][1],0)
        for key in ('START','BAD NAME','X\nG28'):
            with self.assertRaises(ValueError):validate(dict(self.cfg,custom={key:[[510,220,0]]}))
    def test_invalid(self):
        for d in (dict(volume=-1),dict(speed=201),dict(rules=[['z',20,'WARN']]),
                  dict(custom={'TEST':[[0,120,0]]}),dict(muted=['OTHER'])):
            with self.assertRaises(ValueError):validate(dict(self.cfg,**d))
        with self.assertRaises(ValueError):self.s.command(self.cmd(REV=0,DATA='00'))
    def test_cycle(self):
        s=self.s
        records=[]
        play=s.event
        s.event=lambda e:(records.append(e),play(e))
        self.m.cmd_START(self.m.command())
        self.m.cmd_END(self.m.command())
        self.assertEqual(records[:8],['prep','heat','warm','level','wipe','wipe','tap','mesh'])
        self.assertIn('start',records)
        self.assertEqual(records[-1],'done')

if __name__=='__main__':unittest.main()
