@echo off
set ROMUL_USE_CLOUD=1
set ROMUL_CLOUD_URL=http://localhost:11434/v1
set ROMUL_CLOUD_MODEL=romul
cd /d G:\Romul
G:\Romul\romul-env\Scripts\python.exe -X utf8 G:\Romul\scripts\auto_learn_loop.py --cycles 5 --sleep 60 --max-minutes 300 --finance-gen 3 --finance-pop 6 --coding-gen 3 --coding-pop 4
pause
