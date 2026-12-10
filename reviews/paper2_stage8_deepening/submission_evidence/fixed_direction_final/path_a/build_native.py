"""Build the experiment's double-precision likelihood checks in a local cache."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).with_name("projection.cpp").resolve()
    if os.name != "nt":
        subprocess.run(["c++", "-std=c++17", "-O2", "-shared", "-fPIC", str(src),
                        "-o", str(out/"projection.so")], check=True)
        return
    if shutil.which("cl"):
        subprocess.run(["cl", "/nologo", "/EHsc", "/O2", "/fp:precise", "/LD", str(src),
                        "/link", "/OUT:projection.dll"], cwd=out, check=True)
        return
    base = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio"
    setup = next(base.glob("*/*/Common7/Tools/VsDevCmd.bat"))
    batch = out / "build_projection.cmd"
    batch.write_text(f'@call "{setup}" -arch=x64 >nul && cl /nologo /EHsc /O2 /fp:precise /LD "{src}" /link /OUT:projection.dll\n')
    subprocess.run(["cmd", "/c", batch.name], cwd=out, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    build(parser.parse_args().cache.resolve())
