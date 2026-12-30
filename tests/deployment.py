"""Integration test: all writable printer paths are in a temporary HOME."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    repo=home/'KPM-git'
    env=dict(os.environ,HOME=tmp,MAINSAIL_ROOT=str(home/'mainsail'),KPM_NAV='1',UPDATE_KPM='0')
    def run(*cmd,fail=False):
        result=subprocess.run(cmd,cwd=repo,env=env,capture_output=True,text=True)
        assert bool(result.returncode)==fail,(cmd,result.stdout,result.stderr)
        return result.stdout
    def install(*args,**kw):
        return run(sys.executable,'-B','install.py',*args,**kw)
    shutil.copytree(src,repo,ignore=shutil.ignore_patterns('.git','__pycache__','dist'))
    run('git','init','-q','-b','main')
    run('git','add','.')
    run('git','-c','user.name=Test','-c','user.email=test@example.com','commit','-qm','seed')
    base=home/'printer_data/config'
    nav=base/'.theme/navi.json'
    extras=home/'klipper/klippy/extras'
    panel=home/'mainsail/kpm.html'
    for d in [nav.parent,extras,panel.parent]:d.mkdir(parents=True)
    (panel.parent/'index.html').write_text('Mainsail')
    other=[{'title':'Other','href':'/other'}]
    nav.write_text(json.dumps(other))
    originals={base/'printer.cfg':'[printer]',base/'kpm.json':'{"pending":2}',base/'kpm.json.stats':'{}',
               base/'moonraker.conf':'[server]',extras/'unrelated.py':'# OK'}
    for p,s in originals.items():p.write_text(s)
    independent=home/'kpm-web/kpm.html'
    independent.parent.mkdir()
    independent.write_text('unmanaged')
    install(fail=True)
    assert independent.read_text()=='unmanaged'
    independent.unlink()
    install('--dry-run')
    assert not independent.exists()
    assert not panel.exists()
    install()
    install()
    assert len(json.loads(nav.read_text()))==2
    assert independent.read_bytes()==panel.read_bytes() and not independent.is_symlink()
    # Upgrade an installation recorded before independent pages were introduced.
    manifest=home/'printer_data/.kpm-install.json'
    old=json.loads(manifest.read_text())
    old.pop('independent_panel')
    manifest.write_text(json.dumps(old))
    independent.unlink()
    install()
    assert independent.read_bytes()==panel.read_bytes()
    panel.write_text('custom')
    install('--uninstall','--apply',fail=True)
    assert panel.read_text()=='custom' and (extras/'kpm').is_dir()
    shutil.copyfile(repo/'kpm.html',panel)
    install('--link',fail=True)
    env['UPDATE_KPM']='1'
    install('--link')
    assert panel.is_symlink() and (extras/'kpm').is_symlink()
    assert panel.resolve()==repo/'kpm.html'
    (repo/'kpm.html').write_text('new panel')
    assert panel.read_text()=='new panel'
    assert independent.resolve()==repo/'kpm.html'
    panel.unlink()
    assert independent.read_text()=='new panel'
    run('git','restore','kpm.html')
    install('--link')
    install('--uninstall')
    assert panel.exists()
    run('bash','uninstall.sh','--apply')
    assert not os.path.lexists(panel) and not os.path.lexists(extras/'kpm')
    assert not os.path.lexists(independent)
    assert json.loads(nav.read_text())==other
    assert (repo/'kpm/manager.py').exists()
    assert 'No changes' in install('--uninstall','--apply')
    install()
    install('--uninstall','--apply')
    assert not (extras/'print_manager.py').exists()
    for p,s in originals.items():assert p.read_text()==s
    print('PASS copy / update / link / preview / remove / preserve user data')
