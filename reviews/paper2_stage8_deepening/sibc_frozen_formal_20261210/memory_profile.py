"""Measure Windows process peak working set on separate online replays."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent


def peak_bytes():
    class Counters(ctypes.Structure):
        _fields_=[("cb",wintypes.DWORD),("faults",wintypes.DWORD),
                  *[(key,ctypes.c_size_t) for key in ("peak","resident","peak_paged","paged","peak_nonpaged",
                                                     "nonpaged","pagefile","peak_pagefile")]]
    counter=Counters()
    counter.cb=ctypes.sizeof(counter)
    ok=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),
                                                ctypes.byref(counter),counter.cb)
    if not ok:
        raise OSError("Process working-set counters unavailable")
    return counter.peak


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--group",type=int,choices=range(5))
    args=parser.parse_args()
    if args.group is None:
        rows=[json.loads(subprocess.check_output([sys.executable,"-B",str(Path(__file__)),"--group",str(g)],
                                                  text=True).strip()) for g in range(5)]
        root=HERE/"results/timing_main"
        root.mkdir(parents=True,exist_ok=True)
        (root/"memory_profile.json").write_text(json.dumps(rows,indent=2)+"\n")
        print(json.dumps(rows))
        return
    for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
        os.environ[key]="1"
    from formal_experiment import plant_config
    from formal_method import FixedDirectionSIBC
    from simulate import generate, control
    plant=plant_config()
    bias=(0.,.35,-.35,.25,-.25)[args.group]
    frames,_=generate(202612103206,args.group,0,bias,50,plant)
    initial=peak_bytes()
    estimator=FixedDirectionSIBC(plant,.35,.001,(127,255,383,511),control)
    for frame in frames:
        row=estimator.step(frame)
        if row["reason"]=="unavailable":
            raise ArithmeticError("Unusable online step")
    print(json.dumps({"seed":202612103206,"group":args.group,"index":0,"peak_before_filter_B":initial,
                      "peak_after_filter_B":peak_bytes(),"peak_scope":"whole fresh Python process including imports and stored input",
                      "send_count":len(estimator.guard.onsets),"steps":len(frames)}))


if __name__=="__main__":
    main()
