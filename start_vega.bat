@echo off
title Vega server
cd /d "%~dp0"
rem Prefer the cross-platform Python launcher; fall back to the PowerShell one.
where py >nul 2>nul && (py -3 "%~dp0start_vega.py" & goto end)
where python >nul 2>nul && (python "%~dp0start_vega.py" & goto end)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_vega.ps1"
:end
pause
