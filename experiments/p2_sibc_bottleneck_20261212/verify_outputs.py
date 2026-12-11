"""Check final bottleneck deliverables and locked selection evidence."""
from __future__ import annotations
import ast,csv,json,hashlib,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
cfg=json.loads((HERE/'CONFIGS.json').read_text())
lock=json.loads((HERE/'RHO_SELECTION.json').read_text())
assert lock['selected_rho']==1.0
for n,h in lock['code_hashes'].items():
 data=(HERE/n).read_bytes().replace(bytes([13,10]),bytes([10]))
 assert hashlib.sha256(data).hexdigest()==h,n
select=list(csv.DictReader((HERE/'RHO_SELECTION_TABLE.csv').open()))
assert any(r['risk']=='0.01' and r['rho']=='0.5' and r['meets_all_criteria']=='False' for r in select)
assert any(r['risk']=='0.01' and r['rho']=='0.25' and r['meets_all_criteria']=='False' for r in select)
history=list(csv.DictReader((HERE/'BOTTLENECK_HISTORY.csv').open()))
assert len(history)==30000
assert len({(r['group'],r['index'],r['risk']) for r in history})==10000
for r in history:
 assert int(r['rho'] in ('1','0.5','0.25'))==1
manifest=json.loads((HERE/'DATA_MANIFEST.json').read_text())
for name,expected in manifest['frozen_inputs'].items():
 q=HERE/name; assert q.exists(),name
 data=q.read_bytes().replace(bytes([13,10]),bytes([10])) if q.suffix in ('.py','.cpp','.json','.csv','.md','.txt') else q.read_bytes()
 assert hashlib.sha256(data).hexdigest()==expected,name
for p in HERE.glob('*.py'):ast.parse(p.read_text(encoding='utf8'),filename=str(p))
for p in HERE.glob('*.md'):
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
  if '://' not in target:assert (p.parent/target).exists(),(p.name,target)
print({'history_rows':len(history),'selection_rows':len(select),'selected_rho':lock['selected_rho'],'independent_confirmation':'not_run'})
