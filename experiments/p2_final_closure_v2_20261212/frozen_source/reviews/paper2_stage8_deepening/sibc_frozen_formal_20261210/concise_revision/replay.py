"""Replay the existing registered public histories and retain paired errors and actions."""
import os
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np
from double_sibc import FORMAL, Receiver
sys.path.insert(0, str(FORMAL))
from simulate import generate, control

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "replays"
CASES = (("normal", 0, 0., 3000), ("large_positive", 1, .35, 500),
         ("large_negative", 2, -.35, 500), ("medium_positive", 3, .25, 500),
         ("medium_negative", 4, -.25, 500))
SEED = 202612103202
PLANT = json.loads((FORMAL.parent / "config/plants.json").read_text())["plants"]["industrial_two_tank"]
PLANT["quantization_half_width"] = "0.011628232298833967"
WINDOW = slice(50, 562)


def replay(gid, index, bias, timing=False):
    frames, truth = generate(SEED, gid, index, bias, 50, PLANT)
    receiver = Receiver(PLANT, control)
    delta = np.zeros(2)
    # Columns: nominal error, compensated error, actions (each two components), conditional gain.
    data = np.empty((len(frames), 7))
    elapsed = []
    events = []
    queries = []
    for t, sent, center, payload in frames:
        before = perf_counter_ns() if timing else 0
        nominal, action, gain, transition, decision = receiver.step((t, sent, center, payload))
        estimate = nominal-action
        if timing:
            elapsed.append(perf_counter_ns()-before)
        displacement = nominal-estimate
        delta = transition @ delta
        if sent and t >= 50:
            delta += gain*bias
        data[t] = (* (nominal-truth[t]), * (estimate-truth[t]), *displacement,
                   2*delta@displacement-displacement@displacement)
        if decision is not None:
            queries.append(decision)
        events.append(sent)
    if not np.all(np.isfinite(data)) or np.max(abs(data[:,4:6]).sum(axis=1)) > 1+1e-12:
        raise ArithmeticError("Invalid estimate or amplitude")
    return data, queries, np.asarray(events), elapsed


def chunk(job):
    name, gid, bias, count, start = job
    source = FORMAL / "results/main" / name / f"chunk_{start:04}.npz"
    cached = OUTPUT / name / source.name
    cached.parent.mkdir(parents=True, exist_ok=True)
    identity = hashlib.sha256(source.read_bytes()).hexdigest()
    version = hashlib.sha256((HERE/"double_sibc.py").read_bytes()+(HERE/"replay.py").read_bytes()).hexdigest()
    if cached.exists():
        with np.load(cached, allow_pickle=False) as arc:
            if str(arc["input_sha256"]) != identity or str(arc["version"]) != version:
                raise ValueError(f"Conflicting checkpoint: {cached.name}")
        return
    with np.load(source, allow_pickle=False) as arc:
        records = json.loads(str(arc["records"]))
        old = arc["curves"]
    values, decisions, transmissions = [], [], []
    for local, record in enumerate(records):
        idx = start+local
        assert (record["seed"], record["index"], record["group_id"], record["bias"]) == (SEED, idx, gid, bias)
        data, queries, events, _ = replay(gid,idx,bias)
        nominal = np.square(data[:,:2]).sum(axis=1)
        np.testing.assert_allclose(nominal, old[local,:,0], rtol=1e-6, atol=1e-12)
        assert abs(nominal[WINDOW].mean()-record["metrics"]["NOM"]["window_MSE"]) < 1e-12
        assert int(events.sum()) == record["communications"]
        values.append(data)
        decisions.append(queries)
        transmissions.append(events)
    assert len(records) == min(20,count-start)
    temp = cached.with_suffix(".tmp.npz")
    np.savez_compressed(temp, data=values, queries=json.dumps(decisions, allow_nan=False),
                        sent=transmissions, input_sha256=identity, version=version)
    os.replace(temp,cached)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=10)
    args = parser.parse_args()
    jobs = [(*case, start) for case in CASES for start in range(0,case[3],20)]
    with ProcessPoolExecutor(args.workers) as pool:
        for n,_ in enumerate(pool.map(chunk,jobs), 1):
            if n % 25 == 0:
                print(f"{n}/{len(jobs)} paired blocks", flush=True)
