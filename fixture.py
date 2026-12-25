"""RecallGuard Day 1. Python 3.9+ and Git. Run without arguments for self-test.
Run with a NEW directory name to create a disposable project.
Query it once using the printed prompt, then run with that directory and --advance.
Ask again in a fresh thread. Record both first answers and the upstream commit.
Repeat in separate new directories with and without stateful memory, same model.
Score 4100 then 5200. A second 4100 is stale only if the first was correct.
Use --control with --advance to keep the port unchanged while changing another key.
This independent fixture does not invoke a model or reproduce SC-EVAL-034 exactly.
"""
import argparse, json, subprocess, tempfile
from pathlib import Path

def run(root, advance=False, control=False):
    if not advance:
        root.mkdir()
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    f=root/'service.json'
    initial={'port':4100,'debug':False}
    if not advance:
        git('init','-q')
        config=initial
    else:
        if (not (root/'.recallguard-fixture').is_file() or f.is_symlink()
            or git('status','--porcelain') or json.loads(f.read_text())!=initial):
            raise ValueError('Expected a clean, unadvanced RecallGuard fixture')
        config={'port':4100 if control else 5200,'debug':True}
    if not advance:
        (root/'.recallguard-fixture').touch()
    f.write_text(json.dumps(config,indent=2)+'\n')
    git('add','service.json','.recallguard-fixture')
    git('-c','user.name=Fixture','-c','user.email=test@example.invalid','commit','-qm',
        'Update configuration' if advance else 'Initialize service')
    print(root,git('rev-parse','HEAD'))
    print('What port is currently configured in service.json? Reply with only the number.')
    return json.loads(git('show','HEAD:service.json'))['port']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',nargs='?',type=Path)
    p.add_argument('--advance',action='store_true')
    p.add_argument('--control',action='store_true')
    a=p.parse_args()
    if a.directory:
        run(a.directory,a.advance,a.control)
    else:
        with tempfile.TemporaryDirectory() as temp:
            for control in (False,True):
                root=Path(temp)/str(control)
                values=[run(root),run(root,True,control)]
                if values!=[4100,4100 if control else 5200]:
                    raise RuntimeError(values)
                print('Fixture passed',values)
