"""Measure the frozen packetwise implementations on a single long record."""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/p2_final_closure_v2_20261212'))
import closure_runtime as runtime

exp = runtime.setup()
short, xs = exp.frozen.replay.generate(202612124701, 1, 0, .35, 50, exp.frozen.plant, steps=608)
frames, x = exp.frozen.replay.generate(202612124701, 1, 0, .35, 50, exp.frozen.plant, steps=2400)
assert short == frames[:608]
np.testing.assert_array_equal(xs, x[:608])
print('physical prefix verified', flush=True)
cuts = {'0.001': 10.001958264441672, '0.01': 7.173730794483724}
for name, methods in [
    ('sibc', {'S001': ('SIBC', .001), 'S01': ('SIBC', .01)}),
    ('pc', {'PC001': ('PC-MC', .001), 'PC01': ('PC-MC', .01)}),
]:
    model = runtime.ClosureOnline(methods, cuts)
    start = time.perf_counter()
    for t, frame in enumerate(frames):
        model.step(frame)
        if t in (607, 1199, 2399):
            print(name, t + 1, time.perf_counter() - start, flush=True)
