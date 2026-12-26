@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
"%~dp0runtime\python.exe" -E -s -B -X utf8 -u "%~dp0app\start_portable.py" %*
if errorlevel 1 (
  pause
)
