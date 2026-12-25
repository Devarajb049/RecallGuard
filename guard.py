"""Validate structured memories against committed JSON evidence. Python 3.10+."""
import json, subprocess, argparse, sys, re
from pathlib import Path, PurePosixPath

def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE).decode()

def commit(repo,rev):
    return git(repo,'rev-parse','--verify','--end-of-options',rev+'^{commit}').strip()

def unique(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError('duplicate key')
        d[k]=v
    return d

def invalid(x):
    raise ValueError(x)

def read(batch,sha,path):
    if (not isinstance(path,str) or not path.endswith('.json')
            or PurePosixPath(path).is_absolute() or '..' in path.split('/')
            or any(ch in path for ch in ('\\','\n','\r','\0'))):
        raise ValueError('invalid path')
    key = (sha + ':' + path).encode()
    def query(command):
        batch.stdin.write(command + b' ' + key + b'\n')
        batch.stdin.flush()
        header = batch.stdout.readline()
        if not header:
            raise RuntimeError('Git batch mode failed. Check git --version (requires Git 2.36+).')
        fields = header.split()
        if len(fields) != 3 or fields[1] != b'blob':
            raise ValueError('missing or non-blob evidence')
        return int(fields[2])
    size = query(b'info')
    if size > 1048576:
        raise ValueError('unsupported evidence')
    if query(b'contents') != size:
        raise RuntimeError('Git returned inconsistent blob sizes')
    data = batch.stdout.read(size)
    if batch.stdout.read(1) != b'\n':
        raise RuntimeError('Incomplete Git response')
    return json.loads(data.decode(),object_pairs_hook=unique,parse_constant=invalid)

def lookup(obj,pointer):
    if not isinstance(pointer,str) or not pointer.startswith('/') or re.search('~(?![01])',pointer):
        raise ValueError('bad pointer')
    for part in pointer[1:].split('/'):
        key=part.replace('~1','/').replace('~0','~')
        if isinstance(obj,list) and re.fullmatch('0|[1-9][0-9]*',key):
            obj=obj[int(key)]
        elif isinstance(obj,dict): obj=obj[key]
        else: raise KeyError(key)
    if isinstance(obj,(list,dict)): raise ValueError('expected scalar')
    json.dumps(obj,allow_nan=False)
    return obj

def same(x,y):
    return type(x)==type(y) and x==y

def scan(repo,claims):
    head=commit(repo,'HEAD')
    with subprocess.Popen(['git','-C',str(repo),'cat-file','--batch-command'],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as batch:
        return _scan(repo,claims,head,batch)

def _scan(repo,claims,head,batch):
    checked={head}
    cache={}
    def evidence(sha,c):
        key=(sha,c['file'])
        if key not in cache: cache[key]=read(batch,*key)
        return lookup(cache[key],c['pointer'])
    rows=[]
    for c in claims:
        r=dict(claim=c,status='unknown',reason='Missing or invalid evidence')
        rows.append(r)
        try:
            if c.get('disabled'): r.update(status='disabled',reason='Excluded by reviewer'); continue
            base=c['commit']
            if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',base): continue
            if base not in checked:
                if commit(repo,base)!=base: continue
                checked.add(base)
            old=evidence(base,c)
            if not same(old,c['value']):
                r['reason']='Original source does not support claim'
                continue
            now=evidence(head,c)
            if isinstance(now,int) and abs(now)>9007199254740991: raise ValueError()
            r.update(current=now)
            if same(now,old): r.update(status='verified',reason='Matches HEAD')
            else: r.update(status='conflict',reason='Value changed since capture')
        except (ValueError,TypeError,KeyError,IndexError,subprocess.CalledProcessError,RecursionError): pass
    return dict(head=head,rows=rows)

def report(data,out):
    p=Path(out)
    p.mkdir(parents=True,exist_ok=True)
    def save(name,obj):
        (p/name).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf8')
    save('audit.json',data)
    save('verified.json',[r['claim'] for r in data['rows'] if r['status']=='verified'])
    template=Path(__file__).with_name('dashboard.html').read_text(encoding='utf8')
    (p/'index.html').write_text(template.replace('/*DATA*/',json.dumps(data).replace('<',r'\u003c')),encoding='utf8')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('repo')
    a.add_argument('claims')
    a.add_argument('--out',default='review')
    a.add_argument('--strict',action='store_true')
    args=a.parse_args()
    claims=json.loads(Path(args.claims).read_text(encoding='utf8'),object_pairs_hook=unique,parse_constant=invalid)
    if not isinstance(claims,list) or any(not isinstance(c,dict) or not isinstance(c.get('id'),str) or not c['id'] for c in claims) or len({c['id'] for c in claims})!=len(claims):
        a.error('Provide an array of claims with distinct nonempty string IDs')
    data=scan(args.repo,claims)
    report(data,args.out)
    print(Path(args.out)/'index.html')
    sys.exit(2 if args.strict and any(r['status'] in ('unknown','conflict') for r in data['rows']) else 0)
