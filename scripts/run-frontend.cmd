@echo off
setlocal
set "ROOT=%~dp0.."
set "CERT_DIR=%ROOT%\.runtime\dev-cert"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%\scripts\ensure-dev-cert.ps1"
if errorlevel 1 exit /b %errorlevel%
cd /d "%ROOT%\frontend"
node .\scripts\write-runtime-config.mjs
npx ng serve --host 0.0.0.0 --port 4200 --ssl --ssl-cert "%CERT_DIR%\cert.pem" --ssl-key "%CERT_DIR%\key.pem"
