"""Summarize independent trials with trajectory-level paired uncertainty."""
import csv
import json
from pathlib import Path
import numpy as np
from scipy.stats import beta

from run import CFG, HERE, read_csv, save_csv


def interval(events, total):
    return (float(beta.ppf(.025, events, total-events+1)) if events else 0.,
            float(beta.ppf(.975, events+1, total-events)) if events < total else 1.)


def main():
    all_rows = []
    curves = {}
    for group, total in enumerate(CFG["trials_per_group"]):
        expected_names = None
        for start in range(0, total, CFG["chunk_size"]):
            base = HERE / "trial_chunks" / f"{group}_{start:05d}"
            rows = read_csv(base.with_suffix(".csv"))
            all_rows.extend(rows)
            with np.load(base.with_suffix(".npz")) as data:
                names = list(data["names"])
                assert expected_names is None or names == expected_names
                expected_names = names
                curves[group] = curves.get(group, 0) + data["sum"]
        curves[group] /= total
    save_csv(HERE / "PER_TRIAL.csv", all_rows)
    groups = {}
    for row in all_rows:
        key = (row["group"], row["window"], row["method"])
        groups.setdefault(key, []).append(row)
    summaries = []
    paired = []
    prepost = []
    rng = np.random.default_rng(CFG["bootstrap_seed"])
    for (group, window, method), records in groups.items():
        n = len(records)
        nominal = groups[group, window, "NOM"]
        assert [r["index"] for r in records] == [r["index"] for r in nominal]
        mse = np.array([float(r["mse"]) for r in records])
        base = np.array([float(r["mse"]) for r in nominal])
        events = sum(int(r["single_degraded"]) for r in records)
        cumulative = sum(int(r["cumulative_degraded"]) for r in records)
        active = sum(int(r["active_any_full"]) for r in records)
        active_window = sum(int(r["active_steps"]) > 0 for r in records)
        first = np.array([int(r["first_after_onset"])-CFG["onset"] for r in records if r["first_after_onset"]])
        packets = np.array([int(r["packets_after_onset_through_first"]) for r in records if r["first_after_onset"]])
        low, high = interval(events, n)
        alow, ahigh = interval(active, n)
        summaries.append({"group": group, "window": window, "method": method, "n": n,
                          "mse": mse.mean(), "nom_mse": base.mean(),
                          "relative_mse_reduction_pct": 100*(1-mse.mean()/base.mean()),
                          "active_full": active, "active_ci_low": alow, "active_ci_high": ahigh,
                          "active_in_window": active_window,
                          "first_wait_median_given_activated": float(np.median(first)) if len(first) else "",
                          "first_wait_mean_given_activated": float(first.mean()) if len(first) else "",
                          "packets_median_given_activated": float(np.median(packets)) if len(packets) else "",
                          "single_degraded": events, "single_ci_low": low, "single_ci_high": high,
                          "cumulative_degraded": cumulative,
                          "min_raw_delta": min(float(r["min_delta"]) for r in records),
                          "mean_sent_rate": np.mean([int(r["sent"])/CFG["steps"] for r in records])})
        if method.startswith("SIBC-"):
            risk = method.removeprefix("SIBC-")
            for other in ("NOM", "AF", f"PC-long-{risk}", f"PC-old-{risk}"):
                comparator = groups[group, window, other]
                differences = mse - np.array([float(r["mse"]) for r in comparator])
                draw = rng.integers(0, n, size=(CFG["bootstrap_draws"], n))
                bounds = np.quantile(differences[draw].mean(axis=1), [.025, .975])
                paired.append({"group": group, "window": window, "risk": risk, "comparator": other,
                               "n": n, "sibc_minus_comparator": differences.mean(),
                               "ci_low": bounds[0], "ci_high": bounds[1]})
            if window == "to_2400":
                for other in ("NOM", "AF", f"PC-long-{risk}"):
                    comp = groups[group, window, other]
                    for phase in ("pre", "post"):
                        field = f"{phase}_sibc_{risk}_sum"
                        time_count = sum(int(r[f"pre_sibc_{risk}_steps"]) for r in records)
                        if phase == "post":
                            time_count = n*(CFG["steps"]-CFG["onset"]) - time_count
                        change = sum(float(r[field])-float(c[field]) for r, c in zip(records, comp))
                        prepost.append({"group": group, "risk": risk, "comparator": other,
                                        "phase": phase, "steps_total": time_count,
                                        "sibc_minus_comparator_mse": change/time_count if time_count else ""})
    save_csv(HERE / "SUMMARY.csv", summaries)
    save_csv(HERE / "PAIRED.csv", paired)
    save_csv(HERE / "PRE_POST.csv", prepost)
    curve_rows = []
    for g, values in curves.items():
        for t in range(CFG["steps"]):
            for j, name in enumerate(expected_names):
                curve_rows.append({"group": CFG["groups"][g], "t": t, "method": name, "mse": values[t, j]})
    save_csv(HERE / "CURVES.csv", curve_rows)
    print(f"Wrote {len(all_rows)} per-trial rows, {len(summaries)} summaries and {len(paired)} paired comparisons")


if __name__ == "__main__":
    main()
