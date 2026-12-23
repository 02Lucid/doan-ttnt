@echo off
rem Mo web demo tren Windows. Them ten mo hinh de chay kem LLM, vi du: chay_web.bat Qwen/Qwen3-1.7B
cd /d "%~dp0"
set PYTHONUTF8=1
set HF_HOME=%~dp0.cache\hf
.venv\Scripts\python.exe src\server.py %*
pause
