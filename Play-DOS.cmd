@echo off
setlocal DisableDelayedExpansion
set "DOS_GAME=%~dp0dist\POLAR.COM"
if not exist "%DOS_GAME%" (
    echo Game file is missing. Extract the full Polar Courier ZIP first.
    pause
    exit /b 1
)
if exist "%~dp0dosbox\dosbox.exe" (
    "%~dp0dosbox\dosbox.exe" "%DOS_GAME%" --exit
    exit /b
)
if exist "%~dp0dosbox\" (
    for /r "%~dp0dosbox" %%F in (dosbox.exe) do if exist "%%~fF" (
        "%%~fF" "%DOS_GAME%" --exit
        exit /b
    )
)
echo Extract the official DOSBox Staging Portable ZIP into the "dosbox" folder.
echo See README.md for the download link.
pause
exit /b 1
