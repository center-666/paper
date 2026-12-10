"""Same-ID offline rescoring of full-horizon actions and per-step risk diagnostics."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch

for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np
import formal_experiment as formal
from formal_method import FixedDirectionSIBC
from augmented_filter import AugmentedBiasFilter
from register_formal import digest, verify
from simulate import control, generate

HERE = Path(__file__).resolve().parent


class Capture(FixedDirectionSIBC):
    def step(self, frame):
        row = super().step(frame)
        self.trace.append({"time":frame[0],"action":list(map(float,row["action"])),"reason":row["reason"]})
        return row


def score(record, group):
    plant = formal.plant_config()
    frames, states = generate(record["seed"],record["group_id"],record["index"],record["bias"],record["onset"],plant)
    traces = []
    certified = any(level.get("certified") and level.get("arb_verified")
                    for q in record["query_log"] for level in q["levels"])
    if certified:
        class Captured(Capture):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs)
                self.trace=traces
        threshold=json.loads((HERE/"results/calibration_summary.json").read_text())["threshold"]
        with patch.object(formal,"FixedDirectionSIBC",Captured):
            repeated, _, _ = formal.evaluate(record["seed"],record["group_id"],record["index"],record["bias"],threshold)
        if repeated["query_log"] != record["query_log"] or repeated["metrics"]!=record["metrics"]:
            raise ArithmeticError("Same-seed full online replay differs from frozen record")
    actions_sibc=np.asarray([v["action"] for v in traces]) if traces else np.zeros((608,2))
    A,B,Q,P = (np.asarray(plant[x],float) for x in ("A","B","Q","P0"))
    C=np.array([1.,0.])
    r,z = float(plant["R"][0][0]),float(plant["Z"])
    augmented=AugmentedBiasFilter(A,B,C,Q,r,P,z)
    prior,truth=np.zeros(2),np.zeros(2)
    responses=np.empty((0,2))
    points={name:np.zeros(2) for name in ("PC-0","PC-window")}
    biases={name:0. for name in points}
    qlogs={v["time"]:v for v in record["query_log"]}
    output={m:{"active_608":0,"negative_risk_steps_512":0,"certified_steps_608":0,"window_loss":0.,
               "conditional_sum_512":0.,"opportunity_512":0.,"action_sha256":hashlib.sha256()}
            for m in formal.METHODS}
    threshold=json.loads((HERE/"results/calibration_summary.json").read_text())["threshold"]
    for time,sent,center,payload in frames:
        gain=P[:,0]/(P[0,0]+r+(0 if sent else 1/z))
        transition=(np.eye(2)-np.outer(gain,C))@A
        P=A@(np.eye(2)-np.outer(gain,C))@P@A.T+Q
        P=(P+P.T)/2
        obs=payload if sent else center
        nom=prior+gain*(obs-prior[0])
        clean=payload-(record["bias"] if time>=record["onset"] else 0.) if sent else center
        mu=truth+gain*(clean-truth[0])
        prior,truth=A@nom+B@control(time),A@mu+B@control(time)
        delta=nom-mu
        responses=responses@transition.T
        if sent:
            responses=np.vstack((responses+gain,gain))
        for name in points:
            points[name]=transition@points[name]+(gain*biases[name] if sent else 0.)
        if time in qlogs:
            q=qlogs[time]
            for name,h in (("PC-0",0.),("PC-window",threshold)):
                if Decimal(q["score"])>Decimal(str(h)):
                    biases[name]=float(q["amplitude"])
                    points[name]=responses[q["onset"]]*biases[name]
                else:
                    biases[name]=0.
                    points[name]=np.zeros(2)
        try:
            aug=augmented.step(sent,center,payload,control(time))
        except ArithmeticError:
            aug=nom
        acts={"NOM":np.zeros(2),"PC-0":formal.clip_l1(points["PC-0"]),
              "PC-window":formal.clip_l1(points["PC-window"]),
              "Augmented":formal.clip_l1(nom-aug),"SIBC":actions_sibc[time],"Oracle":formal.clip_l1(delta)}
        for name in points:
            points[name]=acts[name].copy()
        for name,action in acts.items():
            row=output[name]
            row["active_608"]+=int(np.any(action))
            row["action_sha256"].update(action.astype("<f8").tobytes())
            if name=="SIBC":
                row["certified_steps_608"]+=int(bool(traces) and traces[time]["reason"]=="verified")
            if 50<=time<=561:
                risk=float(2*delta@action-action@action)
                row["negative_risk_steps_512"]+=int(risk < -1e-10)
                row["conditional_sum_512"]+=risk
                error=nom-action-states[time]
                row["window_loss"]+=float(error@error)
                row["opportunity_512"]+=float(delta@delta)
    for name,row in output.items():
        row["action_sha256"]=row["action_sha256"].hexdigest()
        row["window_loss"]/=512
        old=record["metrics"][name]
        if not np.isclose(row["window_loss"],old["window_MSE"],rtol=1e-11,atol=1e-12):
            raise ArithmeticError(f"Rescored MSE differs: {name}")
        if abs(row["conditional_sum_512"]-old["conditional_improvement"])>1e-9:
            raise ArithmeticError(f"Rescored risk differs: {name}")
    return {"group":group,"seed":record["seed"],"group_id":record["group_id"],"index":record["index"],
            "full_sibc_replay":certified,"metrics":output}


def block(pathname):
    path=Path(pathname)
    root=HERE/"results/action_audit"/path.parent.name
    root.mkdir(parents=True,exist_ok=True)
    target=root/(path.stem+".json")
    identity=hashlib.sha256(path.read_bytes()).hexdigest()
    if target.exists():
        old=json.loads(target.read_text())
        if old["input_sha256"]!=identity or old["audit_source_sha256"]!=digest(Path(__file__)):
            raise ValueError("Foreign action audit")
        return path.parent.name,path.stem
    with np.load(path,allow_pickle=False) as obj:
        records=json.loads(str(obj["records"]))
    rows=[score(record,path.parent.name) for record in records]
    content={"input_sha256":identity,"audit_source_sha256":digest(Path(__file__)),"records":rows}
    temporary=target.with_suffix(".tmp")
    temporary.write_text(json.dumps(content,allow_nan=False)+"\n",encoding="utf8")
    os.replace(temporary,target)
    return path.parent.name,path.stem


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--workers",type=int,default=14)
    args=parser.parse_args()
    verify()
    paths=sorted((HERE/"results/main").glob("*/chunk_[0-9][0-9][0-9][0-9].npz"))
    with ProcessPoolExecutor(args.workers) as pool:
        for i,future in enumerate(as_completed([pool.submit(block,str(p)) for p in paths]),1):
            print("action audit",i,len(paths),future.result(),flush=True)


if __name__=="__main__":
    main()
