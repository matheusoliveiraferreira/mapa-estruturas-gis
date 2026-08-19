#!/usr/bin/env python3
"""
Script para iniciar o serviço de backup automático
Mapa de Postes - Sistema de Gerenciamento
"""

import os
import sys
import subprocess
import time
import logging
from pathlib import Path

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup_service.log'),
        logging.StreamHandler()
    ]
)

def check_dependencies():
    """Verifica se as dependências estão instaladas"""
    try:
        import schedule
        import pandas as pd
        logging.info("Dependências verificadas com sucesso")
        return True
    except ImportError as e:
        logging.error(f"Dependência não encontrada: {e}")
        logging.info("Execute: pip install -r requirements.txt")
        return False

def start_backup_service():
    """Inicia o serviço de backup automático"""
    if not check_dependencies():
        return False
    
    try:
        # Verificar se o arquivo de dados existe
        data_file = Path("ARQUIVOS/postes_totais.xlsx")
        if not data_file.exists():
            logging.warning(f"Arquivo de dados não encontrado: {data_file}")
            logging.info("O serviço será iniciado, mas os backups falharão até que o arquivo seja criado")
        
        # Criar diretório de backups
        backup_dir = Path("backups")
        backup_dir.mkdir(exist_ok=True)
        
        logging.info("Iniciando serviço de backup automático...")
        logging.info("Pressione Ctrl+C para parar o serviço")
        
        # Importar e executar o sistema de backup
        from backup_scheduler import main
        main()
        
    except KeyboardInterrupt:
        logging.info("Serviço de backup interrompido pelo usuário")
        return True
    except Exception as e:
        logging.error(f"Erro ao iniciar serviço de backup: {e}")
        return False

def install_as_service():
    """Instala o backup como serviço do sistema (Windows)"""
    try:
        import win32serviceutil
        import win32service
        import win32event
        
        logging.info("Funcionalidade de serviço Windows não implementada nesta versão")
        logging.info("Execute manualmente: python start_backup_service.py")
        
    except ImportError:
        logging.info("Para instalar como serviço Windows, instale: pip install pywin32")

def main():
    """Função principal"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install-service":
            install_as_service()
            return
        elif sys.argv[1] == "--check":
            if check_dependencies():
                print("✓ Todas as dependências estão instaladas")
                print("✓ Pronto para executar o serviço de backup")
            else:
                print("✗ Dependências não encontradas")
                print("Execute: pip install -r requirements.txt")
            return
        elif sys.argv[1] == "--help":
            print("Uso: python start_backup_service.py [opção]")
            print("")
            print("Opções:")
            print("  --check           Verifica dependências")
            print("  --install-service Instala como serviço Windows")
            print("  --help           Mostra esta ajuda")
            print("")
            print("Sem opções: Inicia o serviço de backup")
            return
    
    # Iniciar serviço normalmente
    success = start_backup_service()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()