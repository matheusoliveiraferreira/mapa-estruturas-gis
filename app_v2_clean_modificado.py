from flask import Flask, request, jsonify, send_file
import pandas as pd
import os
import json
import uuid
from datetime import datetime
import socket

app = Flask(__name__)

# Configurações
GENERATED_FILES_DIR = 'generated_files'
CONFIG_FILE = 'api_config.json'

# Cria pasta se não existir
if not os.path.exists(GENERATED_FILES_DIR):
    os.makedirs(GENERATED_FILES_DIR)

def get_local_ip():
    """Obtém o IP local da máquina"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "127.0.0.1"

def load_config():
    """Carrega configuração do arquivo JSON"""
    default_config = {
        "api_config": {
            "host": "127.0.0.1",
            "port": 5046,
            "base_url": f"http://{get_local_ip()}:5046",
            "generated_files_path": "generated_files"
        }
    }

    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
            current_ip = get_local_ip()
            if current_ip not in config['api_config']['base_url']:
                config['api_config']['base_url'] = f"http://{current_ip}:5046"
                save_config(config)
            return config
    except:
        save_config(default_config)
        return default_config

def save_config(config):
    """Salva configuração no arquivo JSON"""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

@app.route('/')
def index():
    """Página inicial da API"""
    config = load_config()
    return jsonify({
        'success': True,
        'message': 'API de processamento de dados do mapa',
        'config': config,
        'local_ip': get_local_ip()
    })

@app.route('/process-map-data', methods=['POST'])
def process_map_data():
    """Endpoint para receber dados JSON do mapa e gerar arquivos Excel individuais"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Nenhum dado JSON fornecido'}), 400

        # Usar o request_id recebido do payload ou gerar um novo se não existir
        request_id = data.get('request_id', str(uuid.uuid4())[:8])
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        generated_files = []
        config = load_config()

        # Extrair a lista de postes do payload
        postes = data.get('postes', [])
        
        # Processar os postes como um tipo de equipamento
        if postes and isinstance(postes, list) and len(postes) > 0:
            df = pd.DataFrame(postes)
            # Usar apenas o request_id como nome do arquivo, sem timestamp
            filename = f"postes_{request_id}.xlsx"
            filepath = os.path.join(GENERATED_FILES_DIR, filename)
            df.to_excel(filepath, index=False, engine='openpyxl')

            # Incluir a URL de download
            download_url = f"{config['api_config']['base_url']}/download/{filename}"

            generated_files.append({
                'equipment_type': 'postes',
                'filename': filename,
                'records_count': len(postes),
                'filepath': filepath,
                'download_url': download_url
            })
        
        # Processar outros tipos de equipamento se existirem no payload
        for key, equipment_list in data.items():
            if key not in ['postes', 'request_id', 'metadata'] and isinstance(equipment_list, list) and len(equipment_list) > 0:
                df = pd.DataFrame(equipment_list)
                # Usar apenas o request_id como nome do arquivo, sem timestamp
                filename = f"{key}_{request_id}.xlsx"
                filepath = os.path.join(GENERATED_FILES_DIR, filename)
                df.to_excel(filepath, index=False, engine='openpyxl')

                # Incluir a URL de download
                download_url = f"{config['api_config']['base_url']}/download/{filename}"

                generated_files.append({
                    'equipment_type': key,
                    'filename': filename,
                    'records_count': len(equipment_list),
                    'filepath': filepath,
                    'download_url': download_url
                })

        # Log da operação - também usando apenas o request_id no nome do arquivo
        log_filename = f"processing_log_{request_id}.json"
        log_filepath = os.path.join(GENERATED_FILES_DIR, log_filename)

        log_entry = {
            'request_id': request_id,
            'timestamp': datetime.now().isoformat(),
            'generated_files': generated_files,
            'total_files': len(generated_files)
        }

        with open(log_filepath, 'w', encoding='utf-8') as f:
            json.dump(log_entry, f, ensure_ascii=False, indent=2)

        # Retorna resposta com URLs de download incluídas
        return jsonify({
            'success': True,
            'message': 'Dados processados com sucesso!',
            'request_id': request_id,
            'generated_files': generated_files,
            'log_file': log_filename,
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Erro ao processar os dados'
        }), 500

@app.route('/files', methods=['GET'])
def list_files():
    """Lista todos os arquivos gerados"""
    try:
        files = []
        config = load_config()
        
        for filename in os.listdir(GENERATED_FILES_DIR):
            if filename.endswith('.xlsx'):
                filepath = os.path.join(GENERATED_FILES_DIR, filename)
                file_size = os.path.getsize(filepath)
                download_url = f"{config['api_config']['base_url']}/download/{filename}"
                
                files.append({
                    'filename': filename,
                    'size': file_size,
                    'download_url': download_url
                })
        
        return jsonify({
            'success': True,
            'files': files,
            'count': len(files)
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Erro ao listar arquivos'
        }), 500

@app.route('/download/<filename>', methods=['GET'])
def download_file(filename):
    """Download de um arquivo específico"""
    try:
        filepath = os.path.join(GENERATED_FILES_DIR, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': 'Arquivo não encontrado',
                'message': f'O arquivo {filename} não existe'
            }), 404
        
        return send_file(filepath, as_attachment=True)
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'message': 'Erro ao fazer download do arquivo'
        }), 500

if __name__ == '__main__':
    config = load_config()
    app.run(
        host=config['api_config']['host'],
        port=config['api_config']['port'],
        debug=True
    )