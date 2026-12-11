"""Audit retained attack parameters and null hypotheses during frozen SIBC replay."""
import sys,csv,math,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p2_final_baselines_20261212"))
import run_experiments as fair
from run_experiments import frozen,write
CFG=json.loads((HERE/"CONFIGS.json").read_text())
RISKS=(.001,.01)

def trial(job):
    gid,index=job;group=fair.GROUPS[gid];bias=fair.BIAS[gid]
    frames,truth=fair.generate(CFG["development_seed"],gid,index,2.,bias)
    methods={"PC-E":("PC-E",.001),**{f"SIBC-{e}":("SIBC",e) for e in RISKS}}
    online=fair.previous.Online(methods,fair.rows(fair.BASE/"LOCK.json") if False else json.loads((fair.BASE/"LOCK.json").read_text())["cuts"])
    sends_before=sum(int(f[1]) for f in frames if f[0]<50)
    sends_after=0;first_fail={e:None for e in RISKS};active_fail={e:0 for e in RISKS};queried={e:0 for e in RISKS}
    max_le={e:float("-inf") for e in RISKS}
    for frame in frames:
        t,s,c,z=frame
        _,_,_,actions=online.step(frame)
        if s:
            if t>=50:sends_after+=1
            le=float(__import__("numpy").logaddexp(-math.log(t+2),__import__("numpy").logaddexp.reduce(online.r.log_mass)-math.log(online.r.reference.size)))
            for e in RISKS:
                queried[e]+=1;max_le[e]=max(max_le[e],le)
                if gid==0:
                    retained=le+math.log(e)<=0.
                    active=bool(actions[1 if e==.001 else 2].any())
                else:
                    box=online.boxes[f"SIBC-{e}"]
                    if box.box is None:
                        retained=True
                    elif sends_after==0:
                        retained=False
                    else:
                        attack_group=sends_before
                        ids,lo,hi=box.box
                        if attack_group not in ids:retained=False
                        else:
                            j=list(ids).index(attack_group);retained=float(lo[j])<=bias<=float(hi[j])
                    active=bool(actions[1 if e==.001 else 2].any())
                if not retained:
                    # For an attack that has not yet affected a transmitted packet, the future class is valid.
                    if t<50 or sends_after==0:
                        retained=True
                if not retained:
                    if first_fail[e] is None:first_fail[e]=t
                    active_fail[e]+=int(active)
    return [dict(group=group,index=index,N=1,risk=e,send_before_attack=sends_before,
                 attack_packets=sends_after,queries=queried[e],first_exclusion=first_fail[e] if first_fail[e] is not None else "",
                 excluded_any=int(first_fail[e] is not None),active_at_exclusion=active_fail[e],
                 max_log_e_at_packet=max_le[e]) for e in RISKS]

def main():
    jobs=[(g,i) for g,n in enumerate(CFG["history_n"]) for i in range(n)]
    out=[]
    with ProcessPoolExecutor(12,initializer=fair.setup) as pool:
        for k,block in enumerate(pool.map(trial,jobs),1):
            out.extend(block)
            if k%50==0:print(k,"/",len(jobs),flush=True)
    write(HERE/"PARAMETER_RETENTION.csv",out)
if __name__=="__main__":main()
