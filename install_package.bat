@echo off
echo ========================================
echo   INSTALADOR SISTEMA MAPA DE POSTES
echo ========================================
echo.

REM Verifica se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado!
    echo Por favor, instale Python 3.8 ou superior primeiro.
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python encontrado!
python --version

echo.
echo Iniciando instalacao...
echo.

REM Executa o instalador
python installer.py --source "%~dp0"

echo.
echo Instalacao concluida!
echo.
pause