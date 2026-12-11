import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
cache = here / 'cache'
audit = here.parents[1] / 'reviews/paper2_stage8_deepening/submission_evidence/stage9_audit'
subprocess.run([sys.executable, str(audit / 'build.py'), str(cache)], check=True)
if os.name == 'nt':
    vs = next((Path(os.environ['ProgramFiles(x86)']) / 'Microsoft Visual Studio').glob('*/*/Common7/Tools/VsDevCmd.bat'))
    batch = cache / 'build_prefix.cmd'
    batch.write_text(f'@call "{vs}" -arch=x64 >nul && cl /nologo /std:c++17 /O2 /fp:precise /EHsc /LD "{here / "prefix.cpp"}" /link /OUT:prefix.dll\n')
    subprocess.run(['cmd','/c',batch.name],cwd=cache,check=True)
else:
    subprocess.run(['c++','-std=c++17','-O2','-shared','-fPIC',str(here/'prefix.cpp'),'-o',str(cache/'prefix.so')],check=True)
