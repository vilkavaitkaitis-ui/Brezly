@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Brezly JS rysio su AutoCAD bandymas.
echo Pirma atidaryk AutoCAD su bet kuriuo breziniu.
echo.
node.exe prototipas.js
echo.
echo Baigta. Ataskaita - ataskaita.txt siame aplanke.
pause
