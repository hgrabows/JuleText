@echo off
REM Windows: Doppelklick startet JuleText und oeffnet den Browser.
cd /d "%~dp0"
start "" cmd /c "timeout /t 6 >nul & start http://127.0.0.1:5055"
.venv\Scripts\python.exe app.py
pause
