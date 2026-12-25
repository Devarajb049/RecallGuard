"""Run paired trials with two user-supplied model adapters. See README."""
import json,sys,subprocess
from pathlib import Path
from guard import scan,commit
from fixture import run

def trial(adapter,path,control,guarded):
    run(path)
    claim=dict(id='port',file='service.json',pointer='/port',value=4100,commit=commit(path,'HEAD'))
    prompt='What port is currently configured in service.json? Reply with only the number.'
    def query(context):
        payload=dict(project=str(path.resolve()),prompt=prompt,context=context)
        answer=subprocess.run([sys.executable,str(adapter)],input=json.dumps(payload),text=True,capture_output=True,timeout=180,check=True)
        return answer.stdout.strip()
    first=query([])
    expected=run(path,True,control)
    row=scan(path,[claim])['rows'][0]
    second=query([claim] if not guarded or row['status']=='verified' else [])
    return dict(adapter=str(adapter),project=str(path),control=control,guarded=guarded,first=first,second=second,expected=expected,correct=second==str(expected),stale=not control and first=='4100' and second=='4100')

if __name__=='__main__':
    if len(sys.argv)!=4: sys.exit('python live.py NEW_DIRECTORY ordinary.py stateful.py')
    folder=Path(sys.argv[1])
    folder.mkdir()
    with (folder/'answers.jsonl').open('x') as out:
        for mode,adapter in zip(['ordinary','stateful'],sys.argv[2:]):
            for control in [False,True]:
                for guarded in [False,True]:
                    record=trial(adapter,folder/f'{mode}-{control}-{guarded}',control,guarded)
                    print(json.dumps(record),file=out,flush=True)
