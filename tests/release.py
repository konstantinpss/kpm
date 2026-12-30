"""Run the release script against a disposable Git repository and fake gh."""
from pathlib import Path
import tempfile, subprocess, os
script=Path(__file__).resolve().parents[1]/'scripts/release.sh'
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    def run(*cmd):
        return subprocess.check_output(cmd,cwd=root,text=True).strip()
    run('git','init','-q','-b','main')
    run('git','-c','user.email=test@example.com','-c','user.name=Test','commit','--allow-empty','-qm','seed')
    sha=run('git','rev-parse','HEAD')
    (root/'VERSION').write_text('1.2.3')
    (root/'dist').mkdir()
    for path in ('kpm.html','dist/kpm.html','dist/KPM-1.2.3.zip'):
        (root/path).write_text('data')
    run('bash','-c','cd dist && sha256sum *.zip >KPM-1.2.3.zip.sha256')
    gh=root/'gh'
    gh.write_text("""#!/bin/bash
echo "$*" >> calls
case "$*" in
  *matching-refs*) if [[ $REF ]]; then echo refs/tags/v1.2.3; fi ;;
  *commits/*) echo "$REF" ;;
  "release view"*) [[ $EXISTS == 1 ]] ;;
  *) exit 0 ;;
esac
""")
    gh.chmod(0o755)
    def check(event='workflow_dispatch',ref='refs/heads/main',target='',existing='',fail=False):
        log=root/'calls'
        log.write_text('')
        env=dict(os.environ,PATH=d+':'+os.environ['PATH'],GITHUB_SHA=sha,GITHUB_REPOSITORY='test/kpm',
                 GITHUB_EVENT_NAME=event,GITHUB_REF=ref,REF=target,EXISTS=existing)
        res=subprocess.run(['bash',script],cwd=d,env=env,capture_output=True)
        assert bool(res.returncode)==fail,res
        s=log.read_text()
        assert ('--method POST' in s)==(not target and not fail)
        assert ('release create' in s)==(not existing and not fail)
        if '--method POST' in s: assert 'sha='+sha in s
    check()
    check(target=sha,existing='1')
    check('push','refs/tags/v1.2.3',sha)
    check('push','refs/tags/v0.0.0',fail=True)
    check(ref='refs/heads/dev',fail=True)
    check(target='another',fail=True)
    (root/'dist/KPM-1.2.3.zip').write_text('corrupt')
    check(fail=True)
print('PASS release, retry, mismatch and checksum guards')
