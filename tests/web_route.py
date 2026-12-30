"""Check nginx config edits, rollback and optionally a real local nginx server."""
from pathlib import Path
import os, socket, subprocess, sys, tempfile, time
from urllib.request import urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from kpm_web import edit, update

with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    web=root/'mainsail'
    web.mkdir()
    panel=root/'kpm-web/kpm.html'
    panel.parent.mkdir()
    panel.write_text('standalone KPM')
    base=f'server {{\n    root {web};\n    location / {{ try_files $uri /index.html; }}\n}}\n'
    conf=edit(base,panel,web)
    assert edit(conf,panel,web)==conf
    assert edit(conf,panel,web,True)==base
    for bad in [base.replace('root ', 'deny all;\n root '),base+base,base.replace('root ','#root '),conf.replace('etag off','etag on'),
                base.replace('location /','location = /kpm.html')]:
        try: edit(bad,panel,web)
        except ValueError: pass
        else: raise AssertionError('unsafe edit')
    site=root/'site'
    site.write_text(base)
    calls=[]
    def mock(*args):
        calls.append(args)
        if args[0]=='cp':
            if args[-1]==str(site):
                site.write_text(base if args[1]=='-p' else Path(args[1]).read_text())
        if args[0]=='nginx' and site.read_text()==conf:
            raise RuntimeError('invalid')
    try: update(site,conf,mock)
    except RuntimeError: pass
    assert site.read_text()==base and calls[-1]==('systemctl','reload','nginx')
    if os.getenv('KPM_NGINX'):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        cfg='daemon off; pid nginx.pid; error_log stderr; events {} http { access_log off; client_body_temp_path body; proxy_temp_path proxy; fastcgi_temp_path fast; scgi_temp_path scgi; uwsgi_temp_path uwsgi;\n'
        cfg+=conf.replace('server {',f'server {{\n listen 127.0.0.1:{port};')+'}'
        site.write_text(cfg)
        proc=subprocess.Popen([os.environ['KPM_NGINX'],'-p',d+'/', '-c',str(site),'-e','stderr'])
        try:
            url=f'http://127.0.0.1:{port}/'
            (web/'index.html').write_text('Mainsail')
            for i in range(50):
                try:
                    assert urlopen(url+'abc',timeout=2).read()==b'Mainsail'
                    break
                except OSError: time.sleep(.04)
            else: raise AssertionError('nginx did not start')
            for text in ['standalone KPM','new KPM']:
                response=urlopen(url+'kpm.html?v=1',timeout=2)
                assert response.read().decode()==text
                assert 'text/html' in response.headers['Content-Type']
                assert 'no-cache' in response.headers['Cache-Control']
                (web/'index.html').write_text('updated')
                panel.write_text('new KPM')
            assert urlopen(url+'abc').read()==b'updated'
        finally:
            proc.terminate()
            proc.wait(timeout=5)
print('PASS nginx route and rollback')
