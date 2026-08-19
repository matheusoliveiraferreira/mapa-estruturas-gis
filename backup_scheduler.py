#!/usr/bin/env python3
"""
Sistema de Backup Automático e Validação de Dados
Mapa de Postes - Sistema de Gerenciamento
"""

import os
import shutil
import schedule
import time
import pandas as pd
import logging
from datetime import datetime, timedelta
from pathlib import Path

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup_system.log'),
        logging.StreamHandler()
    ]
)

class BackupSystem:
    """Sistema de backup automático e validação de dados"""
    
    def __init__(self, data_file_path, backup_dir=None, max_backups=30):
        self.data_file = Path(data_file_path)
        self.backup_dir = Path(backup_dir) if backup_dir else self.data_file.parent / 'backups'
        self.max_backups = max_backups
        
        # Criar diretório de backup se não existir
        self.backup_dir.mkdir(exist_ok=True)
        
        logging.info(f"Sistema de backup inicializado")
        logging.info(f"Arquivo de dados: {self.data_file}")
        logging.info(f"Diretório de backup: {self.backup_dir}")
    
    def validate_data_file(self):
        """Valida a estrutura e integridade do arquivo de dados"""
        try:
            if not self.data_file.exists():
                logging.error(f"Arquivo de dados não encontrado: {self.data_file}")
                return False, "Arquivo de dados não encontrado"
            
            # Ler arquivo Excel
            df = pd.read_excel(self.data_file)
            
            # Verificar colunas obrigatórias
            required_columns = ['Latitude', 'Longitude', 'Municipio', 'Status']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                error_msg = f"Colunas obrigatórias ausentes: {', '.join(missing_columns)}"
                logging.error(error_msg)
                return False, error_msg
            
            # Validar coordenadas
            invalid_coords = df[
                ~((df['Latitude'].between(-90, 90)) & 
                  (df['Longitude'].between(-180, 180)))
            ]
            
            if len(invalid_coords) > 0:
                warning_msg = f"Encontradas {len(invalid_coords)} coordenadas inválidas"
                logging.warning(warning_msg)
            
            # Verificar registros vazios
            empty_records = df[df.isnull().any(axis=1)]
            if len(empty_records) > 0:
                warning_msg = f"Encontrados {len(empty_records)} registros com campos vazios"
                logging.warning(warning_msg)
            
            logging.info(f"Validação concluída: {len(df)} registros, {df['Municipio'].nunique()} municípios")
            return True, f"Arquivo válido: {len(df)} registros"
            
        except Exception as e:
            error_msg = f"Erro na validação: {str(e)}"
            logging.error(error_msg)
            return False, error_msg
    
    def create_backup(self, backup_type="scheduled"):
        """Cria um backup do arquivo de dados"""
        try:
            if not self.data_file.exists():
                logging.error("Arquivo de dados não encontrado para backup")
                return False, "Arquivo não encontrado"
            
            # Validar dados antes do backup
            is_valid, validation_msg = self.validate_data_file()
            if not is_valid:
                logging.error(f"Backup cancelado devido a dados inválidos: {validation_msg}")
                return False, f"Dados inválidos: {validation_msg}"
            
            # Gerar nome do backup
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_filename = f"{backup_type}_backup_{timestamp}.xlsx"
            backup_path = self.backup_dir / backup_filename
            
            # Criar backup
            shutil.copy2(self.data_file, backup_path)
            
            # Limpar backups antigos
            self.cleanup_old_backups()
            
            logging.info(f"Backup criado com sucesso: {backup_filename}")
            return True, backup_filename
            
        except Exception as e:
            error_msg = f"Erro ao criar backup: {str(e)}"
            logging.error(error_msg)
            return False, error_msg
    
    def cleanup_old_backups(self):
        """Remove backups antigos mantendo apenas os mais recentes"""
        try:
            backup_files = list(self.backup_dir.glob("*.xlsx"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            if len(backup_files) > self.max_backups:
                files_to_remove = backup_files[self.max_backups:]
                for file_path in files_to_remove:
                    file_path.unlink()
                    logging.info(f"Backup antigo removido: {file_path.name}")
                
                logging.info(f"Limpeza concluída: {len(files_to_remove)} backups removidos")
            
        except Exception as e:
            logging.error(f"Erro na limpeza de backups: {str(e)}")
    
    def get_backup_stats(self):
        """Retorna estatísticas dos backups"""
        try:
            backup_files = list(self.backup_dir.glob("*.xlsx"))
            
            if not backup_files:
                return {
                    'total_backups': 0,
                    'total_size': 0,
                    'oldest_backup': None,
                    'newest_backup': None
                }
            
            total_size = sum(f.stat().st_size for f in backup_files)
            backup_files.sort(key=lambda x: x.stat().st_mtime)
            
            return {
                'total_backups': len(backup_files),
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'oldest_backup': {
                    'name': backup_files[0].name,
                    'date': datetime.fromtimestamp(backup_files[0].stat().st_mtime).strftime('%d/%m/%Y %H:%M:%S')
                },
                'newest_backup': {
                    'name': backup_files[-1].name,
                    'date': datetime.fromtimestamp(backup_files[-1].stat().st_mtime).strftime('%d/%m/%Y %H:%M:%S')
                }
            }
            
        except Exception as e:
            logging.error(f"Erro ao obter estatísticas: {str(e)}")
            return {}
    
    def restore_backup(self, backup_filename):
        """Restaura um backup específico"""
        try:
            backup_path = self.backup_dir / backup_filename
            
            if not backup_path.exists():
                return False, "Backup não encontrado"
            
            # Criar backup do arquivo atual antes de restaurar
            current_backup_name = f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            current_backup_path = self.backup_dir / current_backup_name
            
            if self.data_file.exists():
                shutil.copy2(self.data_file, current_backup_path)
            
            # Restaurar backup
            shutil.copy2(backup_path, self.data_file)
            
            # Validar dados restaurados
            is_valid, validation_msg = self.validate_data_file()
            if not is_valid:
                # Reverter se dados inválidos
                if current_backup_path.exists():
                    shutil.copy2(current_backup_path, self.data_file)
                return False, f"Backup inválido: {validation_msg}"
            
            logging.info(f"Backup restaurado com sucesso: {backup_filename}")
            return True, f"Backup {backup_filename} restaurado com sucesso"
            
        except Exception as e:
            error_msg = f"Erro ao restaurar backup: {str(e)}"
            logging.error(error_msg)
            return False, error_msg

def scheduled_backup():
    """Função para backup agendado"""
    backup_system = BackupSystem(
        data_file_path="dados_postes.xlsx",
        max_backups=50  # Manter 50 backups
    )
    
    success, message = backup_system.create_backup("scheduled")
    if success:
        logging.info(f"Backup automático concluído: {message}")
    else:
        logging.error(f"Falha no backup automático: {message}")

def scheduled_validation():
    """Função para validação agendada"""
    backup_system = BackupSystem("dados_postes.xlsx")
    
    is_valid, message = backup_system.validate_data_file()
    if is_valid:
        logging.info(f"Validação automática: {message}")
    else:
        logging.error(f"Validação automática falhou: {message}")
        # Criar backup de emergência se dados estão corrompidos
        backup_system.create_backup("emergency")

def main():
    """Função principal do sistema de backup"""
    logging.info("Iniciando sistema de backup automático...")
    
    # Agendar backups
    schedule.every().day.at("02:00").do(scheduled_backup)  # Backup diário às 2h
    schedule.every().hour.do(scheduled_validation)         # Validação a cada hora
    schedule.every().sunday.at("01:00").do(lambda: BackupSystem("dados_postes.xlsx").cleanup_old_backups())  # Limpeza semanal
    
    logging.info("Agendamentos configurados:")
    logging.info("- Backup diário às 02:00")
    logging.info("- Validação a cada hora")
    logging.info("- Limpeza de backups aos domingos às 01:00")
    
    # Executar backup inicial
    scheduled_backup()
    
    # Loop principal
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Verificar a cada minuto
    except KeyboardInterrupt:
        logging.info("Sistema de backup interrompido pelo usuário")
    except Exception as e:
        logging.error(f"Erro no sistema de backup: {str(e)}")

if __name__ == "__main__":
    main()