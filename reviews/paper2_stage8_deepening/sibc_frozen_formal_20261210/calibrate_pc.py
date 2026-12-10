"""Independently calibrate the window-maximum point-estimation score."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path
import sys

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
sys.path.insert(0, str(STAGE / "submission_evidence" / "fast"))
from method import Fast
from simulate import generate

SEED = 202612103201
COUNT = 10000
CHUNK = 100
TIMES = (127, 255, 383, 511)


class ScoreOnly(Fast):
    def __init__(self, plant):
        super().__init__(model=plant, levels=(), control=lambda t: np.array([.15 if t % 120 < 60 else .08, .05]))
        self.current_score = 0.0

    def propose(self):
        direction, score = super().propose()
        self.current_score = float(score)
        return direction, score


def chunk(start):
    folder = HERE / "results" / "calibration"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"scores_{start:05d}.json"
    if path.exists():
        row = json.loads(path.read_text(encoding="utf-8"))
        if row["seed"] == SEED and row["start"] == start and len(row["scores"]) == min(CHUNK, COUNT - start):
            return start
        raise ValueError(f"Invalid existing calibration chunk {path}")
    plant = json.loads((STAGE / "config" / "plants.json").read_text(encoding="utf-8"))["plants"]["industrial_two_tank"]
    plant["quantization_half_width"] = "0.011628232298833967"
    scores = []
    for index in range(start, min(start + CHUNK, COUNT)):
        frames, _ = generate(SEED, 0, index, 0., 50, plant)
        model = ScoreOnly(plant)
        values = []
        for frame in frames:
            _, query, _, _ = model.step(frame)
            if query is not None:
                values.append(model.current_score)
        if len(values) != len(TIMES):
            raise ArithmeticError("Missing point-estimation score")
        scores.append(max(values))
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({"seed": SEED, "start": start, "scores": scores}) + "\n", encoding="utf-8")
    os.replace(temporary, path)
    return start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    starts = list(range(0, COUNT, CHUNK))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(chunk, start) for start in starts]
        for future in as_completed(futures):
            print(f"calibration {future.result()} complete", flush=True)
    folder = HERE / "results" / "calibration"
    scores = []
    for start in starts:
        scores.extend(json.loads((folder / f"scores_{start:05d}.json").read_text(encoding="utf-8"))["scores"])
    if len(scores) != COUNT:
        raise ArithmeticError("Incomplete calibration sample")
    ordered = sorted(scores)
    rank = int(np.ceil(.999 * COUNT))
    output = {"seed": SEED, "count": COUNT, "quantile": .999, "one_based_rank": rank,
              "threshold": ordered[rank - 1], "statistic": "maximum score over all four update times"}
    (HERE / "results" / "calibration_summary.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output), flush=True)


if __name__ == "__main__":
    main()
