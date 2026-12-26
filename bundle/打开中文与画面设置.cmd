@echo off
start "" /normal "%~dp0runtime\pythonw.exe" -E -s -B -X utf8 "%~dp0app\graphics_settings.py"
