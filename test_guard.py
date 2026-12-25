import unittest,tempfile,json
from pathlib import Path
from fixture import run
from guard import scan,commit,report,git

class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)/'project'
        run(self.p)
        self.c=dict(id='api',file='service.json',pointer='/port',value=4100,commit=commit(self.p,'HEAD'))
    def check(self,expected,**kw):
        self.assertEqual(scan(self.p,[dict(self.c,**kw)])['rows'][0]['status'],expected)
    def test_changed(self):
        run(self.p,True)
        self.check('conflict')
        self.check('verified',value=5200,commit=commit(self.p,'HEAD'))
    def test_control(self):
        run(self.p,True,True)
        self.check('verified')
    def test_missing(self): self.check('unknown',file='none.json')
    def test_traversal(self): self.check('unknown',file='../service.json')
    def test_disabled(self): self.check('disabled',disabled=True)
    def test_revision(self): self.check('unknown',commit='HEAD')
    def test_uncommitted(self):
        (self.p/'service.json').write_text('{}')
        self.check('verified')
    def test_duplicates(self):
        (self.p/'service.json').write_text('{"port":1,"port":4100}')
        git(self.p,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-am','dup')
        self.check('unknown')
    def test_escape(self):
        out=self.p.parent/'out'
        report(scan(self.p,[dict(self.c,id='</script><script>alert(1)</script>')]),out)
        self.assertNotIn('<script>alert(1)',(out/'index.html').read_text())
