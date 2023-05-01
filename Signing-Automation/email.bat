@echo off
:loop
"C:\Users\sys_secop\AppData\Local\Programs\Python\Python311\python.exe" "C:\Users\sys_secop\Signing\main.py"
timeout /t 180 /nobreak > nul
goto loop