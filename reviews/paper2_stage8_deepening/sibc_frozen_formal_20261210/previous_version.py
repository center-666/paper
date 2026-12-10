"""Read the source corresponding to the preceding published two-column PDF."""
from pathlib import Path
import re
import subprocess

HERE=Path(__file__).resolve().parent
BASELINE="16240c66"
RELATIVE="reviews/paper2_stage8_deepening/manuscript_submission_final.md"


def previous_source():
    return subprocess.check_output(["git","show",f"{BASELINE}:{RELATIVE}"],cwd=HERE).decode("utf8")


def previous_references():
    section=previous_source().split("## 参考文献\n",1)[1].split("\n## ",1)[0].strip()
    if len(re.findall(r"(?m)^\[\d+\]",section))!=27:
        raise ValueError("Unexpected prior bibliography")
    return "## 参考文献\n\n"+section


def revised_body():
    return (HERE/"manuscript_theory.md").read_text(encoding="utf8").strip()
