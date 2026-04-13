@echo off
setlocal

set APP_NAME=RadioralMonitor
set SETTINGS_APP_NAME=RadioralMonitorSettings
set ROOT_DIR=%~dp0\..\..
set DIST_DIR=%ROOT_DIR%\dist
set BUILD_DIR=%ROOT_DIR%\build
set SPEC_DIR=%ROOT_DIR%\packaging\windows
set ICON_FILE=%ROOT_DIR%\packaging\windows\assets\radioral.ico
set VERSION_FILE=%ROOT_DIR%\packaging\windows\version_info.txt

if not exist "%ROOT_DIR%\venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado em venv.
    echo Crie com: py -3 -m venv venv
    exit /b 1
)

call "%ROOT_DIR%\venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r "%ROOT_DIR%\requirements.txt" pyinstaller
python "%ROOT_DIR%\packaging\windows\generate_icon.py"

if errorlevel 1 exit /b 1

if exist "%DIST_DIR%" rmdir /s /q "%DIST_DIR%"
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"

pyinstaller ^
  --name %APP_NAME% ^
  --onefile ^
    --noconsole ^
  --icon "%ICON_FILE%" ^
  --version-file "%VERSION_FILE%" ^
  "%ROOT_DIR%\tray_app.py"

if errorlevel 1 exit /b 1

pyinstaller ^
    --name %SETTINGS_APP_NAME% ^
    --onefile ^
    --noconsole ^
  --icon "%ICON_FILE%" ^
  --version-file "%VERSION_FILE%" ^
    "%ROOT_DIR%\settings_app.py"

if errorlevel 1 exit /b 1

copy /Y "%ROOT_DIR%\config.example.json" "%DIST_DIR%\config.example.json"

if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
    "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%SPEC_DIR%\installer.iss"
) else (
    echo Inno Setup 6 nao encontrado. Instalador .exe nao foi gerado.
    echo O executavel standalone esta em dist\%APP_NAME%.exe
)

endlocal