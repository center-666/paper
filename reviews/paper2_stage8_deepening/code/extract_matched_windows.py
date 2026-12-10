"""Summarize archived errors on each SIBC-enabled simulation's own post-onset window."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5"]
# ///
import csv
import hashlib
from pathlib import Path
import sys

import numpy as np

def extract(source):
    destination = Path(__file__).resolve().parents[1]/"submission_evidence/sibc_review/data"
    summary = []
    for group in ("large_positive","large_negative","medium_positive","medium_negative"):
        means = []
        peak = 0.
        for start in range(0,500,20):
            name = f"chunk_{start:04}.npz"
            raw = source.parent/"results/main"/group/name
            with np.load(raw) as old, np.load(source/"replays"/group/name) as archive:
                assert hashlib.sha256(raw.read_bytes()).hexdigest()==str(archive["input_sha256"])
                for pair, errors in zip(archive["data"],old["curves"],strict=True):
                    active = np.flatnonzero(pair[50:562,4:6].any(axis=1))
                    peak = max(peak,-pair[50:562,6].min())
                    if active.size:
                        window = slice(50+active[0],562)
                        nom,sibc = np.square(pair[window,:4]).mean(axis=0).reshape(2,2).sum(axis=1)
                        pc,af = errors[window,2:4].mean(axis=0,dtype=float)
                        means.append((nom,pc,af,sibc))
        summary.append((group,len(means),*np.mean(means,axis=0),peak))
    with (destination/"matched_windows.csv").open("w",encoding="utf8",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(("group","enabled","NOM","PC","AF","SIBC","sibc_peak"))
        writer.writerows(summary)

if __name__=="__main__":
    extract(Path(sys.argv[1]).resolve())
