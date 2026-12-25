"""Run a real two-commit audit without touching the caller's repository."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from guard import git, commit

def demo():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        repo = root / 'service'
        repo.mkdir()
        git(repo, 'init', '-q')
        def save(config):
            (repo/'service.json').write_text(json.dumps(config, indent=2))
            git(repo, 'add', 'service.json')
            git(repo, '-c', 'user.name=Demo', '-c', 'user.email=demo@example.invalid',
                'commit', '-qm', 'Update settings')
            return commit(repo, 'HEAD')
        old = dict(port=4100, region='india', replicas=3, legacy='v1')
        base = save(old)
        claims = [dict(id=k, file='service.json', pointer='/'+k, value=v, commit=base)
                  for k,v in old.items()]
        head = save(dict(port=5200, region='india', replicas=3))
        print('service.json    '+base[:8]+'  ->  '+head[:8])
        print('Port changed. Legacy key removed.')
        def audit():
            (root/'claims.json').write_text(json.dumps(claims))
            subprocess.run([sys.executable,str(Path(__file__).resolve().with_name('guard.py')),
                            'service','claims.json'],cwd=root,check=True,capture_output=True)
            rows = json.loads((root/'review/audit.json').read_text())['rows']
            for r in rows:
                c = r['claim']
                print(f"{c['id']:10} {str(c['value']):8} -> {str(r.get('current','?')):8} {r['status']}")
            return json.loads((root/'review/verified.json').read_text())
        print('\nFirst audit')
        initial = audit()
        assert [c['id'] for c in initial] == ['region','replicas']
        print('\nApprove port 5200 and disable legacy')
        claims[0].update(value=5200,commit=head)
        claims[-1]['disabled']=True
        checked = audit()
        assert [c['id'] for c in checked] == ['port','region','replicas']
        print('\nVerified output')
        print(json.dumps({c['id']:c['value'] for c in checked}))
if __name__=='__main__':
    demo()
