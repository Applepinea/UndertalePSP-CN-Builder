@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "UndertalePSP_CN_Builder.exe" (
    echo.
    echo 未找到 UndertalePSP_CN_Builder.exe，请确认压缩包已完整解压。
    echo.
    pause
    exit /b 1
)
start "" "UndertalePSP_CN_Builder.exe"
