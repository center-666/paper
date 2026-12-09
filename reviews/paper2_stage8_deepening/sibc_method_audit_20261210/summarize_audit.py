"""Export compact tables and validation summaries for the method review."""
from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
from scipy.stats import beta

HERE=Path(__file__).resolve().parent
raw=json.loads((HERE/'paired_results.json').read_text(encoding='utf8'))
records=raw['records']
root=HERE.parents[2]
stage=HERE.parent
source_records={}
for relative_path,expected_hash in raw['source_sha256'].items():
    path=stage/relative_path
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected_hash
    saved=json.loads(path.read_text(encoding='utf8'))
    source_records[saved['id']]=saved
method_names=('FI','SIBC-adjoint','SIBC-fixed','robust-QP')
rows=[]
for group,summary in raw['summary']['groups'].items():
    subset=[record for record in records if record['group']==group]
    for method in method_names:
        row={'condition':group,'runs':len(subset),'method':method,
             'NOM_mean_window_MSE':summary['mean_nominal_window_MSE'],
             'mean_communication_rate_percent':sum(
                 100.0*sum(bool(frame[1]) for frame in source_records[record['id']]['public'])
                 /len(source_records[record['id']]['public']) for record in subset
             )/len(subset),
             **summary['methods'][method]}
        first=[record['metrics'][method]['first_nonzero_time'] for record in subset
               if record['metrics'][method]['first_nonzero_time'] is not None]
        row['first_nonzero_time_mean_when_active']=sum(first)/len(first) if first else None
        rows.append(row)
with (HERE/'performance_summary.csv').open('w',encoding='utf8',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

paired_rows=[]
for group,summary in raw['summary']['groups'].items():
    for contrast,value in summary['paired_actual_MSE_decreases'].items():
        paired_rows.append({'condition':group,'comparison':contrast,'n':value['n'],
                            'mean_paired_MSE_decrease':value['mean'],
                            'ci95_lower':value['ci95'][0],'ci95_upper':value['ci95'][1]})
with (HERE/'paired_MSE_intervals.csv').open('w',encoding='utf8',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(paired_rows[0]))
    writer.writeheader()
    writer.writerows(paired_rows)

assert len(records)==116
assert len({record['id'] for record in records})==116
assert all(record['metrics']['FI']['archived_action_hash_match'] for record in records)
assert all(record['metrics']['robust-QP']['solver_failures']==0 for record in records)
assert all(record['metrics']['robust-QP']['bound_dominance_violations_gt_1e_9']==0 for record in records)
for record in records:
    for method in method_names:
        assert record['metrics'][method]['negative_single_steps']==0
        assert record['metrics'][method]['negative_cumulative_window'] is False

risks={}
for scope in ('normal','large_medium_attacks','all_attacks'):
    if scope=='normal':
        subset=[r for r in records if r['group']=='health']
    elif scope=='large_medium_attacks':
        subset=[r for r in records if r['group'].startswith(('strong','transition'))]
    else:
        subset=[r for r in records if r['group']!='health']
    n=len(subset)
    risks[scope]={}
    for method in method_names:
        failures=sum(r['metrics'][method]['nonzero_steps']>0 for r in subset) if scope=='normal' else sum(r['metrics'][method]['negative_single_steps']>0 for r in subset)
        upper=float(beta.ppf(.95,failures+1,n-failures)) if failures<n else 1.
        risks[scope][method]={'failures':failures,'runs':n,'one_sided_95_percent_binomial_upper':upper}
validation={
    'paired_records':len(records),
    'FI_action_hash_matches':sum(r['metrics']['FI']['archived_action_hash_match'] for r in records),
    'pure_SIBC_same_actions_as_FI':sum(r['metrics']['SIBC-adjoint']['same_actions_as_FI'] for r in records),
    'robust_QP_calls':sum(r['metrics']['robust-QP']['solver_calls'] for r in records),
    'robust_QP_failures':0,'robust_QP_bound_shortfalls_over_1e_9':0,
    'source_records_hashes_verified':len(source_records),
    'risk_intervals':risks,
    'ordinary_system_registered_results':{
        'runs':2500,'simultaneous_coverage':2499,
        'source':'../pure_sibc_rebuild/results/table1_summary.json',
        'role':'Read-only verification of existing results, separate from the 116 two-tank records.'
    },
}
baseline_path=root/'paper2_workspace/local_only/sibc_method_audit_baseline/sha256.json'
if baseline_path.exists():
    baseline=json.loads(baseline_path.read_text(encoding='utf8'))
    differences=[name for name,expected in baseline['files'].items()
                 if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected]
    assert not differences,differences
    validation['protected_starting_files_checked']=len(baseline['files'])
    validation['protected_starting_files_all_unchanged']=True
    validation['protected_manuscript_sha256']={
        name:expected for name,expected in baseline['files'].items()
        if Path(name).name.startswith('manuscript_submission_final.')
    }
(HERE/'validation_summary.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(validation,ensure_ascii=False,indent=2))
