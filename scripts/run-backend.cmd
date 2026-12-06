@echo off
setlocal
cd /d "%~dp0..\backend"
set AUTO_DB_BOOTSTRAP=false
set PYTHONPATH=.
rem Windows launcher intentionally runs without WatchFiles reload. Under the
rem batch/concurrently wrapper, a reload can return exit code 1 and terminate
rem the frontend as well. Restart this launcher after backend source changes.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
