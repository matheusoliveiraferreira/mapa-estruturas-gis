#!/usr/bin/env python3
"""
Setup script para instalação da aplicação Mapa de Postes
"""

import os
import sys
import subprocess
import sqlite3
from pathlib import Path

def print_step(message):
    """Imprime uma mensagem de etapa com formatação"""
    print(f"\n{'='*60}")
    print(f"🔧 {message}")
    print(f"{'='*60}")

def check_python_version():
    """Verifica se a versão do Python é compatível"""
    print_step("Verificando versão do Python")
    
    if sys.version_info < (3, 8):
        print("❌ Erro: Python 3.8 ou superior é necessário!")
        print(f"Versão atual: {sys.version}")
        sys.exit(1)
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} - OK")

def install_dependencies():
    """Instala as dependências do requirements.txt"""
    print_step("Instalando dependências")
    
    try:
        # Atualiza pip primeiro
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # Instala dependências
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependências instaladas com sucesso!")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao instalar dependências: {e}")
        sys.exit(1)

def create_directories():
    """Cria diretórios necessários"""
    print_step("Criando estrutura de diretórios")
    
    directories = [
        "data/json",
        "data/json/objetos",
        "database",
        "exports",
        "static/exports",
        "static/temp",
        "temp",
        "generated_files/excel",
        "generated_files/json",
        "arquivos_gerados"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Diretório criado: {directory}")

def setup_database():
    """Configura o banco de dados inicial"""
    print_step("Configurando banco de dados")
    
    try:
        # Cria o banco de dados se não existir
        db_path = "database/mapa_login.db"
        
        if not os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Cria tabela de usuários
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    is_admin INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Cria tabela de atividades
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    activity_type TEXT,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # Cria tabela de acessos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS page_access (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    page TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            # Cria usuário admin padrão (senha: admin123)
            # Hash da senha 'admin123'
            admin_password_hash = "240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9"
            
            cursor.execute('''
                INSERT OR IGNORE INTO users (username, password, is_admin)
                VALUES (?, ?, ?)
            ''', ("admin", admin_password_hash, 1))
            
            conn.commit()
            conn.close()
            
            print("✅ Banco de dados configurado com sucesso!")
            print("👤 Usuário admin criado - Login: admin | Senha: admin123")
        else:
            print("✅ Banco de dados já existe")
            
    except Exception as e:
        print(f"❌ Erro ao configurar banco de dados: {e}")
        sys.exit(1)

def create_config_files():
    """Cria arquivos de configuração necessários"""
    print_step("Criando arquivos de configuração")
    
    # Cria arquivo de configuração da API se não existir
    api_config_path = "api_config.json"
    if not os.path.exists(api_config_path):
        api_config = {
            "debug": False,
            "host": "0.0.0.0",
            "port": 5000,
            "cache_ttl": 900,
            "max_cache_size": 100
        }
        
        import json
        with open(api_config_path, 'w', encoding='utf-8') as f:
            json.dump(api_config, f, indent=4, ensure_ascii=False)
        
        print("✅ Arquivo de configuração da API criado")
    else:
        print("✅ Arquivo de configuração da API já existe")

def check_excel_file():
    """Verifica se o arquivo Excel principal existe"""
    print_step("Verificando arquivo de dados")
    
    excel_path = "ARQUIVOS/postes_totais.xlsx"
    if not os.path.exists(excel_path):
        print("⚠️  Arquivo de dados não encontrado!")
        print(f"📁 Crie o diretório 'ARQUIVOS' e coloque o arquivo 'postes_totais.xlsx'")
        print("📋 Ou use a interface web para fazer upload dos dados após a instalação")
    else:
        print("✅ Arquivo de dados encontrado")

def main():
    """Função principal de instalação"""
    print("🚀 INSTALADOR DA APLICAÇÃO MAPA DE POSTES")
    print("=" * 60)
    
    try:
        check_python_version()
        install_dependencies()
        create_directories()
        setup_database()
        create_config_files()
        check_excel_file()
        
        print_step("INSTALAÇÃO CONCLUÍDA COM SUCESSO!")
        print("🎉 A aplicação está pronta para uso!")
        print("\n📋 PRÓXIMOS PASSOS:")
        print("1. Execute: python app.py")
        print("2. Acesse: http://localhost:5000")
        print("3. Login: admin | Senha: admin123")
        print("4. Faça upload dos dados Excel na interface de administração")
        print("\n⚠️  IMPORTANTE: Altere a senha do admin após o primeiro login!")
        
    except KeyboardInterrupt:
        print("\n❌ Instalação cancelada pelo usuário")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro durante a instalação: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()