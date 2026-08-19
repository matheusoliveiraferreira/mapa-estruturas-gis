#!/bin/bash

echo "========================================"
echo "   INSTALADOR MAPA DE POSTES - LINUX/MAC"
echo "========================================"
echo

# Verifica se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "❌ ERRO: Python3 não encontrado!"
    echo "Por favor, instale Python 3.8 ou superior"
    echo "Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "CentOS/RHEL: sudo yum install python3 python3-pip"
    echo "macOS: brew install python3"
    exit 1
fi

echo "✅ Python3 encontrado!"
echo

# Verifica se pip está instalado
if ! command -v pip3 &> /dev/null; then
    echo "❌ ERRO: pip3 não encontrado!"
    echo "Por favor, instale pip3"
    echo "Ubuntu/Debian: sudo apt install python3-pip"
    exit 1
fi

echo "✅ pip3 encontrado!"
echo

# Torna o script executável
chmod +x install.sh

# Executa o script de setup
echo "🚀 Iniciando instalação..."
python3 setup.py

if [ $? -ne 0 ]; then
    echo
    echo "❌ ERRO durante a instalação!"
    exit 1
fi

echo
echo "========================================"
echo "        INSTALAÇÃO CONCLUÍDA!"
echo "========================================"
echo
echo "Para iniciar a aplicação:"
echo "1. Execute: python3 app.py"
echo "2. Acesse: http://localhost:5000"
echo "3. Login: admin | Senha: admin123"
echo