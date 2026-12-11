"""Single-process, pinned, one method per deployment. No scoring in the timed interval."""
from experiment import *
import platform
import scipy
from time import perf_counter_ns

def pin():
    if os.name=="nt":
        dll=ctypes.WinDLL("kernel32",use_last_error=True)
        dll.GetCurrentProcess.restype=ctypes.c_void_p
        h=ctypes.c_void_p(dll.GetCurrentProcess())
        available=ctypes.c_size_t()
        sysmask=ctypes.c_size_t()
        if not dll.GetProcessAffinityMask(h,ctypes.byref(available),ctypes.byref(sysmask)):
            raise ctypes.WinError()
        bit=available.value & -available.value
        if not dll.SetProcessAffinityMask(h,ctypes.c_size_t(bit)):raise ctypes.WinError()
        if not dll.GetProcessAffinityMask(h,ctypes.byref(available),ctypes.byref(sysmask)) or available.value!=bit:
            raise RuntimeError("CPU affinity not applied")
        return bit.bit_length()-1
    cpu=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpu})
    return cpu

def main():
    cpu=pin()
    setup()
    lock=json.loads((HERE/"LOCK.json").read_text())
    methods=specs(lock["tuned"])
    times=[]; costs=[]
    for name,setting in methods.items():
        elapsed=[]; packet=[]; totals=[]
        for gid in range(5):
            for i in range(19,30):
                frames,_=generate(CONFIG["dev_seed"],gid,i)
                model=Online({name:setting},lock["cuts"])
                segment=[]
                for frame in frames:
                    tic=perf_counter_ns()
                    model.step(frame)
                    segment.append((perf_counter_ns()-tic)*1e-6)
                if i!=19:
                    elapsed+=segment
                    packet += [x[1] for x in frames]
                    totals.append(sum(segment))
        dt=np.array(elapsed)
        for kind,values in [("silent",dt[~np.array(packet)]),("packet",dt[np.array(packet)]),("all_steps",dt),("608_steps",totals)]:
            times.append(dict(method=name,kind=kind,n=len(values),mean_ms=np.mean(values),p95_ms=np.quantile(values,.95),max_ms=np.max(values)))
        cost=dict(method=name,threshold_calibration_n=10000 if setting[0]=="PC-MC" else 0,
                  dev_selection_n=900 if setting[0]=="AF" else 0,dev_qb_candidates=4 if setting[0]=="AF" else 0,
                  calibration_generation_this_run_s=0,original_generation_s="unknown" if setting[0]=="PC-MC" else "",
                  shared_calibration_replay_and_threshold_s=lock["calibration_replay_seconds"] if setting[0]=="PC-MC" else 0,
                  dev_total_s=lock["development_seconds"] if setting[0]=="AF" else 0,cpu_id=cpu,
                  processes=1,threads=1,**{f"{v['kind']}_{stat}":v[stat] for v in times[-4:] for stat in ("mean_ms","p95_ms","max_ms")})
        costs.append(cost)
    write(HERE/"TIMING.csv",times)
    write(HERE/"COST.csv",costs)
if __name__=="__main__": main()
