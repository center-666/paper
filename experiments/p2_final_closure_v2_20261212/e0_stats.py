"""Recompute the formal paired-data statistics while keeping source records read-only."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import beta

HERE = Path(__file__).resolve().parent
FORMAL = HERE.parent / "p2_fair_comparison_20261211"
BASELINES = HERE.parent / "p2_final_baselines_20261212"
HISTORY = HERE.parent / "p2_sibc_bottleneck_20261212"
METHODS = ("NOM", "PC-MC-0.001", "PC-MC-0.01", "AF-original", "SIBC-0.001", "SIBC-0.01")
RISKS = ("0.001", "0.01")
HORIZONS = {"w": "50..561", "f": "0..607"}
BOOTSTRAP_SEED = 202612126704
BOOTSTRAP_REPLICATES = 2000
TOL = 1e-10


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_rows(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def checked_inputs():
    base = read_json(BASELINES / "DATA_MANIFEST.json")["identity"]["artifacts"]
    fair = read_json(FORMAL / "DATA_MANIFEST.json")["hashes"]["experiment"]
    history = read_json(HISTORY / "DATA_MANIFEST.json")["frozen_inputs"]
    checks = (
        (BASELINES, base, ("LOSS_PER_TRIAL.csv", "MAIN_PRECISION_RISK.csv")),
        (FORMAL, fair, ("CONFIGS.json", "PER_TRIAL.csv")),
        (HISTORY, history, ("HISTORY_INTERVAL_SUMMARY.csv", "HISTORY_INTERVAL_DIAGNOSTIC.csv",
                            "BOTTLENECK_HISTORY.csv", "PARAMETER_RETENTION.csv")),
    )
    actual = {}
    for directory, manifest, names in checks:
        for name in names:
            path = directory / name
            observed = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if observed != manifest[name]:
                raise ValueError(f"Registered source differs from input bytes: {path}")
            actual[path.relative_to(HERE.parents[1]).as_posix()] = observed
    return actual


def make_index(rows, key_fields):
    indexed = {}
    for record in rows:
        key = tuple(record[name] for name in key_fields)
        if key in indexed:
            raise ValueError(f"Duplicate key: {key}")
        indexed[key] = record
    return indexed


def verify_pairing(config, per, loss):
    counts = dict(zip(config["groups"], config["confirm_n"], strict=True))
    expected_keys = [(group, str(i)) for group, n in counts.items() for i in range(n)]
    expected_loss = {(g, i, method, window)
                     for g, i in expected_keys for method in METHODS for window in HORIZONS}
    assert set(loss) == expected_loss
    assert len(per) == 40000
    assert config["tol"] == TOL
    groups = defaultdict(set)
    for (group, index, _), source in per.items():
        groups[group, index].add(source["frame_sha256"])
    assert set(groups) == set(expected_keys)
    assert all(len(paths) == 1 for paths in groups.values())
    fingerprints = {next(iter(paths)) for paths in groups.values()}
    assert all(len(h) == 64 and all(c in "0123456789abcdef" for c in h) for h in fingerprints)
    assert len(fingerprints) == len(expected_keys)
    for (group, index, method, window), row in loss.items():
        source = per[group, index, method]
        nom = per[group, index, "NOM"]
        assert float(row["mse"]) == float(source[f"{window}_mse"])
        assert float(row["nominal_mse"]) == float(nom[f"{window}_mse"])
        assert float(row["mse_decrease"]) == float(row["nominal_mse"]) - float(row["mse"])
        for name, source_name in (("max_single_loss", "max_loss"), ("negative_mass", "negative_mass"),
                                  ("cumulative_delta", "cum_delta"), ("negative_steps", "neg_steps"),
                                  ("single", "single"), ("cumulative", "cumulative")):
            assert float(row[name]) == float(source[f"{window}_{source_name}"])
        assert float(row["net_loss"]) == max(0.0, -float(row["cumulative_delta"]))
        assert int(row["single"]) == (float(source[f"{window}_min_delta"]) < -TOL)
        assert int(row["cumulative"]) == (float(row["cumulative_delta"]) < -TOL)
    return expected_keys


def interval(n, size):
    if size == 0:
        return "", ""
    low = float(beta.ppf(.025, n, size - n + 1)) if n else 0.0
    high = float(beta.ppf(.975, n + 1, size - n)) if n < size else 1.0
    return low, high


def boot_interval(diff, groups, rng):
    if len(diff) == 0:
        return "", ""
    boot = np.zeros(BOOTSTRAP_REPLICATES)
    for group in dict.fromkeys(groups):
        values = diff[np.asarray([g == group for g in groups])]
        indices = rng.integers(len(values), size=(BOOTSTRAP_REPLICATES, len(values)))
        boot += values[indices].sum(axis=1)
    return tuple(np.quantile(boot / len(diff), [.025, .975]))


def add_count(record, name, count, size):
    low, high = interval(count, size)
    record.update({f"{name}_n": count, f"{name}_p": count / size if size else "",
                   f"{name}_cp95_low": low, f"{name}_cp95_high": high})


def stat_row(stratum, cohort, label, window, method, keys, loss, per, rng):
    sample = [loss[g, i, method, window] for g, i in keys]
    source = [per[g, i, method] for g, i in keys]
    mse = np.asarray([float(row["mse"]) for row in sample])
    nom = np.asarray([float(row["nominal_mse"]) for row in sample])
    diff = mse - nom
    selected = diff > 0.0
    active = np.asarray([bool(row[f"{window}_first"]) for row in source], dtype=bool)
    size = len(sample)
    assert np.all(diff[~active] == 0)
    low, high = boot_interval(diff, [g for g, _ in keys], rng)
    record = dict(group=stratum, cohort=cohort, cohort_sibc=label, horizon=window,
                  time_range=HORIZONS[window], method=method, N=size,
                  mean_actual_mse_cm2=mse.mean() if size else "",
                  mean_nominal_mse_cm2=nom.mean() if size else "",
                  mean_paired_mse_diff_method_minus_nom_cm2=diff.mean() if size else "",
                  paired_mse_diff_boot95_low_cm2=low, paired_mse_diff_boot95_high_cm2=high,
                  max_actual_mse_increment_cm2=max(0.0, float(diff.max())) if size else "",
                  mean_actual_mse_increment_if_worse_cm2=diff[selected].mean() if selected.any() else "",
                  n_better=int((diff < 0.0).sum()), n_equal=int((diff == 0.0).sum()),
                  n_equal_no_action=int((~active).sum()), n_equal_with_action=int(((diff == 0) & active).sum()),
                  actual_worse_gt_tolerance_n=int((diff > TOL).sum()),
                  mean_negative_conditional_mass_cm2=np.mean([float(r["negative_mass"]) for r in sample]) if size else "",
                  max_single_conditional_loss_cm2=max(float(r["max_single_loss"]) for r in sample) if size else "",
                  min_raw_conditional_change_cm2=min(float(r[f"{window}_min_delta"]) for r in source) if size else "",
                  normal_mean_extra_conditional_mse_cm2=(
                      np.mean([float(r[f"{window}_norm2_mean"]) for r in source]) if size and stratum == "normal" else ""
                  ),
                  actual_event_rule="mse_minus_nominal_gt_0",
                  conditional_event_tolerance_cm2=TOL)
    for name, count in (("actual_worse", int(selected.sum())), ("ever_nonzero", int(active.sum())),
                        ("conditional_single", sum(int(r["single"]) for r in sample)),
                        ("conditional_cumulative", sum(int(r["cumulative"]) for r in sample))):
        add_count(record, name, count, size)
    return record


def formal_statistics(config, per, loss, keys):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    rows = []
    for window in HORIZONS:
        for stratum in (*config["groups"], "all_attacks"):
            eligible = [(g, i) for g, i in keys if g == stratum or (stratum == "all_attacks" and g != "normal")]
            for method in METHODS:
                rows.append(stat_row(stratum, "all", "", window, method, eligible, loss, per, rng))
            if stratum == "normal":
                continue
            for risk in RISKS:
                sibc = f"SIBC-{risk}"
                for cohort in ("sibc_nonzero", "sibc_zero"):
                    subset = [(g, i) for g, i in eligible
                              if bool(per[g, i, sibc][f"{window}_first"]) == (cohort == "sibc_nonzero")]
                    for method in METHODS:
                        rows.append(stat_row(stratum, cohort, sibc, window, method, subset, loss, per, rng))
    return rows


def verify_published_counts(stats):
    data = {(r["group"], r["horizon"], r["method"]): r for r in stats if r["cohort"] == "all"}
    expected = {
        "PC-MC-0.001": (147, .0031085663, .0271821476, 191, 28, 191, 22, 1),
        "PC-MC-0.01": (147, .0041181661, .0319295221, 289, 35, 289, 32, 33),
        "AF-original": (183, .0200598926, .1563652625, 1849, 107, 1931, 100, 3000),
        "SIBC-0.001": (51, .0004709847, .0023607134, 0, 0, 0, 0, 1),
        "SIBC-0.01": (34, .0006328165, .0025948885, 0, 0, 0, 0, 7),
    }
    for method, values in expected.items():
        w = data["all_attacks", "w", method]
        f = data["all_attacks", "f", method]
        normal = data["normal", "f", method]
        assert (w["N"], f["N"], normal["N"]) == (2000, 2000, 3000)
        assert (w["actual_worse_n"], w["actual_worse_gt_tolerance_n"]) == (values[0], values[0])
        assert abs(w["mean_actual_mse_increment_if_worse_cm2"] - values[1]) < 6e-11
        assert abs(w["max_actual_mse_increment_cm2"] - values[2]) < 6e-11
        assert (w["conditional_single_n"], w["conditional_cumulative_n"], f["conditional_single_n"],
                f["conditional_cumulative_n"], normal["ever_nonzero_n"]) == values[3:]
    for row in read_rows(BASELINES / "MAIN_PRECISION_RISK.csv"):
        result = data[row["group"], row["horizon"], row["method"]]
        assert int(row["N"]) == result["N"]
        assert abs(float(row["mse"]) - result["mean_actual_mse_cm2"]) < 1e-14
        for name, new in (("activated", "ever_nonzero"), ("single", "conditional_single"),
                          ("cumulative", "conditional_cumulative")):
            assert int(row[f"{name}_n"]) == result[f"{new}_n"]


def historic_audit(per):
    summaries = read_rows(HISTORY / "HISTORY_INTERVAL_SUMMARY.csv")
    registry = read_rows(HISTORY / "BOTTLENECK_HISTORY.csv")
    diagnostics = defaultdict(list)
    for row in read_rows(HISTORY / "HISTORY_INTERVAL_DIAGNOSTIC.csv"):
        diagnostics[row["group"], row["index"], row["risk"]].append(row)
    registered = make_index((r for r in registry if float(r["rho"]) == 1.0), ("group", "index", "risk"))
    out = []
    for row in summaries:
        group, index, risk = key = (row["group"], row["index"], row["risk"])
        history = registered[key]
        formal = per[group, index, f"SIBC-{risk}"]
        assert history["seed"] == "202612117331" and history["phase"] == "history"
        assert history["physical_sha"] == formal["frame_sha256"]
        assert history["first_nonzero"] == formal["f_first"]
        first = formal["f_first"]
        if group == "normal" or not first or int(first) < 50:
            first_post_onset = formal["w_first"] if group != "normal" else ""
            first_source = "window_fallback_if_available" if group != "normal" else "not_applicable"
        else:
            first_post_onset = first
            first_source = "f_first_ge_50"
        data = dict(row)
        data.update(legacy_original_first_nonzero_risk="0.001", corrected_original_first_nonzero_full=first,
                    corrected_attack_post_onset_first=first_post_onset,
                    attack_post_onset_first_source=first_source, source_frame_sha256=formal["frame_sha256"])
        for prefix in ("current", "history"):
            status = Counter()
            first_reported = ""
            for check in diagnostics[key]:
                if check[f"{prefix}_nonempty"] != "True":
                    status["empty_outer"] += 1
                elif check[f"{prefix}_origin_in_outer_hull"] == "True":
                    status["lp_success"] += 1
                else:
                    # The source only retained fit.success. An unsuccessful
                    # LP status cannot be inferred from the reported distance.
                    status["lp_status_missing"] += 1
                    if not first_reported:
                        first_reported = check["t"]
            assert first_reported == row[f"first_{prefix}_excludes_origin"]
            data.update({f"{prefix}_lp_success_n": status["lp_success"],
                         f"{prefix}_empty_outer_n": status["empty_outer"],
                         f"{prefix}_lp_unsuccessful_status_missing_n": status["lp_status_missing"],
                         f"{prefix}_lp_explicit_infeasible_n": "",
                         f"{prefix}_independent_exclusion_first": ""})
        data["lp_failure_not_counted_as_exclusion"] = "true"
        out.append(data)
    return out


def legacy_null_maximum_audit(per):
    maxima = read_rows(HISTORY / "PARAMETER_RETENTION.csv")
    records = []
    for risk in RISKS:
        rows = [r for r in maxima if r["group"] == "normal" and r["risk"] == risk]
        assert len(rows) == 3000
        for row in rows:
            cutoff = float(row["max_log_e_at_packet"]) + float(np.log(float(risk)))
            formal = per[row["group"], row["index"], f"SIBC-{risk}"]
            records.append(dict(group=row["group"], index=row["index"], risk=risk,
                                frame_sha256=formal["frame_sha256"],
                                queries=int(row["queries"]), max_log_e_at_packet=row["max_log_e_at_packet"],
                                max_cutoff_log_e_plus_log_epsilon=cutoff,
                                evidence_excluded_true_null_at_packet=int(cutoff > 0.0),
                                legacy_excluded_any=int(row["excluded_any"]),
                                legacy_first_exclusion=row["first_exclusion"],
                                formal_first_nonzero_absolute_time=formal["f_first"],
                                formal_ever_nonzero=int(bool(formal["f_first"]))))
    count = Counter((r["risk"], r["evidence_excluded_true_null_at_packet"]) for r in records)
    mismatch = {(r["risk"], r["index"]) for r in records
                if r["legacy_excluded_any"] != r["evidence_excluded_true_null_at_packet"]}
    assert count["0.001", 1] == 2 and count["0.01", 1] == 11
    assert mismatch == {("0.001", "2267"), ("0.01", "908")}
    return records


def summarize_loss_timing(config, per, keys):
    timing = make_index(read_rows(HERE / "ACTIVATION_RISK_TIMING.csv"),
                        ("group", "index", "epsilon", "horizon"))
    assert len(timing) == len(keys) * len(RISKS) * len(HORIZONS)
    for (group, index, risk, horizon), row in timing.items():
        pc = per[group, index, f"PC-MC-{risk}"]
        sibc = per[group, index, f"SIBC-{risk}"]
        assert pc["frame_sha256"] == sibc["frame_sha256"] == row["frame_sha256"]
        assert row["pc_first"] == pc["f_first"]
        assert row["sibc_first"] == sibc["f_first"]
        before = float(row["pc_loss_before"])
        since = float(row["pc_loss_from_sibc_first"])
        assert abs(before + since - float(pc[f"{horizon}_negative_mass"])) < 1e-12
        assert int(row["pc_loss_steps_before"]) + int(row["pc_loss_steps_from_sibc_first"]) == int(pc[f"{horizon}_neg_steps"])
        assert float(row["pc_loss_during_sibc_activity"]) <= since + 1e-12
    rows = []
    for risk in RISKS:
        for horizon in HORIZONS:
            window = [row for key, row in timing.items() if key[2:] == (risk, horizon)]
            for group in (*config["groups"], "all_attacks"):
                members = [r for r in window if r["group"] == group
                           or (group == "all_attacks" and r["group"] != "normal")]
                for order in ("all", "pc_first", "sibc_first", "tie", "neither"):
                    source = [r for r in members if order == "all" or r["order"] == order]
                    size = len(source)
                    if not size:
                        continue
                    before = np.array([float(r["pc_loss_before"]) for r in source])
                    since = np.array([float(r["pc_loss_from_sibc_first"]) for r in source])
                    during = np.array([float(r["pc_loss_during_sibc_activity"]) for r in source])
                    before_steps = np.array([int(r["pc_loss_steps_before"]) for r in source])
                    since_steps = np.array([int(r["pc_loss_steps_from_sibc_first"]) for r in source])
                    sibc_never = np.array([r["sibc_first"] == "" for r in source], dtype=bool)
                    total = before.sum() + since.sum()
                    rows.append(dict(
                        group=group, epsilon=risk, horizon=horizon, time_range=HORIZONS[horizon], order=order,
                        N=size, sibc_never_nonzero_n=int(sibc_never.sum()),
                        pc_any_loss_steps_before_n=int((before_steps > 0).sum()),
                        pc_any_loss_steps_from_sibc_first_n=int((since_steps > 0).sum()),
                        pc_any_loss_steps_both_sides_n=int(((before_steps > 0) & (since_steps > 0)).sum()),
                        pc_loss_steps_before_n=int(before_steps.sum()), pc_loss_steps_from_sibc_first_n=int(since_steps.sum()),
                        pc_total_loss_cm2=total, pc_loss_before_cm2=before.sum(), pc_loss_since_cm2=since.sum(),
                        pc_loss_during_sibc_active_cm2=during.sum(),
                        pc_loss_sibc_never_active_cm2=before[sibc_never].sum(),
                        pc_loss_before_sibc_first_among_sibc_ever_active_cm2=before[~sibc_never].sum(),
                        pc_loss_before_share=before.sum()/total if total else "",
                        pc_loss_since_share=since.sum()/total if total else "",
                    ))
    return rows


def main():
    sources = checked_inputs()
    config = read_json(FORMAL / "CONFIGS.json")
    per = make_index(read_rows(FORMAL / "PER_TRIAL.csv"), ("group", "index", "method"))
    loss = make_index(read_rows(BASELINES / "LOSS_PER_TRIAL.csv"), ("group", "index", "method", "horizon"))
    keys = verify_pairing(config, per, loss)
    stats = formal_statistics(config, per, loss, keys)
    verify_published_counts(stats)
    outer = historic_audit(per)
    coverage = legacy_null_maximum_audit(per)
    write_rows(HERE / "ACTUAL_MSE_DEGRADATION.csv", stats)
    write_rows(HERE / "HISTORICAL_OUTER_AUDIT.csv", outer)
    write_rows(HERE / "LEGACY_NULL_COVERAGE_CHECK.csv", coverage)
    timing = summarize_loss_timing(config, per, keys)
    write_rows(HERE / "ACTIVATION_RISK_TIMING_STRATIFIED.csv", timing)
    audit = {
        "formal_data_commit": "210baf62",
        "processed_baseline_commit": "1cf0b84e",
        "formal_confirm_seed": config["confirm_seed"],
        "source_hash_rule": "SHA-256, LF-normalized text",
        "verified_against_existing_manifests": sources,
        "physical_trials": len(keys),
        "per_trial_rows": len(per),
        "loss_rows": len(loss),
        "actual_mse_summary_rows": len(stats),
        "historical_outer_summary_rows": len(outer),
        "normal_packet_maximum_audit_rows": len(coverage),
        "activation_risk_timing_summary_rows": len(timing),
        "bootstrap_seed": BOOTSTRAP_SEED,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
    }
    (HERE / "E0_INPUT_AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
