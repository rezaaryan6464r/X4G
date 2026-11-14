@echo off
chcp 65001 >nul
title چت محلی Ollama
cd /d "%~dp0"

echo.
echo   در حال روشن کردن رابط گرافیکی...
echo   (اول مطمئن شو آیکون Ollama کنار ساعت هست)
echo.

where py >nul 2>nul
if not errorlevel 1 (
    py server.py
    goto end
)

where python >nul 2>nul
if not errorlevel 1 (
    python server.py
    goto end
)

echo   [!] Python پیدا نشد.
echo       از https://www.python.org/downloads/ نصب کن
echo       و موقع نصب تیک "Add python.exe to PATH" را بزن.
echo.
pause

:end
