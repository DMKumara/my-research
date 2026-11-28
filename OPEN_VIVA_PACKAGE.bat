@echo off
title SecureAudio Trace - Viva Defense Package Launcher
color 0A
echo ========================================================
echo   SecureAudio Trace (v2.0) - Viva Defense Package
echo ========================================================
echo.
echo [1] Opening uncompressed Viva Defense Package folder...
start "" explorer "%~dp0SecureAudio_Trace_Viva_Defense_Package"
echo.
echo The complete defense package is already uncompressed and ready
echo at: %~dp0SecureAudio_Trace_Viva_Defense_Package
echo.
echo If you need the ZIP archive, it is located at:
echo %~dp0SecureAudio_Trace_Viva_Defense_Package.zip
echo.
pause
