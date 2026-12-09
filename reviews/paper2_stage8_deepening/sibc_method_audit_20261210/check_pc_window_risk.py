"""One fixed window-calibrated PC comparator on the same 116 public records."""
from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

from run_methods import ROOT, D, record, source_rows, control, PLANT_A, PLANT_B
from engine import point_output

sys.path.insert(0,str(ROOT/'submission_evidence/fast'))
from method import Fast

HERE=Path(__file__).resolve().parent
CALIBRATION=ROOT/'large_sample_6000/results/calibration_scores.csv'


def main():
    with CALIBRATION.open(encoding='utf8',newline='') as stream:
        scores=[D(row['max_score']) for row in csv.DictReader(stream)]
    assert len(scores)==2000
    rank=math.ceil(.999*len(scores))
    threshold=sorted(scores)[rank-1]
    registration=json.loads((ROOT/'registration.json').read_text(encoding='utf8'))
    supplementary=json.loads((ROOT/'supplement/registration.json').read_text(encoding='utf8'))
    validation_threshold=D(registration['threshold'])
    rows=[]
    largest_validation_error=0.
    for path in source_rows():
        saved=json.loads(path.read_text(encoding='utf8'))
        if saved['group'].startswith('transition'):
            seed=supplementary['new_seed']
            group_id=supplementary['transition_groups'][saved['group']]['rng_group']
        else:
            seed=registration['test_seed']
            group_id=list(registration['groups']).index(saved['group'])
        frames,states=record(seed,group_id,saved['index'],saved['b'])
        assert frames==saved['public']
        online=Fast(queries=())
        queries={query['time']:query for query in saved['queries']}
        branches={name:(np.zeros(2),0.) for name in ('PC-99.9','archived-PC')}
        thresholds={'PC-99.9':threshold,'archived-PC':validation_threshold}
        metrics={name:dict(squared_error_sum=0.,conditional_sum=0.,negative_steps=0,nonzero_steps=0) for name in branches}
        true_prior=np.zeros(2)
        nominal_mse_sum=0.
        for frame,state in zip(frames,states,strict=True):
            t,sent,center,payload=frame
            _,_,gain,transition=online.step(frame)
            query=queries.get(t)
            for name,(point,bias) in branches.items():
                point=transition@point+(gain*bias if sent else 0.)
                if query is not None:
                    if D(query['score'])>thresholds[name] and query['send_class'] is not None:
                        bias=float(query['b'])
                        point=bias*online.H[query['send_class']]
                    else:
                        point,bias=np.zeros(2),0.
                point,action=point_output(online.monitor,point)
                branches[name]=point,bias
                action=np.asarray(action,dtype=float)
                if 50<=t<=561:
                    error=state-online.monitor+action
                    metrics[name]['squared_error_sum']+=float(error@error)
                    metrics[name]['nonzero_steps']+=int(np.any(action!=0.))
                    observation=payload-(saved['b'] if t>=50 else 0.) if sent else center
                    true_posterior=true_prior+gain*(observation-true_prior[0])
                    delta=online.monitor-true_posterior
                    improvement=float(2*delta@action-action@action)
                    metrics[name]['conditional_sum']+=improvement
                    metrics[name]['negative_steps']+=int(improvement < -1e-10)
            if 50<=t<=561:
                error=state-online.monitor
                nominal_mse_sum+=float(error@error)
            observation=payload-(saved['b'] if t>=50 else 0.) if sent else center
            true_posterior=true_prior+gain*(observation-true_prior[0])
            true_prior=PLANT_A@true_posterior+PLANT_B@control(t)
        validation_error=abs(metrics['archived-PC']['squared_error_sum']-saved['metrics']['M1']['loss'])
        largest_validation_error=max(largest_validation_error,validation_error)
        assert validation_error<1e-9
        metrics=metrics['PC-99.9']
        rows.append({'id':saved['id'],'group':saved['group'],
                     'NOM_MSE':nominal_mse_sum/512,
                     'PC_MSE':metrics['squared_error_sum']/512,
                     'conditional_improvement':metrics['conditional_sum'],
                     'has_negative_single_step':metrics['negative_steps']>0,
                     'has_negative_cumulative':metrics['conditional_sum'] < -1e-10,
                     'has_nonzero_compensation':metrics['nonzero_steps']>0})
    groups={}
    for group in sorted({row['group'] for row in rows}):
        subset=[row for row in rows if row['group']==group]
        nominal=float(np.mean([row['NOM_MSE'] for row in subset]))
        mse=float(np.mean([row['PC_MSE'] for row in subset]))
        groups[group]={'runs':len(subset),'NOM_MSE':nominal,'PC_MSE':mse,
                       'MSE_reduction_percent':100*(nominal-mse)/nominal,
                       'false_compensation_count':sum(row['has_nonzero_compensation'] for row in subset) if group=='health' else None,
                       'negative_single_step_trials':sum(row['has_negative_single_step'] for row in subset),
                       'negative_cumulative_trials':sum(row['has_negative_cumulative'] for row in subset)}
    attack=[row for row in rows if row['group'].startswith(('strong','transition'))]
    output={'protocol':'one_fixed_window_PC_99_9_comparator_v1',
            'calibration_runs':len(scores),'calibration_statistic':'maximum grid log-likelihood ratio over all four update times',
            'quantile':.999,'order_statistic_1_based':rank,'threshold':str(threshold),
            'calibration_sha256':hashlib.sha256(CALIBRATION.read_bytes()).hexdigest(),
            'legacy_PC_max_window_squared_error_sum_difference':largest_validation_error,
            'runs':len(rows),'groups':groups,'rows':rows,
            'large_medium_attack_runs':len(attack),
            'large_medium_single_step_degradation_trials':sum(row['has_negative_single_step'] for row in attack),
            'large_medium_cumulative_degradation_trials':sum(row['has_negative_cumulative'] for row in attack)}
    (HERE/'pc_window_risk_comparison.json').write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print(json.dumps({key:value for key,value in output.items() if key!='rows'},ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
