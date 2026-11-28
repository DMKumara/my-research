@echo off
title SecureAudio Trace - Environment & Dependency Installer
echo ==============================================================================
echo   SECUREAUDIO TRACE: DEPENDENCY INSTALLATION & VALIDATION
echo ==============================================================================
echo.
echo Installing core DSP and objective audio metric dependencies:
echo   - PyWavelets (Level-3 Discrete Wavelet Transform Engine)
echo   - pesq (ITU-T P.862 Wideband Perceptual Quality Metric)
echo   - pystoi (Short-Time Objective Intelligibility)
echo   - torch, torchaudio, scipy, cryptography, gradio...
echo.

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo.
echo ==============================================================================
echo   VALIDATING INSTALLED ENVIRONMENT...
echo ==============================================================================
python scripts/validate_environment.py

echo.
echo Setup completed. Press any key to exit.
pause > nul
