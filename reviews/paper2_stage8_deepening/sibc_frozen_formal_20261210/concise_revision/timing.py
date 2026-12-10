"""Single-worker receiver timing; frame generation and offline scoring are excluded."""
import csv
import json
import platform
from time import perf_counter_ns
from replay import HERE, SEED, PLANT, CASES, Receiver, generate, control, np

if __name__ == "__main__":
    rows = []
    for case,gid,bias,_ in CASES[1:3]:
        for index in range(-1,10):
            # The separate warm-up trajectory is excluded.
            frames,_ = generate(SEED, gid, 25 if index < 0 else index, bias, 50, PLANT)
            r = Receiver(PLANT,control)
            for t,s,c,z in frames:
                tick = perf_counter_ns()
                nominal,action,*_ = r.step((t,s,c,z))
                output = nominal-action
                ns = perf_counter_ns()-tick
                if index >= 0:
                    rows.append((case,index,t,"query" if t in r.queries else "regular",ns))
    with (HERE/"timing_steps.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(("group","index","time","type","nanoseconds"))
        writer.writerows(rows)
    summary={"python":platform.python_version(),"processor":platform.processor(),"numpy":np.__version__}
    for kind in ("regular","query","all"):
        ms=np.array([r[-1]/1e6 for r in rows if kind=="all" or r[-2]==kind])
        summary[kind]={"n":int(ms.size),"mean_ms":float(ms.mean()),"p95_ms":float(np.percentile(ms,95)),
                       "max_ms":float(ms.max())}
    (HERE/"timing.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(summary)
