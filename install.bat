@echo off
echo ========================================
echo    INSTALADOR MAPA DE POSTES - WINDOWS
echo ========================================
echo.

REM Verifica se Python está instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERRO: Python nao encontrado!
    echo Por favor, instale Python 3.8 ou superior
    echo Download: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python encontrado!
echo.

REM Executa o script de setup
echo Iniciando instalacao...
python setup.py

if %errorlevel% neq 0 (
    echo.
    echo ERRO durante a instalacao!
    pause
    exit /b 1
)

echo.
echo ========================================
echo        INSTALACAO CONCLUIDA!
echo ========================================
echo.
echo Para iniciar a aplicacao:
echo 1. Execute: python app.py
echo 2. Acesse: http://localhost:5000
echo 3. Login: admin ^| Senha: admin123
echo.
pause