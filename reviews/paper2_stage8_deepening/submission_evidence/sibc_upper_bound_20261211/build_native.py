from pathlib import Path
import sys,os,subprocess,shutil
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
src=Path(__file__).with_name("receiver.cpp").resolve()
if os.name=="nt":
    vs=next((Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio").glob("*/*/Common7/Tools/VsDevCmd.bat"))
    script=out/"build_receiver.cmd"
    script.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /EHsc /fp:precise /LD "{src}" /link /OUT:receiver.dll\n')
    subprocess.run(["cmd","/c",script.name],cwd=out,check=True)
else:
    subprocess.run(["c++","-std=c++17","-O2","-fPIC","-shared",str(src),"-o",str(out/"receiver.so")],check=True)
