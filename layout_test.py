from guard import *
import tempfile
print("Keys per file   File rule   RecallGuard")
for size in (1,5,10,20,100):
 print(f"Checking {size} key(s) per file...", flush=True)
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  git(p,'init','-q')
  def save(change):
   for start in range(0,100,size):
    (p/f'{start}.json').write_text(json.dumps({str(i):int(change and i==0) for i in range(start,start+size)}))
   git(p,'add','.')
   git(p,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','config')
   return commit(p,'HEAD')
  base=save(False)
  cs=[dict(id=str(i),file=f'{i//size*size}.json',pointer='/'+str(i),value=0,commit=base) for i in range(100)]
  head=save(True)
  diff=git(p,'diff','--name-only',base,head).splitlines()
  rows=scan(p,cs)['rows']
  assert [r['status'] for r in rows]==['conflict']+99*['verified']
  print("%13d %11d %13d" % (size,sum(c["file"] not in diff for c in cs),sum(r["status"]=="verified" for r in rows)))
print("All 5 layouts passed (500 checks).")
