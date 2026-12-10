"""Verify published volumes and restore only missing files into the registered results tree."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import zipfile

HERE=Path(__file__).resolve().parent


def main():
    directory=HERE/"data_volumes"
    manifest=json.loads((directory/"manifest.json").read_text(encoding="utf8"))
    members={r["path"]:r for r in manifest["members"]}
    seen=set()
    for name,expected in manifest["volumes"].items():
        filename=directory/name
        if filename.parent!=directory or hashlib.sha256(filename.read_bytes()).hexdigest()!=expected:
            raise ValueError("Corrupt or unexpected data volume")
        with zipfile.ZipFile(filename) as volume:
            for info in volume.infolist():
                relative=PurePosixPath(info.filename)
                if (relative.is_absolute() or ".." in relative.parts or relative.parts[0]!="results"
                    or "\\" in info.filename or info.filename in seen):
                    raise ValueError("Invalid archive member")
                row=members[info.filename]
                if row["volume"]!=name or row["bytes"]!=info.file_size:
                    raise ValueError("Manifest member mismatch")
                target=(HERE/relative).resolve()
                if not target.is_relative_to((HERE/"results").resolve()):
                    raise ValueError("Output outside registered results directory")
                data=volume.read(info)
                if hashlib.sha256(data).hexdigest()!=row["sha256"]:
                    raise ValueError("Member hash mismatch")
                if target.exists():
                    if hashlib.sha256(target.read_bytes()).hexdigest()!=row["sha256"]:
                        raise ValueError(f"Different existing file: {relative}")
                else:
                    target.parent.mkdir(parents=True,exist_ok=True)
                    temp=target.with_suffix(target.suffix+".restore.tmp")
                    temp.write_bytes(data)
                    os.replace(temp,target)
                seen.add(info.filename)
    if set(members)!=seen:
        raise ValueError("Incomplete data volumes")
    print(f"Verified and restored {len(seen)} registered files")


if __name__=="__main__":
    main()
