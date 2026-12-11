"""Paired fixed-direction bottleneck and risk-preserving rho-step development replay."""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import linprog

THIS=Path(__file__).resolve().parent
sys.path.insert(0,str(THIS.parent/"p2_final_baselines_20261212"))
import run_experiments as fair
from run_experiments import frozen,pa,BASE,CFG,BIAS,GROUPS
NEW=json.loads((THIS/"CONFIGS.json").read_text())
LOCK=json.loads((BASE/"LOCK.json").read_text())

def origin_in_outer_hull(box,H):
    if box.box is None:return False
    ids,lo,hi=box.box
    vertices=[]
    for i,l,u in zip(ids,lo,hi):
        h=H[int(i)]
        vertices.extend((l*h,u*h))
    vertices=np.asarray(vertices,dtype=float)
    test=linprog(np.zeros(len(vertices)),A_eq=np.vstack((vertices.T,np.ones(len(vertices)))),
                 b_eq=np.array([0.,0.,1.]),bounds=(0,None),method="highs")
    return bool(test.success)

def trial(job):
    group,gid,index,phase,risk=job
    seed=NEW["development_seed"] if phase=="history" else NEW["selection_seed"] if phase=="select" else NEW["confirmation_seed"]
    bias=BIAS[gid]
    frames,truth=fair.generate(seed,gid,index,2.,bias)
    if phase=="history":
        reference=next(row for row in fair.rows(BASE/"PER_TRIAL.csv")
                       if row["group"]==group and int(row["index"])==index)
        assert fair.previous.frame_hash(frames,truth)==reference["frame_sha256"]
    methods={"PC-E":("PC-E",risk),"SIBC":("SIBC",risk)}
    online=fair.previous.Online(methods,LOCK["cuts"])
    nominal=np.empty((608,2));transition=np.empty((608,2,2));gain=np.empty((608,2))
    mle_vector=np.zeros(2);mle_projection=np.full(608,np.nan)
    support_trace=np.zeros(608);e_cross=first_certificate=first_positive=None
    previous_box=False;hull_snapshots=[];first_allowed_direction=None
    allowed_output=np.zeros(608,dtype=bool);limited=np.zeros(3,dtype=int);numeric_fallback=np.zeros(3,dtype=int)
    proposed_expansions=np.zeros(3,dtype=int);accepted_expansions=np.zeros(3,dtype=int);expansion_fraction_sum=np.zeros(3)
    candidate_min_bound=np.full((608,3),np.nan);actions=np.zeros((608,3,2));base_actions=np.zeros((608,2))
    certified_s=np.zeros(608);candidate_lambda=np.zeros((608,3));coverage_trace=np.zeros(608,dtype=bool)
    sent_times=[];packet_count=sum(int(frame[1]) for frame in frames)
    for frame in frames:
        t,s,center,payload=frame
        estimate,K,F,method_actions=online.step(frame)
        nominal[t]=estimate;transition[t]=F;gain[t]=K
        mle_vector=F@mle_vector
        if s:
            mle_vector=online.stats[1:3].copy()
            log_e=float(np.logaddexp(-math.log(t+2),
                       np.logaddexp.reduce(online.r.log_mass)-math.log(online.r.reference.size)))
            if e_cross is None and log_e > -math.log(risk):e_cross=t
        if s:sent_times.append(t)
        box=online.boxes["SIBC"]
        base_allowed=bool(method_actions[1].any())
        allowed_output[t]=base_allowed
        base_actions[t]=method_actions[1]
        if box.box is not None and box.d is not None:
            mle_projection[t]=float(box.d@mle_vector)
            if s and not previous_box and first_certificate is None:
                first_certificate=t
            ids,lower,upper=box.box
            projected=online.r.H[ids]@box.d
            support=float(np.min(np.minimum(lower*projected,upper*projected)))
            support_trace[t]=support
            if t>=50 and sent_times:
                origin_index=sum(int(tm<50) for tm in sent_times)
                if origin_index in box.box[0]:
                    pos=list(box.box[0]).index(origin_index)
                    coverage_trace[t]=float(lower[pos])<=bias<=float(upper[pos])
            if support>0:
                if first_positive is None:first_positive=t
                if (not s or base_allowed) and t in {first_certificate,first_positive,607}:
                    hull_snapshots.append(dict(t=t,origin_in_outer_hull=origin_in_outer_hull(box,online.r.H),
                                               endpoints=2*len(ids)))
                estimate_projection=mle_projection[t]
                if not np.isfinite(estimate_projection):estimate_projection=0.
                D=float(box.d@box.d);cap_step=1./float(np.abs(box.d).sum())
                certified_s[t]=support
                rho_values=(NEW["rho"] if phase!="confirm" else [1.,float(json.loads((THIS/"RHO_SELECTION.json").read_text())["selected_rho"])])
                for j,rho in enumerate(rho_values):
                    old=min(support/D,cap_step)
                    high=min((2.-rho)*support/D,cap_step)
                    # λ_nom is the MLE projection. For rho=1, the interval collapses to λ_old.
                    nominal_step=estimate_projection/D
                    step=old if rho==1 else float(np.clip(nominal_step,old,high))
                    if step*D > (2.-rho)*support+1e-12:
                        raise ArithmeticError("Candidate step exceeds certified strict-improvement range")
                    if rho<1 and step>old+1e-14 and base_allowed:
                        proposed_expansions[j]+=1
                        expansion_fraction_sum[j]+=step/old-1.
                    if rho==1:
                        step=old
                        published=method_actions[1].copy()
                    elif s and not base_allowed:
                        step=0.
                        published=np.zeros(2)
                    else:
                        candidate=box.d*step
                        published=estimate-(estimate-candidate)
                    if published.any():
                        endpoint_deviations=np.concatenate((lower[:,None]*online.r.H[ids],upper[:,None]*online.r.H[ids]),axis=0)
                        endpoint_gain=2*(endpoint_deviations@published)-float(published@published)
                        candidate_min_bound[t,j]=float(endpoint_gain.min())
                        if rho<1 and step>old+1e-14 and (not np.isfinite(endpoint_gain).all() or endpoint_gain.min()<=NEW["numeric_margin"]):
                            published=method_actions[1].copy()
                            step=old
                            numeric_fallback[j]+=1
                            endpoint_gain=2*(endpoint_deviations@published)-float(published@published)
                            candidate_min_bound[t,j]=float(endpoint_gain.min())
                    if not published.any():step=0.
                    candidate_lambda[t,j]=step
                    if published.any() and abs(step-cap_step)<1e-14:limited[j]+=1
                    if rho<1 and published.any() and step>old+1e-14:accepted_expansions[j]+=1
                    actions[t,j]=published
            previous_box=True
        elif s:
            previous_box=False
    # The parameter and state truth enter only after all causal actions are frozen.
    true_bias=np.zeros((608,2));delta=np.zeros(2)
    for t in range(608):
        delta=transition[t]@delta+(bias*gain[t] if frames[t][1] and t>=50 else 0.)
        true_bias[t]=delta
    conditional=((2*true_bias[:,None,:]-actions)*actions).sum(axis=2)
    margins=np.zeros((608,3))
    for j,rho in enumerate(NEW["rho"]):margins[:,j]=rho*candidate_lambda[:,j]*certified_s
    margin_slack=conditional-margins
    nominal_se=np.square(nominal-truth).sum(axis=1)
    se=np.square(nominal[:,None,:]-actions-truth[:,None,:]).sum(axis=2)
    np.testing.assert_array_equal(actions[:,0],base_actions)
    result=[]
    rho_values=(NEW["rho"] if phase!="confirm" else [1.,float(json.loads((THIS/"RHO_SELECTION.json").read_text())["selected_rho"])])
    for j,rho in enumerate(rho_values):
        active=actions[:,j].any(axis=1)
        first=int(np.flatnonzero(active)[0]) if active.any() else None
        boundary=first if first is not None else 562
        pre=np.arange(50,562)<boundary;post=~pre
        window=conditional[50:562,j];full=conditional[:,j]
        record=dict(group=group,index=index,phase=phase,risk=risk,rho=rho,seed=seed,
            physical_sha=fair.previous.frame_hash(frames,truth),E_cross=e_cross,
            first_certificate=first_certificate,first_positive_support=first_positive,first_nonzero=first,
            packets_before_first=sum(int(f[1]) for f in frames if first is not None and f[0]<first) if first is not None else "",
            packets_total=packet_count,support_positive_steps=int((support_trace>0).sum()),
            mean_support_positive=float(support_trace[support_trace>0].mean()) if (support_trace>0).any() else "",
            MLE_projection_positive_mean=float(mle_projection[support_trace>0].mean()) if (support_trace>0).any() else "",
            actual_MSE_window=float(se[50:562,j].mean()),nominal_MSE_window=float(nominal_se[50:562].mean()),
            MSE_before_first=float(nominal_se[50:562][pre].mean()) if pre.any() else "",
            MSE_after_first=float(se[50:562][post].mean()) if post.any() else "",
            single_window=int(window.min()<-NEW["tolerance"]),cumulative_window=int(window.sum()<-NEW["tolerance"]),
            single_full=int(full.min()<-NEW["tolerance"]),cumulative_full=int(full.sum()<-NEW["tolerance"]),
            min_delta_full=float(full.min()),cum_delta_window=float(window.sum()),
            coverage_failure_times=int(((actions[:,j].any(axis=1))&(~coverage_trace)).sum()),
            covered_nonzero_times=int(((actions[:,j].any(axis=1))&coverage_trace).sum()),
            min_margin_slack_covered=float(margin_slack[(actions[:,j].any(axis=1))&coverage_trace,j].min()) if ((actions[:,j].any(axis=1))&coverage_trace).any() else "",
            margin_violations_covered=int((margin_slack[(actions[:,j].any(axis=1))&coverage_trace,j]<-1e-10).sum()) if ((actions[:,j].any(axis=1))&coverage_trace).any() else 0,
            negative_mass_window=float(-np.minimum(window,0.).sum()),max_loss_full=float(max(0.,-full.min())),
            nonzero_steps_window=int(active[50:562].sum()),limit_bound_steps=int(limited[j]),
            limit_bound_fraction=float(limited[j]/max(1,int(active[50:562].sum()))),
            numeric_fallback_steps=int(numeric_fallback[j]),
            proposed_expansion_steps=int(proposed_expansions[j]),
            accepted_expansion_steps=int(accepted_expansions[j]),
            mean_proposed_lambda_increase=float(expansion_fraction_sum[j]/max(1,proposed_expansions[j])),
            numeric_bound_min=float(np.nanmin(candidate_min_bound[:,j])) if np.isfinite(candidate_min_bound[:,j]).any() else "",
            action_norm2_mean=float(np.square(actions[50:562,j]).sum(axis=1).mean()),
            activation_sha256=__import__("hashlib").sha256(active.tobytes()).hexdigest(),
            lower_bound_mean=float(support_trace[support_trace>0].mean()) if (support_trace>0).any() else "",
            hull_snapshots=json.dumps(hull_snapshots,separators=(",",":")))
        if rho==1 and phase=="history":
            old=next(row for row in fair.rows(BASE/"PER_TRIAL.csv")
                     if row["group"]==group and int(row["index"])==index and row["method"]==f"SIBC-{risk}")
            assert abs(record["actual_MSE_window"]-float(old["w_mse"]))<1e-12
            assert record["single_window"]==int(old["w_single"])
            assert record["cumulative_window"]==int(old["w_cumulative"])
        result.append(record)
    return result

def run(phase,workers):
    if phase=="history":counts=NEW["history_n"]
    elif phase=="select":counts=NEW["selection_n"]
    else:counts=NEW["confirmation_n"]
    jobs=[(GROUPS[g],g,i,phase,risk) for risk in NEW["risks"]
          for g,n in enumerate(counts) for i in range(n)]
    output=[]
    with ProcessPoolExecutor(workers,initializer=fair.setup) as pool:
        for n,block in enumerate(pool.map(trial,jobs),1):
            output.extend(block)
            if n%50==0:print(phase,n,"/",len(jobs),flush=True)
    filename={"history":"BOTTLENECK_HISTORY.csv","select":"RHO_SELECT.csv","confirm":"RHO_CONFIRM.csv"}[phase]
    fair.write(THIS/filename,output)

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("phase",choices=("history","select","confirm"));parser.add_argument("--workers",type=int,default=8)
    args=parser.parse_args();run(args.phase,args.workers)
