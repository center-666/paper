"""Registered full-step wall-clock replays. Run after parallel workers have exited."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
from time import perf_counter_ns

for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
from formal_experiment import TIMES, plant_config
from formal_method import FixedDirectionSIBC
from register_formal import digest, verify
from simulate import control, generate

HERE = Path(__file__).resolve().parent
GROUPS = ((0,0.),(1,.35),(2,-.35),(3,.25),(4,-.25))


def pin(cpu):
    if os.name != "nt":
        os.sched_setaffinity(0, {cpu})
        return
    kernel = ctypes.windll.kernel32
    process = kernel.GetCurrentProcess()
    mask = ctypes.c_size_t(1 << cpu)
    if not kernel.SetProcessAffinityMask(process,mask):
        raise OSError("Unable to set processor affinity")
    active, system = ctypes.c_size_t(), ctypes.c_size_t()
    if not kernel.GetProcessAffinityMask(process,ctypes.byref(active),ctypes.byref(system)) or active.value != mask.value:
        raise OSError("Unexpected affinity")


def system_busy_times():
    # Windows system-wide counters include this worker. No claim of OS-enforced core reservation.
    import ctypes.wintypes as wt
    values = [wt.FILETIME() for _ in range(3)]
    if not ctypes.windll.kernel32.GetSystemTimes(*(ctypes.byref(x) for x in values)):
        raise OSError("GetSystemTimes failed")
    return [v.dwLowDateTime+(v.dwHighDateTime << 32) for v in values]


def replay(frames, plant, extra):
    model = FixedDirectionSIBC(plant,.35,.001,TIMES,control,use_bisection=extra)
    durations = np.empty(len(frames),dtype=np.int64)
    for frame in frames:
        start = perf_counter_ns()
        row = model.step(frame)
        durations[frame[0]] = perf_counter_ns()-start
        if row["reason"] == "unavailable":
            raise ArithmeticError(row.get("error","Unavailable timing trial"))
    return durations


def stats(values):
    values = np.ravel(np.asarray(values, dtype=float))*1e-9
    return {"n":len(values),"mean_s":float(values.mean()),"p95_s":float(np.quantile(values,.95)),
            "max_s":float(np.max(values))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("suite",choices=("main","bisection"))
    parser.add_argument("--cpu",default=0,type=int)
    args = parser.parse_args()
    verify()
    pin(args.cpu)
    seed,n,groups = (202612103206,40,GROUPS) if args.suite == "main" else (202612103212,5,GROUPS[1:])
    root = HERE/"results"/("timing_"+args.suite)
    root.mkdir(parents=True,exist_ok=True)
    identity = {"suite":args.suite,"seed":seed,"per_group":n,"groups":groups,"cpu":args.cpu,
                "runtime":platform.python_version(),"single_thread":True,"platform":platform.platform(),
                "source_sha256":digest(Path(__file__)),"formal_registration_sha256":digest(HERE/"registration.json"),
                "affinity_scope":"single logical processor; operating-system interrupts and external tasks remain possible"}
    manifest = root/"design.json"
    design = json.dumps(identity,indent=2)+"\n"
    if manifest.exists() and manifest.read_text() != design:
        raise ValueError("Timing design changed")
    manifest.write_text(design,encoding="utf8")
    plant = plant_config()
    warm,_ = generate(202612103299,0,0,0.,50,plant)
    replay(warm,plant,False)
    modes = (False,True) if args.suite=="bisection" else (False,)
    for i in range(n):
        for gid,bias in groups:
            frames,_ = generate(seed,gid,i,bias,50,plant)
            for extra in (modes if i%2==0 else modes[::-1]):
                path = root/f"g{gid}_i{i:02d}_b{int(extra)}.npz"
                if path.exists():
                    continue
                before = system_busy_times()
                times = replay(frames,plant,extra)
                after = system_busy_times()
                tmp = path.with_suffix(".tmp.npz")
                np.savez_compressed(tmp,step_ns=times,system_counters_100ns=[before,after],
                                    public_sha256=hashlib.sha256(repr(frames).encode()).hexdigest())
                os.replace(tmp,path)
        print(f"{args.suite} completed index {i}",flush=True)
    query = np.isin(np.arange(608),TIMES)
    result = {}
    for extra in modes:
        arrays = []
        for path in sorted(root.glob(f"g*_i*_b{int(extra)}.npz")):
            with np.load(path,allow_pickle=False) as data:
                arrays.append(data["step_ns"])
        steps = np.asarray(arrays)
        assert steps.shape == (n*len(groups),608)
        result["bisection" if extra else "three_levels"] = {
            "ordinary_step":stats(steps[:,~query]),"test_step":stats(steps[:,query]),
            "all_steps":stats(steps),"trajectory_online_time":stats(steps.sum(axis=1))}
    (root/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
