"""Install an exact KPM route in a standard Mainsail nginx site. Preview by default."""
import argparse
import datetime
import difflib
import os
from pathlib import Path
import re
import subprocess
import tempfile

BEGIN='# BEGIN KPM managed location'
END='# END KPM managed location'


def location(panel):
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+',str(panel)):
        raise ValueError('Unsupported path')
    return f'''    {BEGIN}
    location = /kpm.html {{
        alias {panel};
        default_type text/html;
        expires -1;
        etag off;
        if_modified_since off;
    }}
    {END}
'''


def edit(text,panel,web,remove=False):
    block=location(panel)
    if BEGIN in text or END in text:
        if text.count(BEGIN)!=1 or text.count(END)!=1 or text.count(block)!=1:
            raise ValueError('Modified KPM block. Inspect manually.')
        return text.replace(block,'') if remove else text
    if remove:
        return text
    clean=re.sub(r'#[^\n]*',lambda m:' '*len(m[0]),text)
    if re.search(r'(?m)^\s*(?:auth_basic|auth_request|allow|deny|satisfy|auth_jwt)\s',clean):
        raise ValueError('Access controls detected. Preserve them manually. See docs/WEB.md.')
    if '/kpm.html' in clean:
        raise ValueError('Existing KPM route. Inspect manually.')
    starts=list(re.finditer(r'(?m)^[ \t]*server\s*\{[ \t]*\n',clean))
    roots=list(re.finditer(r'(?m)^[ \t]*root\s+["\x27]?'+re.escape(str(web))+r'/?["\x27]?\s*;',clean))
    if len(starts)!=1 or len(roots)!=1 or roots[0].start()<starts[0].end():
        raise ValueError('Expected one server with root '+str(web)+'. See docs/WEB.md.')
    pos=starts[0].end()
    return text[:pos]+block+text[pos:]


def update(site,content,run):
    backup=Path('/etc/nginx')/('kpm-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    run('nginx','-t')
    run('cp','-p',str(site),str(backup))
    print('Backup:',backup,flush=True)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8') as f:
        f.write(content)
        f.flush()
        try:
            run('cp',f.name,str(site))
            run('nginx','-t')
            run('systemctl','reload','nginx')
        except BaseException:
            run('cp','-p',str(backup),str(site))
            run('nginx','-t')
            run('systemctl','reload','nginx')
            raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--remove',action='store_true')
    parser.add_argument('--site',default='mainsail',help='File name in /etc/nginx/sites-enabled')
    args=parser.parse_args()
    if os.geteuid()==0 or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*',args.site):
        raise SystemExit('Run as Klipper user. Specify only the site filename.')
    home=Path.home()
    panel=home/'kpm-web/kpm.html'
    web=Path(os.environ.get('MAINSAIL_ROOT',home/'mainsail')).expanduser().absolute()
    if not args.remove and (not panel.is_file() or panel.read_bytes()!=(Path(__file__).resolve().parents[1]/'kpm.html').read_bytes()):
        raise SystemExit('Install this KPM version first. See docs/WEB.md.')
    site=(Path('/etc/nginx/sites-enabled')/args.site).resolve()
    if site.parent not in (Path('/etc/nginx/sites-available'),Path('/etc/nginx/sites-enabled')) or not site.is_file():
        raise SystemExit('Check ls -l /etc/nginx/sites-enabled/ and --site. See docs/WEB.md.')
    if site.stat().st_uid or site.stat().st_mode & 0o022:
        raise SystemExit('Expected a root-owned site without group/other write permission.')
    before=site.read_bytes().decode()
    try:
        after=edit(before,panel,web,args.remove)
    except ValueError as exc:
        raise SystemExit(str(exc))
    if before==after:
        print('No changes')
        return
    print(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),str(site),'KPM')))
    if not args.apply:
        print('Preview only. Review and repeat with --apply.')
        return
    def run(*cmd):
        subprocess.run(['sudo',*cmd],check=True)
    update(site,after,run)
    print('KPM location removed.' if args.remove else 'Check /kpm.html in the browser.')

if __name__=='__main__':
    main()
