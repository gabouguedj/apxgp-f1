@echo off
chcp 65001 >nul
title Installation d'APXGP F1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0installation\installer.ps1" %*
echo.
if not "%APX_SANS_PAUSE%"=="1" pause
