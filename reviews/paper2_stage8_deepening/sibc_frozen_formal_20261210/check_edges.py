"""Exercise zero output and certificate failure handling at normal entry points."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import formal_method
from formal_experiment import plant_config
from formal_method import FixedDirectionSIBC

experiment = formal_method.experiment


def check():
    plant = plant_config()
    silent = FixedDirectionSIBC(plant, .35, .001, (0, 1, 2), experiment.control)
    for t in range(3):
        output = silent.step((t, False, float(silent.prior[0]), None))
        assert not any(output["action"]) and output["reason"] == "zero"

    frames, _ = experiment.record(202612103100, 1, 0, .35)
    method = FixedDirectionSIBC(plant, .35, .001, experiment.TIMES, experiment.control)
    first_action = None
    forced_output = None
    next_output = None
    empty_output = None
    for frame in frames[:385]:
        if frame[0] == 300:
            saved = method.intervals
            method.intervals = {}
            empty_output = method.step(frame)
            method.intervals = saved
        elif frame[0] == 383:
            with patch.object(formal_method, "certify", return_value={"certified": False, "reason": "node_budget"}):
                forced_output = method.step(frame)
        else:
            result = method.step(frame)
            if frame[0] == 255:
                first_action = result
            if frame[0] == 384:
                next_output = result
    assert any(first_action["action"])
    assert not any(empty_output["action"])
    assert not any(forced_output["action"]) and forced_output["reason"] == "unresolved_certificate"
    assert any(next_output["action"])
    result = {"silent_initial_steps": 3, "empty_interval_zero": True,
              "forced_unresolved_zero": True, "previous_certificate_resumes": True}
    (Path(__file__).resolve().parent / "edge_checks.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    check()
