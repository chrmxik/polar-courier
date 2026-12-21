@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "GOAL=run"
if /i "%~1"=="build" set "GOAL=all"
set "MAKEBIN="
set "COMPILER="
if exist "C:\RKPS\mingw64\bin\gcc.exe" if exist "C:\RKPS\mingw64\bin\mingw32-make.exe" (
  set "PATH=C:\RKPS\mingw64\bin;%PATH%"
  set "MAKEBIN=C:\RKPS\mingw64\bin\mingw32-make.exe"
  set "COMPILER=C:/RKPS/mingw64/bin/gcc.exe"
  goto build
)
for %%D in (C:\msys64\mingw64\bin C:\msys64\ucrt64\bin C:\msys64\mingw32\bin) do (
  if exist "%%D\gcc.exe" (
    set "PATH=%%D;%PATH%"
    goto detect
  )
)
:detect
for %%M in (mingw32-make.exe make.exe) do if not defined MAKEBIN if not "%%~$PATH:M"=="" set "MAKEBIN=%%~$PATH:M"
for %%C in (gcc.exe clang.exe) do if not defined COMPILER if not "%%~$PATH:C"=="" set "COMPILER=%%C"
if defined MAKEBIN if defined COMPILER goto build
rem Reuse a previously installed local LLVM-MinGW toolchain, offline only.
set "BIN=%LOCALAPPDATA%\PolarCourier\llvm-mingw-20261215-ucrt-x86_64\bin"
if not exist "%BIN%\mingw32-make.exe" goto missing
if not exist "%BIN%\x86_64-w64-mingw32-clang.exe" goto missing
set "PATH=%BIN%;%PATH%"
set "MAKEBIN=%BIN%\mingw32-make.exe"
set "COMPILER=x86_64-w64-mingw32-clang.exe"
:build
echo Using "%MAKEBIN%" CC=%COMPILER% %GOAL%
"%MAKEBIN%" CC=%COMPILER% %GOAL%
exit /b %errorlevel%
:missing
echo GNU Make and a C compiler are required. No downloads attempted.
echo For a demo without compilation, open dist\PolarCourier.exe
exit /b 1
