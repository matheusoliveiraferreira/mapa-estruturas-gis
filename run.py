
import os
import sys
import subprocess

def verificar_dependencias():
    """Verifica se as dependências estão instaladas."""
    try:
        import flask
        import pandas
        import folium
        import werkzeug
        print("✅ Todas as dependências necessárias estão instaladas.")
        return True
    except ImportError as e:
        print(f"❌ Dependência faltando: {e}")
        return False

def instalar_dependencias():
    """Instala as dependências do projeto."""
    print("📦 Instalando dependências...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependências instaladas com sucesso!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Erro ao instalar dependências.")
        return False

def verificar_banco_dados():
    """Verifica se o banco de dados existe e está inicializado."""
    if not os.path.exists('database/mapa_login.db'):
        print("🔄 Banco de dados não encontrado. Inicializando...")
        try:
            # Muda para o diretório database para executar o script
            os.chdir('database')
            subprocess.check_call([sys.executable, "init_db.py"])
            os.chdir('..')  # Volta para o diretório original
            print("✅ Banco de dados inicializado com sucesso!")
        except subprocess.CalledProcessError:
            print("❌ Erro ao inicializar o banco de dados.")
            return False
    else:
        print("✅ Banco de dados encontrado.")
    return True

def verificar_arquivo_excel():
    """Verifica se o arquivo Excel existe."""
    if os.path.exists('postes_piratininga.xlsx'):
        print("✅ Arquivo Excel encontrado.")
        return True
    else:
        print("⚠️ Arquivo Excel 'postes_piratininga.xlsx' não encontrado.")
        print("⚠️ Copie o arquivo para o diretório raiz do projeto.")
        
        # Verifica se o arquivo existe no projeto original
        if os.path.exists('../mapa_interno/postes_piratininga.xlsx'):
            print("🔄 Arquivo encontrado no projeto original. Copiando...")
            try:
                import shutil
                shutil.copy('../mapa_interno/postes_piratininga.xlsx', '.')
                print("✅ Arquivo copiado com sucesso!")
                return True
            except Exception as e:
                print(f"❌ Erro ao copiar arquivo: {e}")
        return False

def iniciar_servidor():
    """Inicia o servidor Flask."""
    print("🚀 Iniciando servidor...")
    try:
        from app import app
        app.run(debug=True, host='0.0.0.0', port=5086)
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("🌐 Sistema de Mapa com Login - Inicialização")
    print("=" * 50)
    
    # Verifica e instala dependências se necessário
    if not verificar_dependencias():
        if not instalar_dependencias():
            print("❌ Não foi possível instalar as dependências. Abortando.")
            sys.exit(1)
    
    # Verifica o arquivo Excel
    verificar_arquivo_excel()
    
    # Verifica e inicializa o banco de dados se necessário
    if not verificar_banco_dados():
        print("❌ Não foi possível inicializar o banco de dados. Abortando.")
        sys.exit(1)
    
    
    print("\n Tudo pronto! Iniciando o servidor...\n")
    iniciar_servidor()
