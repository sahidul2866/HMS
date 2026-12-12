@echo off
setlocal
cd /d "%~dp0..\frontend"
npm start -- --port 4200
