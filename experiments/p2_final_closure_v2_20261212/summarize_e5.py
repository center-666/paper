"""Recompute E5 summaries with trajectory-paired percentile intervals."""
from __future__ import annotations

import csv
from itertools import groupby
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "E5_PROTOCOL.json").read_text(encoding="utf8"))
RANDOM = PROTOCOL["random_onset"]
WIDE = PROTOCOL["paired_wide_prior"]
TOL = PROTOCOL["degradation_tolerance_cm2"]


def read(name):
    with (HERE / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, rows):
    with (HERE / name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def clopper_pearson(k, n):
    return (float(beta.ppf(.025, k, n-k+1)) if k else 0.,
            float(beta.ppf(.975, k+1, n-k)) if k < n else 1.)


def values(rows, name):
    return np.asarray([float(row[name]) for row in rows], dtype=float)


def interval(difference, rng):
    size = len(difference)
    if not size:
        return "", "", ""
    ids = rng.integers(size, size=(PROTOCOL["bootstrap_draws"], size))
    limits = np.quantile(difference[ids].mean(axis=1), [.025, .975])
    return difference.mean(), *limits


def summarize(rows, comparison, horizon, rng):
    n = len(rows)
    assert n and [r["frame_sha256"] for r in rows] == [r["frame_sha256"] for r in comparison]
    assert len({r["frame_sha256"] for r in rows}) == n
    mse = values(rows, f"{horizon}_mse")
    mse_nominal = values(rows, f"{horizon}_nominal_mse")
    mse_pair = interval(mse-values(comparison, f"{horizon}_mse"), rng)
    mse_nom_pair = interval(mse-mse_nominal, rng)
    active_wait = sorted(float(r["wait_after_onset"]) for r in rows if r["wait_after_onset"])
    median_rank = math.ceil(n/2)
    paired_waits = [int(r["wait_after_onset"])-int(b["wait_after_onset"])
                    for r, b in zip(rows, comparison, strict=True)
                    if r["wait_after_onset"] and b["wait_after_onset"]]
    pair_mean, pair_low, pair_high = interval(np.asarray(paired_waits), rng)
    first_send_waits = [int(r["first_attacked_send"])-int(r["onset"]) for r in rows
                        if r["first_attacked_send"]]
    wait_attacked = [int(r["wait_from_first_attacked_send"]) for r in rows
                     if r["wait_from_first_attacked_send"]]
    original_active = sum(bool(r["wait_after_onset"]) for r in comparison)
    first_after_start_w = [r["first_action_in_window"] for r in rows if r["first_action_in_window"]]
    single = sum(int(r[f"{horizon}_single"]) for r in rows)
    cumulative = sum(int(r[f"{horizon}_cumulative"]) for r in rows)
    actual_worse = np.count_nonzero(mse-mse_nominal > TOL)
    single_ci = clopper_pearson(single, n)
    cumulative_ci = clopper_pearson(cumulative, n)
    actual_ci = clopper_pearson(actual_worse, n)
    return {
        "N": n,
        "window": horizon,
        "mean_mse_cm2": mse.mean(),
        "nominal_mean_mse_cm2": mse_nominal.mean(),
        "relative_mse_reduction_vs_nominal_percent": 100*(1 - mse.mean()/mse_nominal.mean()),
        "mse_minus_nominal_mean_cm2": mse_nom_pair[0],
        "mse_minus_nominal_ci95_low_cm2": mse_nom_pair[1],
        "mse_minus_nominal_ci95_high_cm2": mse_nom_pair[2],
        "mse_minus_comparator_mean_cm2": mse_pair[0],
        "mse_minus_comparator_ci95_low_cm2": mse_pair[1],
        "mse_minus_comparator_ci95_high_cm2": mse_pair[2],
        "mse_higher_than_nominal_n": actual_worse,
        "actual_mse_degradation_proportion_ci95_low": actual_ci[0],
        "actual_mse_degradation_proportion_ci95_high": actual_ci[1],
        "single_condition_degradation_n": single,
        "single_condition_degradation_proportion_ci95_low": single_ci[0],
        "single_condition_degradation_proportion_ci95_high": single_ci[1],
        "cumulative_condition_degradation_n": cumulative,
        "cumulative_condition_degradation_proportion_ci95_low": cumulative_ci[0],
        "cumulative_condition_degradation_proportion_ci95_high": cumulative_ci[1],
        "mean_cumulative_condition_improvement_cm2": values(rows, f"{horizon}_cumulative_delta").mean(),
        "worst_single_condition_loss_cm2": values(rows, f"{horizon}_max_loss").max(),
        "mean_cumulative_negative_condition_part_cm2": values(rows, f"{horizon}_negative_mass").mean(),
        "first_attacked_send_n": len(first_send_waits),
        "first_attacked_send_delay_median_if_sent": np.median(first_send_waits) if first_send_waits else "",
        "pre_onset_nonzero_n": sum(int(r["active_before_onset_steps"]) > 0 for r in rows),
        "window_nonzero_n": len(first_after_start_w),
        "post_onset_activated_n": len(active_wait),
        "post_onset_unactivated_n": n-len(active_wait),
        "post_onset_activated_comparator_n": original_active,
        "post_onset_wait_median_all_samples": active_wait[median_rank-1] if len(active_wait) >= median_rank else "",
        "post_onset_wait_median_if_activated": np.median(active_wait) if active_wait else "",
        "wait_from_first_attacked_send_median_if_both_observed": np.median(wait_attacked) if wait_attacked else "",
        "action_before_first_attacked_send_n": sum(x < 0 for x in wait_attacked),
        "post_onset_wait_paired_both_active_n": len(paired_waits),
        "post_onset_wait_minus_comparator_if_both_active_mean_steps": pair_mean,
        "paired_wait_ci95_low_steps": pair_low,
        "paired_wait_ci95_high_steps": pair_high,
        "mean_uplink_rate_percent": 100*values(rows, "sent").mean()/608,
    }


def cdf(rows, kind, group, method):
    n = len(rows)
    delays = [int(r["wait_after_onset"]) for r in rows if r["wait_after_onset"]]
    for delay in range(max(608-int(r["onset"]) for r in rows)):
        yield dict(study=kind, group=group, method=method, wait_steps=delay,
                   first_activation_ever_by_wait_n=sum(t <= delay for t in delays), N=n)


def main():
    random = read("RANDOM_ONSET.csv")
    wide = read("WIDE_PRIOR_PAIRED.csv")
    random_hashes = {r["frame_sha256"] for r in random}
    wide_hashes = {r["frame_sha256"] for r in wide}
    assert len(random) == len(random_hashes)*6 == 2400
    assert len(wide) == len(wide_hashes)*2 == 1000
    assert not random_hashes & wide_hashes
    assert all(int(r["window_end"])-int(r["onset"])+1 == 400 and
               int(r["window_start"]) == int(r["onset"]) and 20 <= int(r["onset"]) <= 200 for r in random)
    assert all(r["window_start"] == "50" and r["window_end"] == "561" for r in wide)
    assert not any(int(r["prior_endpoint_above_original_cap_seen"]) for r in wide if r["prior"] == "original")
    assert any(int(r["prior_endpoint_above_original_cap_seen"]) for r in wide if r["prior"] == "wide")

    rng = np.random.default_rng(PROTOCOL["bootstrap_seed"])
    summary, curve = [], []
    for group, records in groupby(random, key=lambda r: r["group"]):
        records = list(records)
        comparator = sorted((r for r in records if r["method"] == "NOM"), key=lambda r: int(r["index"]))
        assert len(comparator) == RANDOM["count_per_group"]
        for method in dict.fromkeys(r["method"] for r in records):
            arm = sorted((r for r in records if r["method"] == method), key=lambda r: int(r["index"]))
            summary.extend(dict(study="random_onset", group=group, method=method, comparator="NOM",
                                **summarize(arm, comparator, horizon, rng)) for horizon in ("w", "f"))
            curve.extend(cdf(arm, "random_onset", group, method))
    comparator = [r for r in wide if r["prior"] == "original"]
    for name in ("original", "wide"):
        arm = [r for r in wide if r["prior"] == name]
        summary.extend(dict(study="wide_prior", group=WIDE["group"], method=name, comparator="original",
                            **summarize(arm, comparator, horizon, rng)) for horizon in ("w", "f"))
        curve.extend(cdf(arm, "wide_prior", WIDE["group"], name))
    write("E5_SUMMARY.csv", summary)
    write("E5_ACTIVATION_CDF.csv", curve)


if __name__ == "__main__":
    main()
