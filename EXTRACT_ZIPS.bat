@echo off
title SecureAudio Trace - Safe ZIP Extractor
color 0B
echo ========================================================
echo   SecureAudio Trace - Verified ZIP Extractor
echo ========================================================
echo.
echo Extracting SecureAudio_Trace_Viva_Defense_Package.zip...
powershell -Command "Add-Type -AssemblyName System.IO.Compression.FileSystem; [System.IO.Compression.ZipFile]::ExtractToDirectory('%~dp0SecureAudio_Trace_Viva_Defense_Package.zip', '%~dp0Extracted_Viva_Package')"
echo.
if exist "%~dp0Extracted_Viva_Package" (
    echo [SUCCESS] Extracted successfully to:
    echo %~dp0Extracted_Viva_Package
    start "" explorer "%~dp0Extracted_Viva_Package"
) else (
    echo [ERROR] Extraction failed. You can use the already uncompressed folder at:
    echo %~dp0SecureAudio_Trace_Viva_Defense_Package
)
echo.
pause
