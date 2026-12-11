"""Time the unchanged Python NOM/PC/AF baselines on the same 20 histories."""
import argparse
import sys,time
from run import CASES, HERE, RT, W, PLANT, control, generate, np, csv, json, save_csv
from method import Fast, log_trigger
def main(formal):
    sys.path.insert(0,str(formal))
    from augmented_filter import AugmentedBiasFilter
    threshold=json.loads((RT/"verification.json").read_text())["threshold"]
    with (RT/"runs.csv").open() as f:
        expected={(r["group"],int(r["index"]),r["method"]):float(r["mse"]) for r in csv.DictReader(f)}
    rows=[]
    for g,gid,b,_ in CASES[1:3]:
        for i in range(10):
            frames,x=generate(202612103202,gid,i,b,50)
            for m in ("NOM","PC","AF"):
                r=Fast(model=PLANT,control=control);r.queries=()
                aug=AugmentedBiasFilter(r.A,r.B,[1,0],r.Q,r.R,r.P.copy(),r.Z)
                P=r.P.copy();prior=np.zeros(2);point=np.zeros(2);pred=[];ts=[];sent=[]
                for t,s,c,z in frames:
                    tic=time.perf_counter_ns()
                    if m=="PC":
                        _,_,_,F=r.step((t,s,c,z));nom=r.monitor
                        point=F@point
                        if s:
                            amp=r.grid[:,None]
                            inc=log_trigger(r.marks-amp,r.Z)-r.log_den
                            score=amp*r.linear-.5*amp**2*r.curvature+np.cumsum(inc[:,::-1],axis=1)[:,::-1]
                            j,k=np.unravel_index(score.argmax(),score.shape)
                            point=r.grid[j]*r.H[k] if score[j,k]>threshold else np.zeros(2)
                        point=point/max(1.,abs(point).sum());out=nom-point
                    else:
                        K=P[:,0]/(P[0,0]+r.R+(0 if s else 1/r.Z))
                        nom=prior+K*((z if s else c)-prior[0])
                        mat=np.eye(2);mat[:,0]-=K
                        P=r.A@(mat@P)@r.A.T+r.Q;P=(P+P.T)/2
                        u=control(t);prior=r.A@nom+r.B@u
                        out=nom
                        if m=="AF":
                            diff=nom-aug.step(s,c,z,u);out=nom-diff/max(1.,abs(diff).sum())
                    ts.append(time.perf_counter_ns()-tic);sent.append(s);pred.append(out)
                loss=np.square((np.asarray(pred)-x)[W]).sum(axis=1).mean()
                assert abs(loss-expected[g,i,m])<1e-12
                rows.append(dict(group=g,index=i,method=m,epsilon="",mse=loss,packet_count=sum(sent),
                                 packet_ns=sum(v for v,s in zip(ts,sent) if s),step_ns=sum(ts)))
    save_csv(HERE/"baseline_timing.csv",rows)
if __name__=="__main__":
    from pathlib import Path
    p=argparse.ArgumentParser();p.add_argument("formal",type=Path);main(p.parse_args().formal.resolve())
