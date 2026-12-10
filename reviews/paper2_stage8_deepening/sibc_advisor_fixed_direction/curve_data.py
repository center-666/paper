"""Recover per-sample means from the frozen binary32 baselines and binary64 SIBC errors."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
import numpy as np

def means(frozen, case, replay):
    name=case+".zip"
    archive=frozen/"inputs"/name
    hashes=json.loads((frozen/"inputs/sha256.json").read_text())
    assert sha256(archive.read_bytes()).hexdigest()==hashes[name]
    gid,bias={"large_positive":(1,.35),"large_negative":(2,-.35)}[case]
    total=np.zeros((608,4))
    with ZipFile(archive) as bundle:
        for start in range(0,500,20):
            chunk=f"chunk_{start:04}.npz"
            raw=bundle.read(f"results/main/{case}/{chunk}")
            with np.load(BytesIO(raw)) as old:
                records=json.loads(str(old["records"]))
                assert [r["index"] for r in records]==list(range(start,start+20))
                base=old["curves"][:,:,[0,2,3]].sum(axis=0,dtype=float)
            total[:,:3]+=base
            cached=frozen/"replays"/case/chunk
            if cached.exists():
                with np.load(cached) as block:
                    assert str(block["input_sha256"])==sha256(raw).hexdigest()
                    version=sha256((frozen/"double_sibc.py").read_bytes()+(frozen/"replay.py").read_bytes()).hexdigest()
                    assert str(block["version"])==version
                    errors=block["data"][:,:,2:4]
            else:
                errors=np.array([replay(gid,i,bias)[0][:,2:4] for i in range(start,start+20)])
            total[:,3]+=np.square(errors).sum(axis=(0,2))
    return dict(zip(("NOM","PC-window","Augmented","SIBC"),(total/500).T))
