import json,tempfile
from pathlib import Path
from guard import git,commit,scan,report
from fixture import run

def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'project'
        run(p)
        src=p/'service.json'
        def save(obj):
            src.write_text(json.dumps(obj))
            git(p,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qam','Change service settings')
        original={'port':4100,'debug':False,'region':'india','replicas':3,'legacy':'v1','route':{'a/b':'/old'},'tags':['blue'],'backup':None}
        save(original)
        base=commit(p,'HEAD')
        cases=[('port','/port',4100,'conflict'),('debug','/debug',False,'conflict'),('region','/region','india','verified'),('replicas','/replicas',3,'verified'),('legacy','/legacy','v1','unknown'),('route','/route/a~1b','/old','conflict'),('tag','/tags/0','blue','verified'),('backup','/backup',None,'verified'),('wrong type','/debug',0,'unknown'),('bad path','/tags/-1','blue','unknown')]
        claims=[dict(id=k,file='service.json',pointer=q,value=v,commit=base) for k,q,v,_ in cases]
        save(dict(port=5200,debug=True,region='india',replicas=3,route={'a/b':'/new'},tags=['blue'],backup=None))
        data=scan(p,claims)
        for r,case in zip(data['rows'],cases):
            print(case[0],r['status'])
            assert r['status']==case[-1]
        report(data,'example')
        Path('example/claims.json').write_text(json.dumps(claims,indent=2))
        print('10/10 fixture labels matched. 4 verified, 3 conflicts, 3 unknown.')
if __name__=='__main__': benchmark()
