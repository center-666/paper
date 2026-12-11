"""Compile the audit-only PC GLR adapter and the frozen SIBC search."""
import os,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"fixed_direction_final/path_a"))
from build_native import build
out=Path(sys.argv[1]).resolve()
build(out)
if os.name=="nt":
    setup=next((Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio").glob("*/*/Common7/Tools/VsDevCmd.bat"))
    batch=out/"build_glr.cmd"
    batch.write_text(f'@call "{setup}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{HERE / "glr.cpp"}" /link /OUT:glr.dll\n')
    subprocess.run(["cmd","/c",batch.name],cwd=out,check=True)
else:
    subprocess.run(["c++","-std=c++17","-O2","-shared","-fPIC",str(HERE/"glr.cpp"),"-o",str(out/"glr.so")],check=True)
