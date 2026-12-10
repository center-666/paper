"""Verify all paired runs, archive the per-run metrics and summarize each configuration."""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path
from statistics import median
import math

GROUPS = {"normal":3000, "large_positive":500, "large_negative":500, "medium_positive":500, "medium_negative":500}
HERE = Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chunks",type=Path)
    args=parser.parse_args()
    blocks=sorted(args.chunks.glob("*.csv"))
    assert len(blocks)==250
    pairs=defaultdict(list)
    with (HERE/"paired.csv.gz").open("wb") as out, gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as stream:
        with io.TextIOWrapper(stream,encoding="utf8",newline="") as text:
            writer=None
            for block in blocks:
                with block.open(encoding="utf8",newline="") as f:
                    reader=csv.DictReader(f)
                    if writer is None:
                        writer=csv.DictWriter(text,fieldnames=reader.fieldnames,lineterminator="\n")
                        writer.writeheader()
                    for r in reader:
                        writer.writerow(r)
                        pairs[r["group"],r["period"],r["scheme"],r["epsilon"]].append(r)
    frozen_path=HERE.parents[1]/"sibc_review/data/summary.csv"
    with frozen_path.open(encoding="utf8") as file:
        frozen={r["group"]:r for r in csv.DictReader(file) if r["method"]=="SIBC"}
    assert len(pairs)==60
    allrows=[]
    for (group,period,scheme,eps), rows in sorted(pairs.items()):
        n=GROUPS[group]
        assert sorted(int(r["index"]) for r in rows)==list(range(n))
        mse=math.fsum(float(r["mse"]) for r in rows)/n
        nominal=math.fsum(float(r["nominal"]) for r in rows)/n
        waits=[int(r["wait"]) for r in rows if r["wait"]]
        total=lambda k: sum(int(r[k]) for r in rows)
        if (period,scheme,eps)==("128","grid","0.001"):
            assert abs(mse-float(frozen[group]["mse"]))<1e-13
            for field in ("active","full","single","cumulative"):
                assert total(field)==int(frozen[group][field])
        allrows.append(dict(group=group,period=period,scheme=scheme,epsilon=eps,n=n,
                            nominal_mse=nominal,mse=mse,percent=100*(1-mse/nominal),
                            active=total("active"),full=total("full"),single=total("single"),
                            cumulative=total("cumulative"),below_bound=total("below_bound"),
                            wait=median(waits) if waits and group!="normal" else "",
                            mean_active_steps=total("active_steps")/n,queries=total("queries"),
                            accepted=total("accepted"),empty=total("empty")))
    with (HERE/"summary.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=allrows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(allrows)
    print(f"{len(blocks)} blocks, {sum(map(len,pairs.values()))} paired run/configuration rows, {len(allrows)} group summaries")


if __name__=="__main__":
    main()
