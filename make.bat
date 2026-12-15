@echo off
cd /d "%~dp0"
gcc -std=c11 -O2 -Wall -Wextra -Igenerated src\windows.c src\terminal.c src\vm.c -o polar-courier.exe
if errorlevel 1 exit /b 1
polar-courier.exe
