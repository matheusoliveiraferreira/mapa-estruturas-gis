#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instalador do Mapa de Estruturas
Cria atalhos na área de trabalho e menu iniciar
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

class MapaEstruturasInstaller:
    def __init__(self):
        self.app_name = "Mapa de Estruturas"
        self.app_dir = Path(__file__).parent.absolute()
        
    def install_dependencies(self):
        """Instala as dependências Python necessárias"""
        print("🔧 Instalando dependências...")
        
        # Instala pywin32 e winshell para criar atalhos
        additional_deps = ["pywin32", "winshell", "Pillow"]
        
        for dep in additional_deps:
            try:
                print(f"  📦 Instalando {dep}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", dep], 
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"  ✅ {dep} instalado com sucesso")
            except subprocess.CalledProcessError:
                print(f"  ⚠️  {dep} já instalado ou erro na instalação")
        
        # Instala dependências do requirements.txt
        req_file = self.app_dir / "requirements.txt"
        if req_file.exists():
            try:
                print("  📦 Instalando dependências do requirements.txt...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("  ✅ Dependências do requirements.txt instaladas!")
            except subprocess.CalledProcessError as e:
                print(f"  ⚠️  Erro ao instalar requirements.txt: {e}")
        
        return True
    
    def create_launcher_script(self):
        """Cria script de inicialização da aplicação"""
        launcher_content = f'''@echo off
title Mapa de Estruturas
cd /d "{self.app_dir}"
echo Iniciando Mapa de Estruturas...
echo.
python app.py
if errorlevel 1 (
    echo.
    echo Erro ao iniciar a aplicacao. Verifique se o Python esta instalado.
    pause
)
'''
        
        launcher_path = self.app_dir / "Iniciar_Mapa_Estruturas.bat"
        with open(launcher_path, 'w', encoding='utf-8') as f:
            f.write(launcher_content)
        
        print(f"✅ Script de inicialização criado: {launcher_path}")
        return launcher_path
    
    def convert_png_to_ico(self):
        """Converte o logo PNG para ICO para usar como ícone"""
        try:
            from PIL import Image
            
            logo_path = self.app_dir / "static" / "logo.png"
            ico_path = self.app_dir / "logo.ico"
            
            if logo_path.exists() and not ico_path.exists():
                print("🎨 Convertendo logo para formato ICO...")
                img = Image.open(logo_path)
                # Redimensiona para tamanhos padrão de ícone
                img = img.resize((64, 64), Image.Resampling.LANCZOS)
                img.save(ico_path, format='ICO', sizes=[(16,16), (32,32), (48,48), (64,64)])
                print("✅ Logo convertido para ICO!")
                return ico_path
            elif ico_path.exists():
                return ico_path
            else:
                print("⚠️  Logo não encontrado, usando ícone padrão")
                return None
                
        except ImportError:
            print("⚠️  Pillow não disponível, usando ícone padrão")
            return None
        except Exception as e:
            print(f"⚠️  Erro ao converter logo: {e}")
            return None
    
    def create_desktop_shortcut(self, launcher_path):
        """Cria atalho na área de trabalho usando PowerShell"""
        try:
            import winshell
            from win32com.client import Dispatch
            
            desktop = winshell.desktop()
            shortcut_path = os.path.join(desktop, f"{self.app_name}.lnk")
            
            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(shortcut_path)
            shortcut.Targetpath = str(launcher_path)
            shortcut.WorkingDirectory = str(self.app_dir)
            shortcut.WindowStyle = 1  # Normal window
            
            # Define o ícone
            ico_path = self.convert_png_to_ico()
            if ico_path and ico_path.exists():
                shortcut.IconLocation = str(ico_path)
            
            shortcut.Description = "Sistema de Mapeamento de Estruturas Elétricas"
            shortcut.save()
            
            print(f"✅ Atalho criado na área de trabalho!")
            return True
            
        except Exception as e:
            print(f"⚠️  Erro ao criar atalho (tentando método alternativo): {e}")
            return self.create_desktop_shortcut_powershell(launcher_path)
    
    def create_desktop_shortcut_powershell(self, launcher_path):
        """Método alternativo usando PowerShell diretamente"""
        try:
            desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
            shortcut_path = os.path.join(desktop_path, f"{self.app_name}.lnk")
            
            # Comando PowerShell para criar atalho
            ps_command = f'''
$WshShell = New-Object -comObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
$Shortcut.TargetPath = "{launcher_path}"
$Shortcut.WorkingDirectory = "{self.app_dir}"
$Shortcut.Description = "Sistema de Mapeamento de Estruturas Elétricas"
$Shortcut.Save()
'''
            
            # Executa o comando PowerShell
            subprocess.run(["powershell", "-Command", ps_command], 
                         check=True, capture_output=True, text=True)
            
            print(f"✅ Atalho criado na área de trabalho (PowerShell)!")
            return True
            
        except Exception as e:
            print(f"❌ Erro ao criar atalho: {e}")
            return False
    
    def create_start_menu_shortcut(self, launcher_path):
        """Cria atalho no menu iniciar"""
        try:
            import winshell
            from win32com.client import Dispatch
            
            start_menu = winshell.start_menu()
            app_folder = os.path.join(start_menu, self.app_name)
            
            # Cria pasta no menu iniciar se não existir
            os.makedirs(app_folder, exist_ok=True)
            
            shortcut_path = os.path.join(app_folder, f"{self.app_name}.lnk")
            
            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(shortcut_path)
            shortcut.Targetpath = str(launcher_path)
            shortcut.WorkingDirectory = str(self.app_dir)
            shortcut.WindowStyle = 1
            
            # Define o ícone
            ico_path = self.app_dir / "logo.ico"
            if ico_path.exists():
                shortcut.IconLocation = str(ico_path)
            
            shortcut.Description = "Sistema de Mapeamento de Estruturas Elétricas"
            shortcut.save()
            
            print(f"✅ Atalho criado no menu iniciar!")
            return True
            
        except Exception as e:
            print(f"⚠️  Erro ao criar atalho no menu iniciar: {e}")
            return False
    
    def setup_database(self):
        """Configura o banco de dados se necessário"""
        try:
            db_init_script = self.app_dir / "database" / "init_db.py"
            if db_init_script.exists():
                print("🗄️  Configurando banco de dados...")
                subprocess.check_call([sys.executable, str(db_init_script)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("✅ Banco de dados configurado!")
            return True
        except Exception as e:
            print(f"⚠️  Aviso: Não foi possível configurar o banco de dados: {e}")
            return True  # Não é crítico
    
    def install(self):
        """Executa a instalação completa"""
        print("🚀 Instalador do Mapa de Estruturas")
        print("=" * 50)
        
        # 1. Instalar dependências
        if not self.install_dependencies():
            print("❌ Falha na instalação das dependências!")
            return False
        
        # 2. Configurar banco de dados
        self.setup_database()
        
        # 3. Criar script de inicialização
        launcher_path = self.create_launcher_script()
        
        # 4. Criar atalhos
        desktop_success = self.create_desktop_shortcut(launcher_path)
        menu_success = self.create_start_menu_shortcut(launcher_path)
        
        print("=" * 50)
        print("🎉 Instalação concluída!")
        print(f"📍 Aplicação localizada em: {self.app_dir}")
        
        if desktop_success:
            print(f"🖥️  Atalho criado na área de trabalho: '{self.app_name}'")
        
        if menu_success:
            print(f"📋 Atalho criado no menu iniciar")
        
        print("\n🚀 Para iniciar a aplicação:")
        print("   • Clique duas vezes no atalho da área de trabalho, OU")
        print("   • Execute o arquivo 'Iniciar_Mapa_Estruturas.bat'")
        print("\n💡 A aplicação abrirá no navegador em http://localhost:5000")
        
        return True

def main():
    """Função principal do instalador"""
    try:
        installer = MapaEstruturasInstaller()
        success = installer.install()
        
        if success:
            input("\n✅ Pressione Enter para finalizar...")
        else:
            input("\n❌ Instalação falhou. Pressione Enter para sair...")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Instalação cancelada pelo usuário.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro inesperado durante a instalação: {e}")
        input("Pressione Enter para sair...")
        sys.exit(1)

if __name__ == "__main__":
    main()