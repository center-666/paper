"""Publishable data volumes with deterministic paths, sizes and SHA-256 manifests."""
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
RESULTS=HERE/"results"
MAX_BYTES=48*1024*1024
PARTS=("calibration","main","action_audit","sensitivity_development","sensitivity_confirmation",
       "event_ablation","weakly_unstable","timing_main","timing_bisection","development_bisection","tables")


def make():
    if not (RESULTS/"tables/supplement_input_hashes.csv").exists():
        raise ValueError("Validate full registered sample before packaging")
    raw=[p for directory in PARTS for p in sorted((RESULTS/directory).rglob("*"))
         if p.is_file() and ".tmp" not in p.name]
    raw += [RESULTS/"calibration_summary.json",RESULTS/"representative.npz"]
    dest=HERE/"data_volumes"
    dest.mkdir(exist_ok=True)
    archive=None
    entries=[]
    volumes=[]
    try:
        for path in raw:
            data=path.read_bytes()
            if archive is None or archive.fp.tell()+len(data)>MAX_BYTES:
                if archive is not None:
                    archive.close()
                name=f"formal_data_{len(volumes)+1:03d}.zip"
                volumes.append(name)
                archive=zipfile.ZipFile(dest/name,"w")
            relative=path.relative_to(HERE).as_posix()
            entry=zipfile.ZipInfo(relative,(2026,12,10,0,0,0))
            entry.compress_type=zipfile.ZIP_STORED if path.suffix==".npz" else zipfile.ZIP_DEFLATED
            archive.writestr(entry,data,compresslevel=6)
            entries.append({"path":relative,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
                            "volume":volumes[-1]})
    finally:
        if archive is not None:
            archive.close()
    for name in volumes:
        with zipfile.ZipFile(dest/name) as z:
            if z.testzip() is not None:
                raise IOError(f"Invalid archive {name}")
    hashes={name:hashlib.sha256((dest/name).read_bytes()).hexdigest() for name in volumes}
    (dest/"manifest.json").write_text(json.dumps({"volumes":hashes,"members":entries},indent=2)+"\n",
                                     encoding="utf8")
    print(f"Verified {len(raw)} files in {len(volumes)} volumes")


if __name__=="__main__":
    make()
