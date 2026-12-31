"""Install immutable copies or link a clean Git checkout for Moonraker."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root=Path(__file__).resolve().parent
home=Path.home()
data=home/'printer_data'
cfg=data/'config'
extras=home/'klipper/klippy/extras'
web=Path(os.environ.get('MAINSAIL_ROOT',home/'mainsail')).expanduser().absolute()
panel=home/'kpm-web'/'kpm.html'
nav=cfg/'.theme/navi.json'
record=data/'.kpm-install.json'
targets={extras/'kpm':'kpm',extras/'print_manager.py':'print_manager.py',
         web/'kpm.html':'kpm.html',panel:'kpm.html',data/'kpm_print.cfg.example':'kpm_print.cfg'}
entry=dict(title='KPM',href='/kpm.html',target='_blank',position=85,
           icon='M4 3H20V6H4ZM6 8H18V14L14 18H10L6 14ZM11 19H13V22H11Z')
legacy=json.loads((root/'scripts/legacy.json').read_text())

def require(ok,reason):
    if not ok:
        raise SystemExit(reason)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory(path,key):
    if key!='kpm':
        return {key:digest(path)}
    files={}
    for f in path.iterdir():
        require(not f.is_symlink(),'Unexpected link: '+str(f))
        if f.name=='__pycache__' and f.is_dir():
            require(all(x.is_file() and not x.is_symlink() and x.suffix=='.pyc'
                        for x in f.iterdir()),'Unexpected cache contents')
            continue
        require(f.is_file() and f.suffix=='.py','Unexpected file: '+str(f))
        files['kpm/'+f.name]=digest(f)
    return files

def present(path):
    return path.exists() or path.is_symlink()

def replace_file(dest,content):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as t:
        temp=Path(t.name)
        t.write(content)
    try:
        temp.chmod(0o600 if dest==record else 0o644)
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)

def cp(src,dest):
    if src.is_symlink():
        dest.symlink_to(os.readlink(src))
    elif src.is_dir():
        shutil.copytree(src,dest,symlinks=True)
    else:
        shutil.copy2(src,dest)

def remove(p):
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif p.is_dir():
        shutil.rmtree(p)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--link',action='store_true',help='Use a Git checkout for Moonraker updates')
    parser.add_argument('--uninstall',action='store_true')
    parser.add_argument('--apply',action='store_true',help='Confirm uninstall after reviewing the plan')
    parser.add_argument('--dry-run',action='store_true')
    a=parser.parse_args()
    require(os.geteuid()!=0,'Run as the Klipper user, without sudo')
    require(not (a.link and a.uninstall),'Choose one mode')
    require((cfg/'printer.cfg').is_file() and extras.is_dir() and
            (a.uninstall or (web/'index.html').is_file()),'Check printer_data, Klipper and MAINSAIL_ROOT')
    require(not panel.parent.is_symlink() and (not panel.parent.exists() or panel.parent.is_dir()),
            'Check ~/kpm-web directory')
    if a.link:
        git=lambda *args:subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
        require(git('rev-parse','--show-toplevel')==str(root) and not git('status','--porcelain'),
                'Use a clean Git checkout for --link')
    require(not record.is_symlink(),'Invalid install record link')
    old=json.loads(record.read_text()) if record.exists() else {}
    if old:
        require(old['web']==str(web),'Set MAINSAIL_ROOT='+old['web'])
    update=os.getenv('UPDATE_KPM')=='1'
    source={}
    plans={}
    for path,key in targets.items():
        src=root/key
        require(not src.is_symlink() and path.absolute()!=src,'Invalid source: '+str(src))
        desired=inventory(src,key)
        source.update(desired)
        if present(path):
            if path==panel:
                require(old.get('independent_panel'), 'Unmanaged file: '+str(path))
            if path.is_symlink():
                require(old.get('linked') and os.readlink(path)==str(Path(old['root'])/key),
                        'Unmanaged link, inspect manually: '+str(path))
                if a.link and os.readlink(path)==str(src):
                    continue
            else:
                found=inventory(path,key)
                require(found and all(h==old.get('hashes',{}).get(k) or
                        (not old and h in legacy.get(k,[])+[desired.get(k)]) for k,h in found.items()),
                        'Unknown or modified installation. Back up and inspect: '+str(path))
                if not a.uninstall and not a.link and found==desired:
                    continue
            require(a.uninstall or update,'Already installed. For upgrades use UPDATE_KPM=1')
        elif a.uninstall:
            continue
        plans[path]=None if a.uninstall else src
    own_nav=old.get('nav',False)
    if os.getenv('KPM_NAV','1')=='1' or a.uninstall and own_nav:
        require(not nav.is_symlink() and not nav.parent.is_symlink(),'Inspect .theme links first')
        entries=json.loads(nav.read_text(encoding='utf-8-sig')) if nav.exists() else []
        require(isinstance(entries,list) and all(isinstance(e,dict) for e in entries),'Invalid navi.json')
        updated=entries.copy()
        if a.uninstall:
            if entry in updated and (own_nav or not old and plans):
                updated.remove(entry)
            elif any(e.get('href')=='/kpm.html' for e in entries):
                print('Custom KPM menu item preserved, inspect .theme/navi.json')
        elif not any(e.get('href')=='/kpm.html' for e in entries):
            updated.append(entry)
            own_nav=True
        elif not old and entry in entries and any(p.exists() for p in targets):
            own_nav=True
        if updated!=entries:
            plans[nav]=(json.dumps(updated,ensure_ascii=False,indent=2)+'\n').encode()
    if a.uninstall:
        if old:
            plans[record]=None
    else:
        info=dict(independent_panel=True,web=str(web),linked=a.link,root=str(root),hashes=source,nav=own_nav)
        if info!=old:
            plans[record]=json.dumps(info,indent=2).encode()
    if not plans:
        print('No changes')
        return
    for p,item in plans.items():
        print('Remove' if item is None else 'Write',p)
    if a.dry_run or a.uninstall and not a.apply:
        print('Preview only. No changes.')
        return
    backup=home/('kpm-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(mode=0o700)
    print('Backup:',backup)
    for name in ('printer.cfg','moonraker.conf','kpm.json','kpm.json.stats','kpm.json.studio','kpm.json.studio.history','kpm.json.studio.checkpoint','kpm.json.studio.previous','kpm.json.lighting','kpm.json.sound','kpm.json.lab','kpm.json.lab.history','voron/print.cfg','voron/nozzle_clean.cfg','print.cfg','eddy.cfg'):
        if (cfg/name).is_file():
            shutil.copy2(cfg/name,backup/name.replace('/','-'))
    saved={}
    for i,p in enumerate(plans):
        prev=backup/(str(i)+'-'+p.name) if present(p) else None
        if prev:
            cp(p,prev)
        saved[p]=prev
    (backup/'changes.json').write_text(json.dumps([dict(path=str(p),previous=f.name if f else None)
                                                    for p,f in saved.items()],indent=2))
    done=[]
    try:
        for p,item in plans.items():
            done.append(p)
            if isinstance(item,bytes):
                replace_file(p,item)
                continue
            remove(p)
            if item is not None:
                if p==panel:
                    panel.parent.mkdir(mode=0o755,exist_ok=True)
                if a.link:
                    p.symlink_to(item)
                elif item.is_dir():
                    p.mkdir()
                    for f in item.glob('*.py'):
                        shutil.copy2(f,p/f.name)
                else:
                    cp(item,p)
    except BaseException:
        for p in reversed(done):
            remove(p)
            if saved[p]:
                cp(saved[p],p)
        raise
    print('KPM removed. Settings preserved.' if a.uninstall else
          'KPM installed. Check configuration and restart Klipper when idle.')
if __name__=='__main__':
    main()
