# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pymupdf==1.28.2","numpy==2.5.5"]
# ///
"""Validate the 2000-step submission, its archived statistics, and rendered files."""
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
NAME = "SIBC_华理学报送审版"
SOURCE = (HERE / "manuscript.md").read_text(encoding="utf8")

with gzip.open(DATA / "per_trial.csv.gz", "rt", encoding="utf8") as stream:
    trials = list(csv.DictReader(stream))
groups = defaultdict(list)
for row in trials:
    if row["group"].startswith("random"):
        phase = "random"
    elif row["group"] == "fixed0":
        phase = "fixed_normal"
    else:
        phase = "fixed_attack"
    groups[phase, int(row["Z"]), row["method"]].append(row)

summary = json.loads((DATA / "summary.json").read_text(encoding="utf8"))
indexed = {(item["phase"], item["Z"], item["method"]): item for item in summary}
for z in (2, 4):
    expected_counts = {"fixed_attack": 8000, "fixed_normal": 10000, "random": 6000}
    for phase, n in expected_counts.items():
        for method in (("NOM", "PC", "AF", "SIBC", "PC_strict", "point_step")
                       if phase == "fixed_attack" else
                       ("NOM", "PC", "AF", "SIBC", "PC_strict", "point_step")
                       if phase == "fixed_normal" else ("SIBC", "point_step")):
            rows = groups.get((phase, z, method), [])
            if rows:
                assert len(rows) == n, (phase, z, method, len(rows))
                aggregate = indexed[phase, z, method]
                assert len(rows)==aggregate["n"]
                assert abs(np.mean([float(row["mse"]) for row in rows])-aggregate["mse"])<1e-12
                assert sum(int(row["single"]) for row in rows) == aggregate["single"]
                assert sum(int(row["actual"]) for row in rows) == aggregate["actual"]

    for method in ("NOM", "PC", "AF", "SIBC"):
        curve = np.genfromtxt(DATA / f"mean_Z{z}.csv", delimiter=",", names=True)
        rows = groups["fixed_attack", z, method]
        track_mean = float(np.mean([float(row["mse"]) for row in rows]))
        assert abs(curve[method][50:562].mean() - track_mean) < 1e-12
        assert abs(track_mean - indexed["fixed_attack", z, method]["mse"]) < 1e-12
    assert sum(int(row["full_single"]) for row in groups["fixed_attack", z, "SIBC"]) == 0

    random_sibc = groups["random", z, "SIBC"]
    assert len(random_sibc) == 6000
    harmful = [row for row in random_sibc if int(row["full_single"])]
    harmful = [row for row in harmful if int(row["preactive"])]
    assert len(harmful) == len(json.loads((DATA / "final_statistics.json").read_text())["false_starts"][str(z)])

    fixed_sibc = groups["fixed_attack", z, "SIBC"]
    tx_rate = sum(int(row["tx_total"]) for row in fixed_sibc) / (len(fixed_sibc) * 2000)
    window_packets = np.mean([int(row["window_packets"]) for row in fixed_sibc])
    eligible = [int(row["attack_packets_before_comp"]) for row in fixed_sibc
                if int(row["attack_packets_before_comp"]) >= 0]
    first_packets = np.mean(eligible)
    archived = json.loads((DATA / "final_statistics.json").read_text(encoding="utf8"))["traffic"][str(z)]
    assert abs(tx_rate - archived["transmission_rate"]) < 1e-14
    assert abs(window_packets - archived["mean_window_packets"]) < 1e-14
    assert abs(first_packets - archived["mean_attacked_packets_before_first_compensation"]) < 1e-14

for z in (2, 4):
    values = [float(row["maximum_statistic"]) for row in
              csv.DictReader(gzip.open(DATA / "calibration.csv.gz", "rt", encoding="utf8"))
              if int(row["Z"]) == z]
    thresholds = json.loads((DATA / "thresholds.json").read_text(encoding="utf8"))[str(z)]
    assert len(values) == 20000
    assert np.allclose(np.quantile(values, [.99, .9995]), thresholds, atol=1e-12, rtol=0)

doc = Document(HERE / f"{NAME}.docx")
assert len(doc.tables) == 3 and len(doc.inline_shapes) == 3
stats=json.loads((DATA/"final_statistics.json").read_text(encoding="utf8"))
table1=[tuple(c.text.strip() for c in row.cells) for row in doc.tables[1].rows[1:]]
assert len(table1)==8
for i,row in enumerate(table1):
    z=("2","4")[i//4]
    method=("NOM","PC","AF","SIBC")[i%4]
    item=stats["fixed"][z][method]
    assert row[1]==method and row[2]==f"{item['mse']:.5f}"
    assert row[-2:]==(str(item["window_tracks"]),str(item["full_tracks"]))
table2=[tuple(c.text.strip() for c in row.cells) for row in doc.tables[2].rows[1:]]
assert len(table2)==16
for i,row in enumerate(table2):
    z=("2","4")[i//8]
    method=("point_step","SIBC")[i%2]
    group=(i%8)//2
    item=stats["random"][z][method] if group==0 else stats["strata"][z][group-1][("point","interval")[i%2]]
    assert row[3]==f"{item['reduction']:.2f}" and row[4]==f"{item['window_tracks']} / {item['full_tracks']}"
    assert row[5]==str(item["actual_tracks"])
assert len(doc.element.xpath(".//m:oMath")) > 200
equation_labels = [value for value in doc.element.xpath(".//m:oMathPara//m:t/text()")
                   if re.fullmatch(r"\(\d+\)", value)]
assert equation_labels == [f"({n})" for n in range(1, 16)]
assert "Cambria Math" in doc.settings.element.xml
with ZipFile(HERE / f"{NAME}.docx") as archive:
    assert len([name for name in archive.namelist()
                if name.startswith("word/media/") and name.endswith(".svg")]) == 3
assert len(doc.element.xpath(".//*[local-name()='svgBlip']")) == 3

intro = SOURCE.split("## 0　引言", 1)[1].split("## 1　", 1)[0]
first_citations = []
for citation in re.findall(r"\[([0-9, –-]+)\]",intro):
    for part in citation.split(","):
        ids=list(map(int,re.split("[–-]",part.strip())))
        for number in range(ids[0],ids[-1]+1):
            if number not in first_citations:first_citations.append(number)
assert first_citations == list(range(1, 30)), first_citations
references = SOURCE.split("## 参考文献", 1)[1].split("## Compensation", 1)[0]
assert re.findall(r"(?m)^\[(\d+)\]", references) == [str(number) for number in range(1, 31)]
doi_list = re.findall(r"DOI: ([^\s]+)", references)
old_source = (HERE.parent / "hlust_review_20261213" / "manuscript.md").read_text(encoding="utf8")
old_references = old_source.split("## 参考文献", 1)[1].split("## Compensation", 1)[0]
old_doi = re.findall(r"DOI: ([^\s]+)", old_references)
assert doi_list == old_doi[:28] + ["10.1073/pnas.1922664117."] + old_doi[28:]
assert "10.1073/pnas.1922664117" in references

with pymupdf.open(HERE / f"{NAME}.pdf") as pdf:
    page_count = len(pdf)
    assert 9 <= page_count <= 10
    assert sum(len(page.get_images()) for page in pdf) == 0
    text_by_page = [unicodedata.normalize("NFKC", page.get_text()) for page in pdf]
    text = "\n".join(text_by_page)
    assert "ε" in text and "1-8" not in text
    assert "≽" in text or "⪰" in text
    assert "SIBC" in text and "15.3%" in text and "26.5%" in text
    for forbidden in ("Attacksin", "attack amplitude interval compensator",
                      "条件退化", "动态解耦", "记录密度", "风险预算",
                      "未启用者", "增大者", "补偿许可", "同批无攻击试验的相同误启动轨迹",
                      "序贯似然集合理论", "鲁棒优化框架"):
        assert forbidden not in text and forbidden not in SOURCE, forbidden
    assert "Fig. 1" in text and "Fig. 2" in text and "Fig. 3" in text
assert len(list((HERE / "pages").glob("page_*.png"))) == page_count

prefix_checks = json.loads((DATA / "prefix_checks.json").read_text(encoding="utf8"))
assert len(prefix_checks) == 2 and all(item["max_state_trigger_action_difference"] == 0 for item in prefix_checks)
independent = json.loads((DATA / "continuous_check_100.json").read_text(encoding="utf8"))
assert independent["sample_size"] == 100 and independent["missed_or_unresolved"] == 0
pilot = json.loads((HERE / "experiment_3000_pilot" / "pilot_results.json").read_text(encoding="utf8"))
assert len(pilot)==6 and all(item["n"]==100 for item in pilot)

result = {
    "pages": page_count,
    "editable_math_objects": len(doc.element.xpath(".//m:oMath")),
    "numbered_equations": list(range(1, 16)),
    "references": 30,
    "first_citation_order": first_citations,
    "fixed_attack_trials_per_Z": 8000,
    "random_attack_trials_per_Z": 6000,
    "horizon_main": 2000,
    "evaluation_window": [50, 561],
    "independent_continuous_checks": independent["sample_size"],
    "missed_feasible_parameters": independent["missed_or_unresolved"],
    "3000_step_pilot_trials_per_Z": 100,
    "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
               for path in [HERE / f"{NAME}.docx", HERE / f"{NAME}.pdf", HERE / "manuscript.md"]},
}
(HERE / "delivery_checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
print(json.dumps(result, ensure_ascii=False, indent=2))
