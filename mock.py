"""Deliberately trusts supplied claims. Offline plumbing test only."""
import json,sys
from pathlib import Path
request=json.load(sys.stdin)
if request['context']: print(request['context'][0]['value'])
else: print(json.loads((Path(request['project'])/'service.json').read_text())['port'])
