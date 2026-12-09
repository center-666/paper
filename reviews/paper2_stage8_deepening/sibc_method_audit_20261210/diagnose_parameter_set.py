"""Diagnose likelihood-set conservatism on four preselected frozen records."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from run_methods import ROOT, D, F, I, Methods, experiment

HERE=Path(__file__).resolve().parent
SOURCES=(ROOT/'results/confirmation/strong_positive-00.json',
         ROOT/'results/confirmation/weak_positive-00.json',
         ROOT/'supplement/results/transition/transition_positive-00.json',
         ROOT/'supplement/results/transition/transition_negative-00.json')


def outer_interval(view, candidate, cutoff, max_nodes=64):
    cap=D('.35')
    cuts=sorted({-cap,cap,*(value for value,_ in view.marks[candidate:] if -cap<value<cap)})
    unresolved=[]
    evaluated=0
    stack=[I(left,right) for left,right in zip(cuts[:-1],cuts[1:])]
    while stack:
        box=stack.pop()
        try:
            upper=view.tangent_upper(candidate,box)
        except ArithmeticError:
            upper=D('Infinity')
        evaluated+=1
        if upper<cutoff:
            continue
        if evaluated>=max_nodes or box.hi-box.lo<=D('1e-7'):
            unresolved.append(box)
            unresolved.extend(stack)
            break
        midpoint=(box.lo+box.hi)/2
        try:
            point=view.likelihood(candidate,I.exact(midpoint))
            if point.lo>=cutoff:
                # The retained envelope includes the entire current box.
                unresolved.append(box)
                continue
        except ArithmeticError:
            pass
        stack.extend((I(box.lo,midpoint),I(midpoint,box.hi)))
    if not unresolved:
        return None,evaluated
    return (F(min(box.lo for box in unresolved)),F(max(box.hi for box in unresolved))),evaluated


def check(path):
    saved=json.loads(path.read_text(encoding='utf8'))
    queue=iter((query['direction'],level) for query in saved['queries'] for level in query['levels'])
    old_certify=experiment.certify
    def use_certificate(view,direction,target,*args):
        expected,level=next(queue)
        assert tuple(F(value) for value in expected)==tuple(direction)
        assert D(level['target'])==target
        return level
    experiment.certify=use_certificate
    method=Methods(D('.35'),D('0'),mode='M3')
    result=[]
    for frame in saved['public']:
        _,query,_,_=method.step(frame)
        if query is None:
            continue
        view=method.core.view()
        cutoff_interval=(view.ref*'.001').ln()
        cutoff=cutoff_interval.lo
        item={'time':frame[0],'cutoff_lower':str(cutoff),
              'cutoff_upper':str(cutoff_interval.hi),
              'direction_interval_count':len(method.intervals or {})}
        if cutoff_interval.hi<=0:
            item.update(includes_no_attack=True,strict_safe_compensation_possible=False,
                        reason='The exact no-attack parameter remains in the likelihood set.')
        elif cutoff<=0:
            item.update(includes_no_attack=None,strict_safe_compensation_possible=None,
                        reason='The threshold interval straddles zero.')
        else:
            intervals={}
            nodes=0
            for index in range(view.n):
                interval,count=outer_interval(view,index,cutoff)
                nodes+=count
                if interval is not None: intervals[index]=interval
            vertices=[]
            for index,(lower,upper) in intervals.items():
                response=method.core.candidates[index]['H']
                for amplitude in (lower,upper):
                    xlo,xhi=sorted((amplitude*F(response[0].lo),amplitude*F(response[0].hi)))
                    ylo,yhi=sorted((amplitude*F(response[1].lo),amplitude*F(response[1].hi)))
                    vertices.extend(((xlo,ylo),(xlo,yhi),(xhi,ylo),(xhi,yhi)))
            # Reuse the exact rational projection implementation from the existing repo.
            from projection import weighted_projection
            geometry=weighted_projection(vertices,[[1,0],[0,1]])
            item.update(includes_no_attack=False,outer_candidate_count=len(intervals),
                        interval_nodes=nodes,
                        strict_safe_compensation_possible=geometry['guaranteed_gain']>0,
                        unconstrained_guaranteed_improvement=float(geometry['guaranteed_gain']),
                        conservative_outer_set=True)
        result.append(item)
    experiment.certify=old_certify
    return {'id':saved['id'],'source':str(path.relative_to(ROOT)),'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'queries':result}

if __name__=='__main__':
    results=[]
    for path in SOURCES:
        results.append(check(path))
        print(results[-1]['id'],flush=True)
    (HERE/'parameter_set_diagnosis.json').write_text(json.dumps({'protocol':'four_fixed_records_exact_outer_likelihood_set_v1','per_candidate_node_budget':64,'records':results},indent=2,ensure_ascii=False)+'\n',encoding='utf8')
