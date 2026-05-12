@echo off
cd /d "%~dp0"
"%ProgramFiles%\nodejs\npm.cmd" run dev
if errorlevel 1 pause
