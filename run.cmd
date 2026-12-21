@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "GOAL=run"
if /i "%~1"=="build" set "GOAL=all"
set "MAKEBIN="
set "COMPILER="
for %%D in (C:\msys64\ucrt64\bin C:\msys64\mingw64\bin C:\msys64\mingw32\bin) do (
  if exist "%%D\gcc.exe" if exist "%%D\mingw32-make.exe" (
    set "PATH=%%D;%PATH%"
    goto detect
  )
)
:detect
for %%M in (mingw32-make.exe make.exe) do if not defined MAKEBIN if not "%%~$PATH:M"=="" set "MAKEBIN=%%~$PATH:M"
for %%C in (gcc.exe clang.exe) do if not defined COMPILER if not "%%~$PATH:C"=="" set "COMPILER=%%C"
if defined MAKEBIN if defined COMPILER goto build

rem Portable toolchain for Windows x64, scoped to this launcher.
set "PKG=llvm-mingw-20261215-ucrt-x86_64"
set "CACHE=%LOCALAPPDATA%\PolarCourier"
set "ZIP=%CACHE%\%PKG%.zip"
set "BIN=%CACHE%\%PKG%\bin"
if exist "%CACHE%\%PKG%.ready" if exist "%BIN%\mingw32-make.exe" if exist "%BIN%\x86_64-w64-mingw32-clang.exe" goto portable
if not exist "%CACHE%" mkdir "%CACHE%" || goto failed
if exist "%CD%\%PKG%.zip" set "ZIP=%CD%\%PKG%.zip"
if exist "%ZIP%" goto verify
echo Downloading GNU Make and LLVM-MinGW for Windows x64, 182 MiB...
curl.exe -fL --connect-timeout 15 --retry 1 "https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/%PKG%.zip" -o "%ZIP%.part" || goto failed
move /y "%ZIP%.part" "%ZIP%" >nul || goto failed
:verify
powershell.exe -NoProfile -NonInteractive -Command "if ((Get-FileHash -LiteralPath $env:ZIP -Algorithm SHA256 -ErrorAction Stop).Hash -ne '3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797') {exit 1}" || goto failed
tar.exe -xf "%ZIP%" -C "%CACHE%" || goto failed
if not exist "%BIN%\mingw32-make.exe" goto failed
if not exist "%BIN%\x86_64-w64-mingw32-clang.exe" goto failed
echo ok>"%CACHE%\%PKG%.ready"
:portable
set "PATH=%BIN%;%PATH%"
set "MAKEBIN=%BIN%\mingw32-make.exe"
set "COMPILER=x86_64-w64-mingw32-clang.exe"
:build
"%MAKEBIN%" CC=%COMPILER% %GOAL%
if errorlevel 1 goto failed
exit /b 0
:failed
echo Build failed. For an offline demo open dist\PolarCourier.exe
if "%GOAL%"=="run" pause
exit /b 1
