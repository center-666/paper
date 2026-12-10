"""Recompute NOM on the 80 original development histories and audit calibration scores."""
import csv
import json
from pathlib import Path

import numpy as np
from formal_experiment import TIMES, plant_config
from formal_method import FixedDirectionSIBC
from simulate import control, generate

HERE = Path(__file__).resolve().parent


def nominal_mse(plant, frames, states):
    A, B, Q, P, C = (np.asarray(plant[name], dtype=float) for name in ("A", "B", "Q", "P0", "C"))
    C = C.ravel()
    prior = np.zeros(2)
    errors = []
    for t, sent, center, payload in frames:
        gain = P @ C / (C @ P @ C + float(plant["R"][0][0]) + (0 if sent else 1/float(plant["Z"])))
        post = prior + gain*((payload if sent else center)-C@prior)
        if 50 <= t <= 561:
            errors.append(np.dot(post-states[t], post-states[t]))
        prior = A@post + B@control(t)
        P = A@(np.eye(2)-np.outer(gain,C))@P@A.T + Q
        P = (P+P.T)/2
    return float(np.mean(errors))


def main():
    plant = plant_config()
    folder = HERE/"results/development_bisection"
    pairs = {}
    for row in csv.DictReader((folder/"paired_trials.csv").open(encoding="utf8")):
        key = tuple(map(int, (row["seed"],row["group_id"],row["index"])))
        pairs.setdefault(key,{})[row["bisection"]] = float(row["window_MSE"])
    nominal, diffs = [], []
    for (seed, group, index), methods in sorted(pairs.items()):
        bias = {1:.35,2:-.35,3:.25,4:-.25}[group]
        frames, states = generate(seed,group,index,bias,50,plant)
        nominal.append(nominal_mse(plant,frames,states))
        diffs.append(methods["False"]-methods["True"])
    assert len(nominal) == 80
    scores = []
    for path in sorted((HERE/"results/calibration").glob("scores_*.json")):
        data = json.loads(path.read_text())
        assert data["start"] == len(scores)
        scores.extend(data["scores"])
    ranking = np.argsort(scores,kind="stable")
    rows = []
    for index in sorted(set([0,1,2,3,*map(int, ranking[9987:9993])])):
        seed = 202612103201
        frames, _ = generate(seed,0,index,0.,50,plant)
        model = FixedDirectionSIBC(plant,.35,.001,TIMES,control)
        decimal = []
        for frame in frames[:512]:
            step = model.step(frame)
            if step["query"] is not None:
                decimal.append(float(step["query"]["score"]))
        assert len(decimal)==4
        rows.append({"trajectory":index,"fast":scores[index],"decimal":max(decimal),"difference":max(decimal)-scores[index]})
    result = {"paired_episodes":len(nominal),"mean_nominal_window_mse":float(np.mean(nominal)),
              "mean_three_level_minus_bisection":float(np.mean(diffs)),
              "gain_relative_to_nominal":float(np.mean(diffs)/np.mean(nominal)),
              "paired_score_checks":rows, "maximum_absolute_difference":max(abs(r["difference"]) for r in rows)}
    (folder/"score_and_denominator_audit.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k!="paired_score_checks"}))
    if result["maximum_absolute_difference"] > 1e-9:
        raise ValueError("Health calibration and formal point scoring disagree")


if __name__ == "__main__":
    main()
