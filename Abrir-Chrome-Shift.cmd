@echo off
setlocal
set "SHIFT_CHROME_EXE=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if exist "%SHIFT_CHROME_EXE%" goto abrir
set "SHIFT_CHROME_EXE=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if exist "%SHIFT_CHROME_EXE%" goto abrir
set "SHIFT_CHROME_EXE=%LocalAppData%\Google\Chrome\Application\chrome.exe"
if exist "%SHIFT_CHROME_EXE%" goto abrir
echo Google Chrome nao encontrado. Instale o Chrome e tente novamente.
pause
exit /b 1
:abrir
start "" "%SHIFT_CHROME_EXE%" --remote-debugging-port=9222 --remote-debugging-address=127.0.0.1 --user-data-dir="%LOCALAPPDATA%\ShiftSubExames\Chrome" "https://labinmed.shiftcloud.com.br/main/app"
endlocal
