"""Klipper owns the hardware limits and all non-Eddy probing macros."""
import re

from .sensors import driver

class Hardware:
    def init_hardware(self,config):
        self.macros={}
        for key in ('home','level','mesh'):
            name=config.get(key+'_macro','').strip().upper()
            if name and (not re.fullmatch('[A-Z_][A-Z_0-9]*',name) or name.startswith(('KPM_','PRINT_'))):
                raise config.error('KPM: недопустимое имя макроса')
            self.macros[key]=name

    def reference_manager(self):
        # No permanent Klipper changes. Require the exact synchronous API.
        try:
            bm=self.printer.lookup_object('bed_mesh')
            mgr=bm.bmc.probe_mgr
            if (callable(bm.get_mesh) and 'zero_ref_pos' in vars(mgr) and
                    mgr.get_zero_ref_pos()==mgr.zero_ref_pos and mgr.zero_ref_pos):
                return mgr
        except (AttributeError,TypeError,KeyError):
            pass
        return None

    def setup_data(self,cfg):
        # Expose only a small allow-list. Keep macros and config text private.
        names={k.lower() for k in cfg}
        found=[n for n,sections in enumerate((
            ('probe_eddy_current',),('cartographer','scanner'),('beacon',),
            (),('bltouch',),(),())) if any(k.split()[0] in sections for k in names)]
        if 'scanner' in names and 'cartographer' not in names:
            brand=str(cfg.get('scanner',{}).get('sensor','')).lower()
            found=[v for v in found if v!=1]
            if brand in ('cartographer','beacon'):
                found.append(1 if brand=='cartographer' else 2)
        hints={}
        if len(found)==1:
            hints['sensor']=found[0]
        if not getattr(self,'macros',{}).get('level'):
            levels=[i for i,k in enumerate(('quad_gantry_level','z_tilt')) if k in names]
            if len(levels)<=1:
                hints['level']=levels[0] if levels else 2
        mesh=cfg.get('bed_mesh',{})
        ref=mesh.get('zero_reference_position')
        if ref and len(ref)==2:
            hints.update(ref_x=ref[0],ref_y=ref[1])
        if getattr(self,'macros',{}).get('home') and getattr(self,'macros',{}).get('mesh'):
            hints['sensor']=7
        if getattr(self,'macros',{}).get('level'):
            hints['level']=3
        eddy=[v for k,v in cfg.items() if k.startswith('probe_eddy_current ')]
        return dict(hints=hints,level_hooks=bool(getattr(self,'macros',{}).get('level')),
                    custom_hooks=bool(getattr(self,'macros',{}).get('home') and getattr(self,'macros',{}).get('mesh')),
                    mesh='bed_mesh' in names,force=bool(cfg.get('force_move',{}).get('enable_force_move')),
                    threshold=bool(len(eddy)==1 and eddy[0].get('tap_threshold')),
                    qgl='quad_gantry_level' in names,tilt='z_tilt' in names,
                    display='display' in cfg,led=any(k.startswith(('neopixel ','dotstar ','led ')) for k in cfg),
                    filament=cfg.get('extruder',{}).get('filament_diameter',1.75),
                    bed_max=cfg.get('heater_bed',{}).get('max_temp'),
                    nozzle=cfg.get('extruder',{}).get('nozzle_diameter'),
                    max_temp=cfg.get('extruder',{}).get('max_temp'))

    def machine_data(self):
        try:
            th=self.status('toolhead')
            cfg=self.status('configfile')['settings']
            mesh=cfg.get('bed_mesh',{})
            probes=[v for k,v in cfg.items() if k.startswith('probe_eddy_current ')]
            offset=[probes[0].get(k+'_offset',0.) for k in 'xy'] if len(probes)==1 else None
            mgr=self.reference_manager()
            supported=bool(mgr and offset and
                list(mgr.zero_ref_pos)==list(mesh.get('zero_reference_position') or []) and
                not any(k.startswith('faulty_region_') and v for k,v in mesh.items()))
            counts=list(mesh.get('probe_count') or [])
            return dict(setup=self.setup_data(cfg),eddy_offset=offset,local_capable=supported,
                        grid=counts*2 if len(counts)==1 else counts,
                        algorithm=mesh.get('algorithm','lagrange').strip().lower(),
                        speed=mesh.get('speed',50.),overshoot=mesh.get('scan_overshoot',0.),
                        lo=list(th['axis_minimum'][:3]),hi=list(th['axis_maximum'][:3]),
                        region=list(mesh.get('mesh_min') or [])+list(mesh.get('mesh_max') or []),
                        ref=mesh.get('zero_reference_position'),kinematics=cfg.get('printer',{}).get('kinematics'))
        except Exception:
            return {}

    def hook(self,key):
        name=getattr(self,'macros',{}).get(key)
        if not name or 'gcode_macro '+name.lower() not in {
                x.lower() for x in self.status('configfile')['settings']}:
            raise self.g.error('KPM: задайте '+key+'_macro в [print_manager] и определите соответствующий gcode_macro')
        return name

    def levelled(self):
        opt=self.p['level']
        return opt>=2 or self.status(('quad_gantry_level','z_tilt')[opt])['applied']

    def home_and_level(self):
        opt=self.p['level']
        custom=self.p['sensor']==7
        sensor=driver(self.p)
        first=self.hook('home') if custom else sensor.home
        if opt==3:
            leveling=self.hook('level')
        else:
            leveling=('QUAD_GANTRY_LEVEL','Z_TILT_ADJUST','')[opt]
        script=[first]
        if leveling:
            script.append(leveling+(sensor.level_args if opt!=3 else ''))
            if opt!=3:
                script.append(first if custom else sensor.rehome)
        self.lab.collecting=True
        try:
            self.run('\n'.join(script+['G90','M400']))
        finally:
            self.lab.collecting=False
        for key,z in (self.info.get('drives') or [{}])[0].items():
            old=[x['drives'][0][key] for x in self.book['runs'][-20:]
                 if x.get('drives') and key in x['drives'][0] and x.get('ok')]
            if len(old)>=3:
                import statistics
                delta=z-statistics.median(old)
                if abs(delta)>.1:
                    self.info.setdefault('drive_alert',{})[key]=round(delta,5)
                    self.g.respond_info('KPM: Z%s delta %+.4f'%(key,delta))
        self.homed()
        if not self.levelled():
            raise self.g.error('KPM: QGL или Z Tilt не применён')
        if not opt:
            self.info['qglTemp']=self.sensor('temperature_sensor Chamber')
            helper=getattr(self.printer.lookup_object('quad_gantry_level'),'retry_helper',None)
            self.info['qgl']=getattr(helper,'current_retry',None)

    def mesh_command(self):
        sensor=self.p['sensor']
        if sensor==7:
            return self.hook('mesh')
        return driver(self.p).mesh
