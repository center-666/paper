"""Extract plot inputs from a checkout of the frozen six-page experiment."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["numpy==2.5.5","scipy==1.18.1"]
# ///
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "submission_evidence/sibc_review/data"

def extract(source):
    sys.path.insert(0, str(source))
    from replay import replay
    first, queries, sent, _ = replay(1, 0, .35)
    np.testing.assert_allclose(first[:, :2]-first[:, 2:4], first[:, 4:6], atol=1e-14, rtol=0)
    np.savetxt(OUT/"first.csv", np.column_stack((np.arange(608),sent,first)), delimiter=",",
               header="t,sent,eM1,eM2,eR1,eR2,a1,a2,delta_risk",comments="",fmt=["%d","%d"]+["%.17g"]*7)
    (OUT/"first_queries.json").write_text(json.dumps(queries,indent=2)+"\n",encoding="utf8")
    print([(q["t"],q["accepted"],q["hold"]) for q in queries], first[255:257,4:6],sent[255:257])
    version=sha256((source/"double_sibc.py").read_bytes()+(source/"replay.py").read_bytes()).hexdigest()
    hashes=json.loads((source/"inputs/sha256.json").read_text())
    for gid,(case,bias) in enumerate((("large_positive",.35),("large_negative",-.35)),1):
        total=np.zeros((608,4))
        archive=source/"inputs"/(case+".zip")
        assert sha256(archive.read_bytes()).hexdigest()==hashes[archive.name]
        with ZipFile(archive) as bundle:
            for start in range(0,500,20):
                chunk=f"chunk_{start:04}.npz"
                raw=bundle.read(f"results/main/{case}/{chunk}")
                with np.load(BytesIO(raw)) as group:
                    records=json.loads(str(group["records"]))
                    assert [r["index"] for r in records]==list(range(start,start+20))
                    total[:,:3]+=group["curves"][:,:,[0,2,3]].sum(axis=0,dtype=float)
                cache=source/"replays"/case/chunk
                if cache.exists():
                    with np.load(cache) as data:
                        assert str(data["input_sha256"])==sha256(raw).hexdigest() and str(data["version"])==version
                        errors=data["data"][:,:,2:4]
                else:
                    errors=np.array([replay(gid,i,bias)[0][:,2:4] for i in range(start,start+20)])
                total[:,3]+=np.square(errors).sum(axis=(0,2))
        means=total/500
        with (source/"curves.csv").open(encoding="utf8") as f:
            reference=[[float(r[k]) for k in ("NOM","PC-window","Augmented","SIBC")]
                       for r in csv.DictReader(f) if r["group"]==case]
        np.testing.assert_allclose(means, reference, atol=1e-12,rtol=0)
        np.savetxt(OUT/(case+".csv"),np.column_stack((np.arange(608),means)),delimiter=",",
                   header="t,NOM,PC,AF,SIBC",comments="",fmt=["%d"]+["%.17g"]*4)

if __name__=="__main__":
    extract(Path(sys.argv[1]).resolve())
