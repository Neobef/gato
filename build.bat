@echo off
chcp 65001 >nul
echo ========================================
echo   Desktop Cat - Generar ejecutable
echo ========================================
echo.

REM Ir a la carpeta de este script
cd /d "%~dp0"

echo [1/3] Instalando dependencias...
python -m pip install -r requirements.txt pyinstaller --quiet
if errorlevel 1 (
    echo Error instalando dependencias.
    pause
    exit /b 1
)

echo [2/3] Limpiando builds anteriores...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/3] Empaquetando con PyInstaller...
python -m PyInstaller build.spec --noconfirm
if errorlevel 1 (
    echo Error al generar el ejecutable.
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Listo!
echo   Ejecutable: dist\DesktopCat.exe
echo ========================================
echo.
echo Puedes copiar DesktopCat.exe a cualquier PC con Windows 10/11.
echo La configuracion se guardara en una carpeta "data" junto al .exe.
echo.
pause
