@call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\Common7\Tools\VsDevCmd.bat" -arch=x64 >nul
cl /nologo /std:c++17 /EHsc /O2 /fp:precise /LD "..\replay_engine.cpp" baseline.cpp /link /OUT:replay.dll
