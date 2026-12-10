"""Transport the five frozen comparator strata without publishing working directories."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
import hashlib
import json

HERE=Path(__file__).resolve().parent
FORMAL=HERE.parent
BUNDLES=HERE/"inputs"
GROUPS=("normal","large_positive","large_negative","medium_positive","medium_negative")

def pack():
    BUNDLES.mkdir(exist_ok=True)
    manifest={}
    for group in (*GROUPS,"representative"):
        path=BUNDLES/(group+".zip")
        if group=="representative":
            files=[FORMAL/"results/representative.npz"]
        else:
            files=sorted((FORMAL/"results/main"/group).glob("chunk_*.npz"))
            files+=sorted((FORMAL/"results/action_audit"/group).glob("chunk_*.json"))
        with ZipFile(path,"w",ZIP_DEFLATED,compresslevel=3) as bundle:
            for source in files:
                bundle.write(source,source.relative_to(FORMAL).as_posix())
        manifest[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    (BUNDLES/"sha256.json").write_text(json.dumps(manifest,indent=2)+"\n")

def restore():
    for name,sha in json.loads((BUNDLES/"sha256.json").read_text()).items():
        path=BUNDLES/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise ValueError(f"Invalid bundle: {name}")
        with ZipFile(path) as bundle:
            for key in bundle.namelist():
                destination=(FORMAL/key).resolve()
                if not destination.is_relative_to(FORMAL/"results"):
                    raise ValueError("Invalid member location")
                data=bundle.read(key)
                if destination.exists():
                    if destination.read_bytes()!=data:
                        raise ValueError(f"Existing input differs: {key}")
                    continue
                destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_bytes(data)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--pack",action="store_true")
    if parser.parse_args().pack: pack()
    else: restore()
