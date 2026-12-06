@echo off
setlocal
cd /d "%~dp0"

set "BUILD_ENV=%~dp0.venv-build"
set "DIST_DIR=%~dp0dist_windows"
set "WORK_DIR=%~dp0build_windows"

if not exist "%BUILD_ENV%\Scripts\python.exe" (
    py -3 -m venv "%BUILD_ENV%"
    if errorlevel 1 goto failed
)

"%BUILD_ENV%\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed

"%BUILD_ENV%\Scripts\python.exe" -m pip install -r requirements.txt -r requirements-build.txt
if errorlevel 1 goto failed

"%BUILD_ENV%\Scripts\python.exe" -m PyInstaller ^
    --clean ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name FinanceEscompte ^
    --distpath "%DIST_DIR%" ^
    --workpath "%WORK_DIR%" ^
    --specpath "%WORK_DIR%" ^
    main.py
if errorlevel 1 goto failed

echo.
echo Build complete: "%DIST_DIR%\FinanceEscompte.exe"
exit /b 0

:failed
echo.
echo Build failed. Check the error above.
exit /b 1
