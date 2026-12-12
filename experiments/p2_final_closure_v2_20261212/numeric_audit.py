"""Independent finite-precision audit of selected accepted low-projection tests."""
import csv
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from mpmath import mp, iv

HERE = Path(__file__).resolve().parent
mp.dps = 65
iv.dps = 65


def curve(b, marks, a, curvature, z, denominator, context):
    score = a*b-curvature*b*b/2-denominator
    slope = a-curvature*b
    for mark in marks:
        x = mark-b
        power = z*x*x/2
        factor = context.expm1(power)
        score += context.log(-context.expm1(-power))
        slope -= z*x/factor
    return score, slope


def upper_end(interval):
    return mp.make_mpf(interval._mpi_[1])


def lower_end(interval):
    return mp.make_mpf(interval._mpi_[0])


def audit_segment(lo, hi, values, intervals, cut):
    """Bracket a stationary point and verify the full-segment tangent bound."""
    if lo == hi and lo in values[0]:
        return mp.ninf, mp.ninf, "valid"
    left, right = lo, hi
    upper = mp.inf
    lower = mp.ninf
    for n in range(80):
        b = (left+right)/2
        if b in values[0]:
            return upper, lower, "unresolved"
        value, slope = curve(b, *values, mp)
        candidate = value+max((lo-b)*slope, (hi-b)*slope)
        if (candidate < cut-mp.mpf("1e-25") or value >= cut
                or n == 79 or lo == hi):
            mid = iv.mpf(b)
            value_i, slope_i = curve(mid, *intervals, iv)
            tangent_left = value_i+(iv.mpf(lo)-mid)*slope_i
            tangent_right = value_i+(iv.mpf(hi)-mid)*slope_i
            upper = min(upper, max(upper_end(tangent_left), upper_end(tangent_right)))
            lower = max(lower, lower_end(value_i))
            if upper < cut:
                return upper, lower, "valid"
            if lower >= cut:
                return upper, lower, "wrong_acceptance"
        if slope > 0:
            left = b
        else:
            right = b
    return upper, lower, "unresolved"


def audit_case(case):
    marks = [mp.mpf(x) for x in case["marks"]]
    marks_i = [iv.mpf(x) for x in case["marks"]]
    q = list(map(mp.mpf, case["q"]))
    cap = mp.mpf(case["cap"])
    target = mp.mpf(float(case["level"]*case["unit"]))
    cut = mp.mpf(case["threshold"])
    search_cut = mp.mpf(case["threshold"]-case["guard"])
    z = mp.mpf(case["z"])
    rows = []
    for k, coefficient in enumerate(q):
        lo,hi = -cap,cap
        # Use the outward adjacent floats around the native division boundary.
        if coefficient > 0:
            hi = min(hi,mp.mpf(math.nextafter(float(target/coefficient),math.inf)))
        elif coefficient < 0:
            lo = max(lo,mp.mpf(math.nextafter(float(target/coefficient),-math.inf)))
        if lo > hi:
            continue
        parts = sorted({lo,hi,*[mark for mark in marks[k:] if lo<mark<hi]})
        segments = list(zip(parts[:-1],parts[1:])) if len(parts)>1 else [(lo,hi)]
        terms = case["log_den"][k:]
        denom = sum(map(mp.mpf,terms))
        denom_i = sum(map(iv.mpf,terms))
        a, h = case["linear"][k], case["curvature"][k]
        values = (marks[k:], mp.mpf(a), mp.mpf(h), z, denom)
        intervals = (marks_i[k:], iv.mpf(a), iv.mpf(h), iv.mpf(case["z"]), denom_i)
        for segment, (l,r) in enumerate(segments):
            upper, lower, status = audit_segment(l,r,values,intervals,cut)
            rows.append(dict(group=case["group"],index=case["index"],time=case["time"],
                             epsilon=case["epsilon"],candidate_group=k,level=case["level"],
                             projection_floor=mp.nstr(target,18),bad_interval_lo=mp.nstr(lo,22),
                             bad_interval_hi=mp.nstr(hi,22),segment=segment,
                             left=mp.nstr(l,22),right=mp.nstr(r,22),log_threshold=mp.nstr(cut,20),
                             native_search_threshold=mp.nstr(search_cut,20),verified_log_upper=mp.nstr(upper,20),
                             verified_witness_lower=mp.nstr(lower,20),margin=mp.nstr(cut-upper,20),
                             result=status,allowed=case["allowed"],output_l1=sum(abs(x) for x in case["published"]),
                             native_warning=case["warning"],truth_excluded=case["truth_excluded"]))
    return rows


def main():
    source = HERE/"NUMERIC_CASES.jsonl"
    cases = [json.loads(line) for line in source.open(encoding="utf8")]
    rare = [c for c in cases if c["warning"] or c["truth_excluded"] or not c["allowed"] or c["group"]=="normal"]
    print(f"High precision audit on all {len(cases)} saved accepts (rare flags: {len(rare)})",flush=True)
    rows = []
    with ProcessPoolExecutor(6) as pool:
        for block in pool.map(audit_case,cases):
            rows.extend(block)
    with (HERE/"NUMERIC_CHECKS.csv").open("w",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    state = dict(saved_cases=len(cases), selected=len(cases), high_priority_total=len(rare),
                 priority_selected=len(rare), segments=len(rows),
                 wrong_acceptances=sum(r["result"]=="wrong_acceptance" for r in rows),
                 unresolved=sum(r["result"]=="unresolved" for r in rows),
                 minimum_margin=min(float(r["margin"]) for r in rows),
                 minimum_margin_against_native_cut=min(float(r["native_search_threshold"])-float(r["verified_log_upper"])
                                                       for r in rows),
                 scope="binary64 cached coefficients treated as exact inputs; 65-digit independent interval evaluations")
    (HERE/"NUMERIC_AUDIT_STATUS.json").write_text(json.dumps(state,indent=2)+"\n",encoding="utf8")
    print(state,flush=True)


if __name__=="__main__":
    main()
