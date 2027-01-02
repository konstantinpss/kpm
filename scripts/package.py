"""Build the printer archive without Git metadata or local settings."""
import hashlib
from pathlib import Path
import zipfile
base=Path(__file__).resolve().parents[1]
version=(base/'VERSION').read_text().strip()
name='KPM-'+version
out=base/'dist'
out.mkdir(exist_ok=True)
target=out/(name+'.zip')
paths=[base/x for x in ('VERSION','LICENSE','CHANGELOG.md','README.md','README_RU.md',
       'CONTRIBUTING.md','SETUP.md','VORON.md','AUTOMATION.md','UNINSTALL.md','UNINSTALL_RU.md',
       'install.py','install.sh','uninstall.sh','print_manager.py','print_kpm.example','cancel_kpm.example',
       'kpm_print.cfg','kpm.html','build_web.py','check_file.py','test_kpm.py','moonraker-kpm.conf.example')]
for pattern in ('screenshots/*.png','kpm/*.py','web/*.js','web/*.json','web/*.css','web/*.html','scripts/*.json',
                'scripts/*.sh','scripts/*.py','tests/*.py','tests/*.cjs','tests/*.json','tests/ANALYSIS_ONLY_*.gcode','docs/*.md'):
    paths.extend(base.glob(pattern))
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for path in sorted(paths):
        assert path.is_file() and not path.is_symlink()
        z.write(path,name+'/'+path.relative_to(base).as_posix())
(out/(target.name+'.sha256')).write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n')
print(target)
