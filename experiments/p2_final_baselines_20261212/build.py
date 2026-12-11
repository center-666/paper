import os
import subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
out=here/"cache"
out.mkdir(exist_ok=True)
if os.name=="nt":
    vs=next((Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio").glob("*/*/Common7/Tools/VsDevCmd.bat"))
    cmd=out/"build.cmd"
    cmd.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{here / "native.cpp"}" /link /OUT:native.dll\n')
    subprocess.run(["cmd","/c",cmd.name],cwd=out,check=True)
else:
    subprocess.run(["c++","-O2","-std=c++17","-shared","-fPIC",str(here/"native.cpp"),"-o",str(out/"native.so")],check=True)
