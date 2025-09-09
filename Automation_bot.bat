@echo off

:: Path to the PowerShell log monitoring script
set MonitorScript=C:\Users\Sumantra Prajapati\Desktop\Real_bot\Monitorlogs.ps1

:: Path to the Python script
set PythonScript=C:\Users\Sumantra Prajapati\Desktop\backtesting\message_handler.py

:: Open a new terminal for the Python script
start py "%PythonScript%"

:: Wait for 5 seconds
timeout /t 5 /nobreak >nul

:: Open a new terminal for log monitoring
start powershell -NoExit -Command "& '%MonitorScript%'"

:: Optional: Exit the batch script
exit
