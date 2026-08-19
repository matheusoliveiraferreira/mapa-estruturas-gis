@echo off
title Mapa de Estruturas
cd /d "C:\Users\matheus\Desktop\mapa_login"
echo Iniciando Mapa de Estruturas...
echo.
python app.py
if errorlevel 1 (
    echo.
    echo Erro ao iniciar a aplicacao. Verifique se o Python esta instalado.
    pause
)
