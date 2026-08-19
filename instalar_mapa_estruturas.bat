@echo off
chcp 65001 >nul
title Instalador - Mapa de Estruturas

echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                    MAPA DE ESTRUTURAS                        ║
echo ║                   Instalador Automático                      ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

:: Verifica se o Python está instalado
echo 🔍 Verificando se o Python está instalado...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ❌ ERRO: Python não foi encontrado no sistema!
    echo.
    echo 📥 Por favor, instale o Python primeiro:
    echo    1. Acesse: https://www.python.org/downloads/
    echo    2. Baixe a versão mais recente do Python
    echo    3. Durante a instalação, marque "Add Python to PATH"
    echo    4. Execute este instalador novamente
    echo.
    pause
    exit /b 1
)

:: Mostra a versão do Python encontrada
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✅ Python %PYTHON_VERSION% encontrado!
echo.

:: Verifica se o pip está disponível
echo 🔍 Verificando pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERRO: pip não está disponível!
    echo 📥 Instalando pip...
    python -m ensurepip --upgrade
    if errorlevel 1 (
        echo ❌ Falha ao instalar pip. Instale manualmente.
        pause
        exit /b 1
    )
)
echo ✅ pip disponível!
echo.

:: Pergunta se o usuário quer continuar
echo 🚀 Pronto para instalar o Mapa de Estruturas!
echo.
echo    Esta instalação irá:
echo    • Instalar as dependências Python necessárias
echo    • Criar um atalho na área de trabalho
echo    • Criar um atalho no menu iniciar
echo    • Configurar o banco de dados
echo.
set /p CONTINUAR="Deseja continuar? (S/N): "
if /i not "%CONTINUAR%"=="S" if /i not "%CONTINUAR%"=="s" (
    echo.
    echo ⚠️  Instalação cancelada pelo usuário.
    pause
    exit /b 0
)

echo.
echo ═══════════════════════════════════════════════════════════════
echo 🔧 INICIANDO INSTALAÇÃO...
echo ═══════════════════════════════════════════════════════════════
echo.

:: Executa o instalador Python
echo 📦 Executando instalador...
python installer.py

if errorlevel 1 (
    echo.
    echo ❌ ERRO durante a instalação!
    echo.
    echo 🔧 Possíveis soluções:
    echo    1. Execute como Administrador
    echo    2. Verifique sua conexão com a internet
    echo    3. Desative temporariamente o antivírus
    echo.
    pause
    exit /b 1
)

echo.
echo ═══════════════════════════════════════════════════════════════
echo 🎉 INSTALAÇÃO CONCLUÍDA COM SUCESSO!
echo ═══════════════════════════════════════════════════════════════
echo.
echo 📋 O que foi instalado:
echo    ✅ Dependências Python
echo    ✅ Atalho na área de trabalho: "Mapa de Estruturas"
echo    ✅ Atalho no menu iniciar
echo    ✅ Script de inicialização
echo.
echo 🚀 Como usar:
echo    • Clique duas vezes no atalho "Mapa de Estruturas" na área de trabalho
echo    • OU execute o arquivo "Iniciar_Mapa_Estruturas.bat"
echo    • A aplicação abrirá automaticamente no seu navegador
echo.
echo 🌐 Endereço da aplicação: http://localhost:5000
echo.
echo 💡 Dica: Adicione este endereço aos favoritos do seu navegador!
echo.

:: Pergunta se quer iniciar agora
set /p INICIAR="Deseja iniciar a aplicação agora? (S/N): "
if /i "%INICIAR%"=="S" if exist "Iniciar_Mapa_Estruturas.bat" (
    echo.
    echo 🚀 Iniciando Mapa de Estruturas...
    start "" "Iniciar_Mapa_Estruturas.bat"
) else if /i "%INICIAR%"=="s" if exist "Iniciar_Mapa_Estruturas.bat" (
    echo.
    echo 🚀 Iniciando Mapa de Estruturas...
    start "" "Iniciar_Mapa_Estruturas.bat"
)

echo.
echo Obrigado por usar o Mapa de Estruturas! 🗺️⚡
pause