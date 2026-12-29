"""Install KPM alongside Mainsail without changing active Klipper config."""
import datetime
import json
import os
from pathlib import Path
import shutil
import tempfile

home=Path.home()
base=home/'printer_data/config'
extras=home/'klipper/klippy/extras'
web=Path(os.environ.get('MAINSAIL_ROOT',home/'mainsail')).expanduser()
theme=base/'.theme'
nav=theme/'navi.json'
backup=home/('kpm-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t:
        t.write(data)
    try:
        os.chmod(t.name,0o644)
        os.replace(t.name,path)
    finally:
        Path(t.name).unlink(missing_ok=True)

def main():
    if not ((base/'printer.cfg').is_file() and extras.is_dir() and (web/'index.html').is_file()):
        raise SystemExit('Проверь пути printer_data, klipper и MAINSAIL_ROOT')
    if (extras/'kpm').is_symlink():
        raise SystemExit('Проверь ссылку klippy/extras/kpm')
    plans={extras/p:p.read_bytes() for p in Path('kpm').glob('*.py')}
    plans[extras/'print_manager.py']=Path('print_manager.py').read_bytes()
    plans[web/'kpm.html']=Path('kpm.html').read_bytes()
    plans[home/'printer_data/kpm_print.cfg.example']=Path('kpm_print.cfg').read_bytes()
    if os.environ.get('KPM_NAV','1')=='1':
        if nav.is_symlink() or theme.is_symlink():
            raise SystemExit('Проверь ссылку .theme или установи с KPM_NAV=0')
        entries=json.loads(nav.read_text(encoding='utf-8-sig')) if nav.exists() else []
        if not isinstance(entries,list) or any(not isinstance(i,dict) for i in entries):
            raise SystemExit('Проверь .theme/navi.json или установи с KPM_NAV=0')
        if not any(item.get('href')=='/kpm.html' for item in entries):
            entries.append(dict(title='KPM',href='/kpm.html',target='_blank',position=85,
                icon='M4 3H20V6H4ZM6 8H18V14L14 18H10L6 14ZM11 19H13V22H11Z'))
            plans[nav]=(json.dumps(entries,ensure_ascii=False,indent=2)+'\n').encode()
    changes={}
    for path,content in plans.items():
        if path.is_symlink():
            raise SystemExit('Символическая ссылка '+str(path))
        if path.exists():
            if content==path.read_bytes():
                continue
            if path!=nav and os.environ.get('UPDATE_KPM')!='1':
                raise SystemExit('Файл уже существует '+str(path)+' · для обновления UPDATE_KPM=1')
        changes[path]=content
    if not changes:
        print('Уже установлено')
        return
    backup.mkdir(mode=0o700)
    for name in ('printer.cfg','print.cfg','nozzle_clean.cfg','kpm.json','kpm.json.stats'):
        if (base/name).is_file():
            shutil.copy2(base/name,backup/name)
    manifest=[]
    for i,path in enumerate(changes):
        old=None
        if path.exists():
            old=str(i)+'-'+path.name
            shutil.copy2(path,backup/old)
        manifest.append(dict(path=str(path),previous=old))
    (backup/'changes.json').write_text(json.dumps(manifest,indent=2))
    print('Резервная копия',backup)
    done=[]
    try:
        for record,(path,data) in zip(manifest,changes.items()):
            write(path,data)
            done.append(record)
    except Exception:
        for record in reversed(done):
            path=Path(record['path'])
            if record['previous']:
                write(path,(backup/record['previous']).read_bytes())
            else:
                path.unlink(missing_ok=True)
        raise
    print('KPM 0.10.1 установлен. Проверь CFG по README и перезапусти Klipper.')
if __name__=='__main__':
    main()
