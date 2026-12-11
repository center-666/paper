import os
import subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
out=here/"cache"
out.mkdir(exist_ok=True)
if os.name=="nt":
    vs=next((Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio").glob("*/*/Common7/Tools/VsDevCmd.bat"))
    batch=out/"build_outer.cmd"
    batch.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{here / "interval_outer.cpp"}" /link /OUT:outer.dll\n')
    subprocess.run(["cmd","/c",batch.name],cwd=out,check=True)
else:
    subprocess.run(["c++","-std=c++17","-O2","-shared","-fPIC",str(here/"interval_outer.cpp"),"-o",str(out/"outer.so")],check=True)
