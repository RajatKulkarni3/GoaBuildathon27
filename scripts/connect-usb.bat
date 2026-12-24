@echo off
setlocal
if "%PORT%"=="" set PORT=8000

where adb >nul 2>&1
if %ERRORLEVEL% neq 0 (
  echo Error: adb not found. Install Android SDK platform-tools and add it to PATH.
  exit /b 1
)

echo Waiting for an authorized Android device over USB...
adb wait-for-device || exit /b 1
adb reverse tcp:%PORT% tcp:%PORT% || exit /b 1
echo Forwarded phone http://127.0.0.1:%PORT% -^> computer http://127.0.0.1:%PORT%
adb reverse --list
