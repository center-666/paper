# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pymupdf==1.28.2","numpy==2.5.5"]
# ///
"""Read-only checks of final manuscript statistics, equations, and figure inputs."""
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile
import csv
import gzip
import hashlib
import json
import re
import unicodedata

import numpy as np
import pymupdf
from docx import Document

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NAME = "SIBC_华理学报定稿"
source = (HERE / "manuscript.md").read_text(encoding="utf8")
doc = Document(HERE / f"{NAME}.docx")
summary = json.loads((DATA / "summary.json").read_text())
indexed = {(r["phase"], r["Z"], r["method"]): r for r in summary}
origin = HERE.parent / "hlust_review_20261213"
for copied in DATA.iterdir():
    if copied.name in ("representative.json", "representative.npz"):
        continue
    original = origin / "rerun1000" / copied.name
    assert copied.read_bytes() == original.read_bytes(), copied.name
identity = json.loads((DATA / "RUN_ID.json").read_text())
for name, expected_hash in identity["sources"].items():
    original = origin / name.replace("\\", "/")
    content = original.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(content).hexdigest() == expected_hash, name

with gzip.open(DATA / "per_trial.csv.gz", "rt", encoding="utf8") as stream:
    trials = list(csv.DictReader(stream))
groups = defaultdict(list)
for row in trials:
    phase = "random" if row["group"].startswith("random") else "fixed_normal" if row["group"] == "fixed0" else "fixed_attack"
    groups[phase, int(row["Z"]), row["method"]].append(row)

for key, aggregate in indexed.items():
    rows = groups[key]
    assert len(rows) == aggregate["n"]
    mean = np.mean([float(r["mse"]) for r in rows])
    baseline = np.mean([float(r["nominal"]) for r in rows])
    assert abs(mean - aggregate["mse"]) < 1e-13
    assert abs(100 * (baseline - mean) / baseline - aggregate["reduction"]) < 1e-10
    for column in ("single", "actual", "active", "preactive"):
        assert sum(int(r[column]) for r in rows) == aggregate[column]
    assert abs(max(float(r["peak"]) for r in rows) - aggregate["peak"]) < 1e-13
    assert np.median([float(r["wait"]) for r in rows]) == aggregate["wait"]

expected_fixed = []
expected_random = []
risk_results = []
for z in (2, 4):
    means = np.genfromtxt(DATA / f"mean_Z{z}.csv", delimiter=",", names=True)
    assert len(means) == 1000
    for method in ("NOM", "PC", "AF", "SIBC"):
        value = indexed["fixed_attack", z, method]
        assert abs(np.mean(means[method][50:562]) - value["mse"]) < 1e-13
        wait = "—" if method in ("NOM", "AF") else str(int(value["wait"]))
        rest = ["—"] * 3 if method == "NOM" else [f'{value["reduction"]:.1f}', str(value["single"]), str(value["actual"])]
        expected_fixed.append([str(z), method, f'{value["mse"]:.5f}', rest[0], wait, rest[1], rest[2]])
    for method, label in (("point_step", "点估计"), ("SIBC", "区间")):
        value = indexed["random", z, method]
        expected_random.append([str(z), label, f'{value["reduction"]:.2f}', str(value["single"]), str(value["actual"])])
    fixed = groups["fixed_attack", z, "SIBC"]
    assert sum(int(r["full_single"]) for r in fixed) == 0
    random = groups["random", z, "SIBC"]
    bad = [r for r in random if int(r["single"])]
    assert all(int(r["preactive"]) for r in bad)
    point_bad = {r["group"] + ":" + r["index"] for r in groups["random", z, "point_step"] if int(r["single"])}
    interval_bad = {r["group"] + ":" + r["index"] for r in bad}
    assert all(abs(float(r["bias"])) <= .2 for r in groups["random", z, "point_step"] if r["group"] + ":" + r["index"] in point_bad - interval_bad)
    normal = groups["fixed_normal", z, "SIBC"]
    normal_point = groups["fixed_normal", z, "point_step"]
    assert {(r["group"], r["index"]) for r in normal if int(r["active"])} == {(r["group"], r["index"]) for r in normal_point if int(r["active"])}
    risk_results.append({"Z": z, "fixed_attack_n": len(fixed), "fixed_full_conditional_increase": 0,
        "random_n": len(random), "random_pre_attack_activations_with_conditional_increase": len(bad),
        "normal_n": len(normal), "normal_nonzero_compensation": sum(int(r["active"]) for r in normal),
        "normal_interval_loss_peak": max(float(r["peak"]) for r in normal),
        "normal_point_loss_peak": max(float(r["peak"]) for r in normal_point)})

assert [[c.text for c in r.cells] for r in doc.tables[1].rows[1:]] == expected_fixed
assert [[c.text for c in r.cells] for r in doc.tables[2].rows[1:]] == expected_random
assert len(doc.tables) == 3 and len(doc.inline_shapes) == 3
with ZipFile(HERE / f"{NAME}.docx") as archive:
    assert len([n for n in archive.namelist() if n.startswith('word/media/') and n.endswith('.svg')]) == 3
assert len(doc.element.xpath(".//*[local-name()='svgBlip']")) == 3
labels = [s for s in doc.element.xpath(".//m:oMathPara//m:t/text()") if re.fullmatch(r"\(\d+\)", s)]
assert labels == [f"({n})" for n in range(1, 14)]
assert [int(n) for n in re.findall(r"\\tag\{(\d+)\}", source)] == list(range(1, 14))
math_count = len(doc.element.xpath(".//m:oMath"))
assert math_count > 220
assert "Cambria Math" in doc.settings.element.xml
for target in re.findall(r"式（(\d+)）", source):
    assert 1 <= int(target) <= 13

intro = source.split("## 0　引言")[1].split("## 1　")[0]
first_citations = []
for start, end in re.findall(r"\[(\d+)(?:[–-](\d+))?\]", intro):
    for number in range(int(start), int(end or start) + 1):
        if number not in first_citations:
            first_citations.append(number)
assert first_citations == list(range(1, 29))
references = source.split("## 参考文献")[1].split("## Compensation")[0]
old = (HERE.parent / "hlust_review_20261213/manuscript.md").read_text(encoding="utf8")
old_references = old.split("## 参考文献")[1].split("## Compensation")[0]
assert references.strip() == old_references.strip()
assert re.findall(r"(?m)^\[(\d+)\]", references) == [str(i) for i in range(1, 30)]

with pymupdf.open(HERE / f"{NAME}.pdf") as pdf:
    assert 8 <= len(pdf) <= 9
    page_count = len(pdf)
    assert sum(len(p.get_images()) for p in pdf) == 0
    pages = [unicodedata.normalize("NFKC", p.get_text()) for p in pdf]
    pdf_text = "\n".join(pages)
    assert "ε" in pdf_text
    for forbidden in ("202612131701", "独立复核", "15.28%", "26.47%", "15.17%", "26.23%", "Attacksin", "1-8", "见补充材料", "记录密度", "待验下界", "最不利情形", "补偿模块"):
        assert forbidden not in pdf_text and forbidden not in source, forbidden
    for percentage in ("15.3%", "26.5%"):
        assert percentage in pdf_text
    assert "Fig. 1" in pages[1] and "Fig. 2" in pages[4] and "Fig. 3" in pages[5]
    assert "AF 连续修正" in pages[4]
assert len(list((HERE / "pages").glob("page_*.png"))) == page_count

with np.load(DATA / "representative.npz") as archive:
    trace = archive["trace"]
    first, following = int(archive["first"]), int(archive["next"])
    selected = json.loads((DATA / "representative.json").read_text())
    assert hashlib.sha256(trace.tobytes()).hexdigest() == selected["trace_sha256"]
    original_example = origin / "rerun1000" / f'example_Z2_{selected["index"]:05d}.npz'
    if original_example.exists():
        with np.load(original_example) as original:
            assert np.array_equal(trace, original["trace"])
    subgroup = [r for r in groups["fixed_attack", 2, "SIBC"] if r["group"] == "fixed1"]
    assert first - 50 == np.median([int(r["wait"]) for r in subgroup])
    compensation = trace[:, 9:11]
    improvement = np.sum((2 * trace[:, 5:7] - compensation) * compensation, axis=1)
    assert np.max(np.abs(np.sum(compensation**2, axis=1) - trace[:, 13])) < 1e-13
    assert np.all(improvement >= trace[:, 13] - 1e-10)
    assert 10 <= following - first - 1 <= 18
    assert not trace[first + 1:following, 0].any()
    assert np.all(np.diff(np.linalg.norm(compensation[first:following], axis=1)) < 0)
with gzip.open(DATA / "calibration.csv.gz", "rt", encoding="utf8") as stream:
    calibration = list(csv.DictReader(stream))
thresholds = json.loads((DATA / "thresholds.json").read_text())
assert len(calibration) == 40000
for z in (2, 4):
    values = [float(r["maximum_statistic"]) for r in calibration if int(r["Z"]) == z]
    assert len(values) == 20000
    assert np.allclose(np.quantile(values, [.99, .9995]), thresholds[str(z)], atol=1e-12, rtol=0)

result = {"pages": page_count, "editable_math_objects": math_count, "numbered_equations": list(range(1, 14)),
    "figures": 3, "data_tables": 2, "pdf_figures_vector": True, "docx_svg_figures_with_600dpi_png_fallback": True,
    "abstract_han_characters": len(re.findall(r"[\u4e00-\u9fff]", source.split("**摘要**")[1].split("**关键词**")[0])),
    "reference_count": 29, "first_citation_order": first_citations,
    "evaluation_window": {"start": 50, "end_inclusive": 561, "samples": 512},
    "risk_checks": risk_results,
    "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE / f"{NAME}.docx", HERE / f"{NAME}.pdf", HERE / "manuscript.md"]}}
(HERE / "delivery_checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
print(json.dumps(result, ensure_ascii=False, indent=2))
