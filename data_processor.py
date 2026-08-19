import os
import sys
import json
import time
import pandas as pd
import threading
import logging
import hashlib
import schedule
import unicodedata
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from processar_objetos import ProcessadorObjetos
import geopandas as gpd
from shapely.geometry import Point

# Inclui dependências vendorizadas (mapbox-vector-tile) se existirem
VENDOR_DIR = Path(__file__).resolve().parent / "scripts" / "vendor"
if VENDOR_DIR.exists():
    sys.path.insert(0, str(VENDOR_DIR))

try:
    import mapbox_vector_tile
    import mercantile
    import geobuf
    import io
    import tempfile
except ImportError:
    mapbox_vector_tile = None
    mercantile = None

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data_processor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('data_processor')

# Constantes
EXCEL_FILE = os.path.join('ARQUIVOS', 'postes_totais.xlsx')
JSON_DIR = os.path.join('data', 'json')
GEOJSON_DIR = os.path.join('data', 'geojson')
PBF_DIR = os.path.join('data', 'pbf')
TILES_DIR = os.path.join('static', 'tiles')
OBJETOS_JSON_DIR = os.path.join('data', 'json', 'objetos')
OBJETOS_GEOJSON_DIR = os.path.join('data', 'geojson', 'objetos')
ARQUIVO_FINAL = os.path.join('data', 'arquivo_final.xlsx')
LOCK_FILE = os.path.join('data', 'processing.lock')
HASH_FILE = os.path.join('data', 'excel_hash.txt')
CHECK_INTERVAL = 60


CAMINHOS_OBJETOS = {
     'posto_transformador': os.path.join('EQUIPAMENTOS', 'transformer.xlsx'),
     'chave_faca': os.path.join('EQUIPAMENTOS', 'switch.xlsx'),
     'chave_fusivel': os.path.join('EQUIPAMENTOS', 'fuse.xlsx'),
     'ra': os.path.join('EQUIPAMENTOS', 'recloser.xlsx')
}


def slug_municipio(nome: str) -> str:
    """Normaliza o nome do munic��pio para uso em caminhos/URLs."""
    texto = str(nome or '').strip().lower()
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(ch for ch in texto if not unicodedata.combining(ch))
    texto = texto.replace('-', ' ')
    return '_'.join(texto.split())

def _resolver_arquivo_municipio(base_dir: str, municipio: str, extensao: str):
    """Resolve o arquivo do município, tolerando variações de acentuação."""
    slug = slug_municipio(municipio)
    caminho_direto = os.path.join(base_dir, f"{slug}.{extensao}")
    if os.path.exists(caminho_direto):
        return caminho_direto
    if not os.path.isdir(base_dir):
        return caminho_direto
    for path in Path(base_dir).glob(f"*.{extensao}"):
        if slug_municipio(path.stem) == slug:
            return str(path)
    return caminho_direto


def gerar_tiles_municipio(registros, municipio_slug, zoom_min: int = 6, zoom_max: int = 16):
    """
    Gera tiles vectoriais (MVT .pbf) a partir dos registros de um munic��pio.
    Salva em static/tiles/<municipio>/<z>/<x>/<y>.pbf.
    """
    if mapbox_vector_tile is None or mercantile is None:
        logger.warning("Depend��ncias para gerar tiles (mapbox-vector-tile/mercantile) n�o encontradas; pulando gera��o.")
        return False

    tiles_output_dir = os.path.join(TILES_DIR, municipio_slug)
    if os.path.exists(tiles_output_dir):
        shutil.rmtree(tiles_output_dir)
    os.makedirs(tiles_output_dir, exist_ok=True)

    tile_features = {}
    for idx, registro in enumerate(registros):
        lat = registro.get('latitude', 0)
        lon = registro.get('longitude', 0)
        if lat is None or lon is None:
            continue
        if lat == 0 and lon == 0:
            continue

        feature_props = {
            'id': str(registro.get('id', '')),
            'status': registro.get('status', ''),
            'municipio': registro.get('municipio', ''),
            'empresa': registro.get('empresa', ''),
            'qtd_empresas': registro.get('qtd_empresas_ocupantes', 0)
        }

        for z in range(zoom_min, zoom_max + 1):
            t = mercantile.tile(lon, lat, z)
            key = (t.z, t.x, t.y)
            tile_features.setdefault(key, []).append({
                'geometry': {
                    'type': 'Point',
                    'coordinates': [lon, lat]
                },
                'properties': feature_props,
                'id': idx
            })

    for (z, x, y), features in tile_features.items():
        bounds = mercantile.bounds(x, y, z)
        try:
            layer = {
                "name": "pontos",
                "features": features
            }
            tile = mapbox_vector_tile.encode(
                layer,
                quantize_bounds=(bounds.west, bounds.south, bounds.east, bounds.north)
            )
            tile_dir = os.path.join(tiles_output_dir, str(z), str(x))
            os.makedirs(tile_dir, exist_ok=True)
            with open(os.path.join(tile_dir, f"{y}.pbf"), 'wb') as f:
                f.write(tile)
        except Exception as e:
            logger.error(f"Erro ao gerar tile z{z}/x{x}/y{y} para {municipio_slug}: {e}")
    logger.info(f"Tiles MVT gerados para {municipio_slug}: {len(tile_features)} arquivos.")
    return True


def extrair_equipamento(geojson: str) -> list:
    """Extrai latitude e longitude de um GeoJSON."""
    try:
        geojson_data = json.loads(geojson)
        longitude, latitude = geojson_data['coordinates']
        return [latitude, longitude]
    except Exception as e:
        logger.error(f"Erro ao extrair coordenadas do GeoJSON: {e}")
        return [0, 0]

def carregar_dados() -> pd.DataFrame:
    """
    Carrega os dados dos postes a partir do arquivo Excel com empresas ocupantes.
    """
    try:
        if os.path.exists(EXCEL_FILE):
            df_postes = pd.read_excel(EXCEL_FILE)
            logger.info(f"Arquivo Excel '{EXCEL_FILE}' carregado com sucesso.")
        else:
            logger.error(f"Arquivo '{EXCEL_FILE}' não encontrado. Execute primeiro o script processar_atividades.py")
            return pd.DataFrame()
            
        return df_postes
    except Exception as e:
        logger.error(f"Erro ao carregar dados: {e}")
        return pd.DataFrame()

def determinar_status(row):
    """Determina o status de um poste com base nas regras do projeto."""
    try:
        qtd_empresas_ocupantes = row.get('qtd_empresas_ocupantes', 0)
        atividade = row.get('ATIVIDADE', '')
        propriedade = row.get('Propriedade', '')
        
        # Simplificação da lógica de status do projeto original
        if isinstance(atividade, str) and any(ativ.strip().startswith('INS') for ativ in atividade.split(',')):
            return 'infotec'
        elif propriedade == "Particular":
            return 'particular'
        elif qtd_empresas_ocupantes <= 4:
            return 'disponivel'
        elif qtd_empresas_ocupantes == 5:
            return 'possivel_disponivel'
        else:
            return 'indisponivel'
    except Exception as e:
        logger.error(f"Erro ao determinar status: {e}")
        return 'indisponivel'

def extrair_coordenadas(row):
    """Extrai as coordenadas de um registro."""
    try:
        lat, lon = row.get('LATITUDE', 0), row.get('LONGITUDE', 0)
        if (lat == 0 and lon == 0) and 'localizacao' in row:
            lat, lon = extrair_equipamento(row['localizacao'])
        return lat, lon
    except Exception as e:
        logger.error(f"Erro ao extrair coordenadas: {e}")
        return 0, 0

def processar_empresas_ocupantes(empresas_str):
    """Processa a string de empresas ocupantes e retorna lista única e contagem."""
    try:
        if pd.isna(empresas_str) or empresas_str == '' or empresas_str == 'nan':
            return [], 0
        
        # Separa as empresas por vírgula e remove espaços extras
        empresas_lista = [empresa.strip() for empresa in str(empresas_str).split(',') if empresa.strip()]
        
        # Remove duplicatas mantendo a ordem
        empresas_unicas = []
        for empresa in empresas_lista:
            if empresa not in empresas_unicas:
                empresas_unicas.append(empresa)
        
        return empresas_unicas, len(empresas_unicas)
    except Exception as e:
        logger.error(f"Erro ao processar empresas ocupantes: {e}")
        return [], 0

def processar_objetos_mapa():
    """
    Processa os objetos do mapa (posto transformador, chave faca, chave fusível, RA)
    e retorna os dados organizados por município.
    """
    try:
        processador = ProcessadorObjetos()
        
        # Verifica se existem arquivos de objetos para processar
        arquivos_existentes = {}
        for tipo, caminho in CAMINHOS_OBJETOS.items():
            if caminho and os.path.exists(caminho):
                arquivos_existentes[tipo] = caminho
        
        if not arquivos_existentes:
            logger.info("Nenhum arquivo de objetos encontrado para processar.")
            return {}
        
        # Processa os objetos
        logger.info(f"Processando objetos: {list(arquivos_existentes.keys())}")
        processador.processar_todos_objetos(arquivos_existentes)

        # Salva JSON e GeoJSON organizados por município
        try:
            processador.salvar_json_por_municipio(OBJETOS_JSON_DIR)
            processador.salvar_geojson_por_municipio(OBJETOS_GEOJSON_DIR)
        except Exception as e:
            logger.error(f"Erro ao salvar arquivos de objetos: {e}")

        objetos_por_municipio = processador._organizar_por_municipio()
        
        logger.info(f"Objetos processados para {len(objetos_por_municipio)} municípios")
        return objetos_por_municipio
        
    except Exception as e:
        logger.error(f"Erro ao processar objetos do mapa: {e}")
        return {}

def obter_objetos_municipio(municipio):
    """
    Retorna os objetos de um município específico.
    """
    try:
        # Normaliza o nome do município para o nome do arquivo
        nome_arquivo = slug_municipio(municipio)
        caminho_arquivo = os.path.join(OBJETOS_JSON_DIR, f"{nome_arquivo}_objetos.json")
        if not os.path.exists(caminho_arquivo) and os.path.isdir(OBJETOS_JSON_DIR):
            for path in Path(OBJETOS_JSON_DIR).glob("*_objetos.json"):
                stem = path.stem[:-len("_objetos")]
                if slug_municipio(stem) == nome_arquivo:
                    caminho_arquivo = str(path)
                    break
        
        if os.path.exists(caminho_arquivo):
            with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        # Retorna estrutura vazia se não existir arquivo
        return {
            'posto_transformador': [],
            'chave_faca': [],
            'chave_fusivel': [],
            'ra': []
        }
    except Exception as e:
        logger.error(f"Erro ao obter objetos do município {municipio}: {e}")
        return {
            'posto_transformador': [],
            'chave_faca': [],
            'chave_fusivel': [],
            'ra': []
        }

def criar_geodataframe(registros):
    """
    Cria um GeoDataFrame a partir de uma lista de registros.
    """
    features = []
    
    for registro in registros:
        try:
            point = Point(registro['longitude'], registro['latitude'])
            
            # Cria uma cópia do registro sem as coordenadas
            properties = registro.copy()
            properties.pop('longitude', None)
            properties.pop('latitude', None)
            
            features.append({
                'type': 'Feature',
                'geometry': point.__geo_interface__,
                'properties': properties
            })
        except Exception as e:
            logger.error(f"Erro ao criar feature para registro {registro.get('id', 'desconhecido')}: {e}")
    
    if not features:
        return None
        
    # Cria um GeoDataFrame a partir das features
    return gpd.GeoDataFrame.from_features(features)

def salvar_geojson(gdf, caminho_arquivo):
    """
    Salva um GeoDataFrame como arquivo GeoJSON.
    """
    try:
        gdf.to_file(caminho_arquivo, driver='GeoJSON', encoding='utf-8')
        logger.info(f"Arquivo GeoJSON salvo em {caminho_arquivo}")
        return True
    except Exception as e:
        logger.error(f"Erro ao salvar GeoJSON em {caminho_arquivo}: {e}")
        return False

def processar_dados():
    """
    Processa os dados do Excel e gera apenas arquivos GeoJSON por munic?pio.
    """
    # Cria um arquivo de lock para indicar que o processamento est? em andamento
    with open(LOCK_FILE, 'w') as f:
        f.write(str(datetime.now()))

    try:
        # Garante as pastas de JSON e GeoJSON
        os.makedirs(JSON_DIR, exist_ok=True)
        os.makedirs(GEOJSON_DIR, exist_ok=True)

        # Carrega os dados dos postes
        df = carregar_dados()
        if df.empty:
            logger.error("N?o foi poss?vel carregar os dados.")
            return False

        # Processa os dados e cria um dicion?rio com os dados por munic?pio
        municipios = {}

        for _, row in df.iterrows():
            municipio = row.get('MUNICÍPIO', 'Desconhecido')
            if pd.isna(municipio) or municipio == '':
                municipio = 'Desconhecido'

            if municipio not in municipios:
                municipios[municipio] = []

            status = determinar_status(row)
            lat, lon = extrair_coordenadas(row)
            empresas_ocupantes, qtd_empresas = processar_empresas_ocupantes(row.get('EMPRESAS_OCUPANTES_STR', ''))

            registro = {
                'id': str(row.get('Id', '')),
                'latitude': lat,
                'longitude': lon,
                'status': status,
                'municipio': municipio,
                'empresa': '' if pd.isna(row.get('Proprietário', '')) else str(row.get('Proprietário', '')).strip(),
                'ocupantes': row.get('OCUPANTES', ''),
                'empresas_ocupantes': ', '.join(empresas_ocupantes) if empresas_ocupantes else '',
                'qtd_empresas_ocupantes': qtd_empresas,
                'atividade': str(row.get('ATIVIDADE', ''))
            }

            municipios[municipio].append(registro)

        municipios_gerados = []

        # Salva JSON por município (fonte primária de dados)
        lista_municipios = []
        for municipio, registros in municipios.items():
            nome_arquivo = slug_municipio(municipio)
            if not nome_arquivo:
                continue

            # Salva JSON com todos os registros (sem perda de dados)
            caminho_json = os.path.join(JSON_DIR, f"{nome_arquivo}.json")
            try:
                with open(caminho_json, 'w', encoding='utf-8') as f:
                    json.dump(registros, f, ensure_ascii=False)
                lista_municipios.append(municipio)
                logger.info(f"JSON salvo: {caminho_json} ({len(registros)} registros)")
            except Exception as e:
                logger.error(f"Erro ao salvar JSON {caminho_json}: {e}")

        # Salva lista de municípios
        try:
            caminho_municipios = os.path.join(JSON_DIR, 'municipios.json')
            with open(caminho_municipios, 'w', encoding='utf-8') as f:
                json.dump(sorted(lista_municipios), f, ensure_ascii=False)
            logger.info(f"Lista de municípios salva: {len(lista_municipios)} municípios")
        except Exception as e:
            logger.error(f"Erro ao salvar lista de municípios: {e}")

        # Acumulo global para gerar GeoJSON (usado pelo mapa)
        features_all = []

        for municipio, registros in municipios.items():
            nome_arquivo = slug_municipio(municipio)
            if not nome_arquivo:
                continue

            gdf = criar_geodataframe(registros)
            if gdf is not None:
                caminho_geojson = os.path.join(GEOJSON_DIR, f"{nome_arquivo}.geojson")
                if salvar_geojson(gdf, caminho_geojson):
                    municipios_gerados.append(municipio)
                    for feat in gdf.__geo_interface__['features']:
                        props = feat.get('properties', {}) or {}
                        if not props.get('municipio'):
                            props['municipio'] = municipio
                        feat['properties'] = props
                        features_all.append(feat)

        # Gera o GeoJSON agregado (all.geojson)
        if features_all:
            caminho_all = os.path.join(GEOJSON_DIR, "all.geojson")
            try:
                with open(caminho_all, 'w', encoding='utf-8') as f:
                    json.dump({
                        "type": "FeatureCollection",
                        "features": features_all
                    }, f, ensure_ascii=False)
                logger.info(f"GeoJSON agregado salvo em {caminho_all} com {len(features_all)} features.")
            except Exception as e:
                logger.error(f"Erro ao salvar GeoJSON agregado: {e}")

        # Processa e gera arquivos dos demais objetos do mapa
        try:
            processar_objetos_mapa()
        except Exception as e:
            logger.error(f"Erro ao processar objetos do mapa: {e}")

        logger.info("Processamento conclu?do com GeoJSON gerados para: %s", ", ".join(municipios_gerados) if municipios_gerados else "nenhum munic?pio")

        return True
    except Exception as e:
        logger.error(f"Erro ao processar dados: {e}")
        return False
    finally:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)


def atualizar_dados_background():

    """
    Atualiza os dados em segundo plano, sem interromper o sistema.
    """
    logger.info("Iniciando atualização de dados em segundo plano...")
    
    # Verifica se já existe um processamento em andamento
    if os.path.exists(LOCK_FILE):
        logger.warning("Já existe um processamento em andamento. Pulando atualização.")
        return False
    
    # Inicia o processamento em uma thread separada
    thread = threading.Thread(target=processar_dados)
    thread.daemon = True
    thread.start()
    
    logger.info("Atualização de dados iniciada em segundo plano.")
    return True

def verificar_processamento():
    """
    Verifica se há um processamento em andamento.
    """
    return os.path.exists(LOCK_FILE)

def obter_municipios():
    """
    Retorna a lista de municípios disponíveis (prioriza JSON).
    """
    try:
        # Prioriza o arquivo JSON de municípios
        caminho_arquivo = os.path.join(JSON_DIR, 'municipios.json')
        if os.path.exists(caminho_arquivo):
            with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                return json.load(f)

        # Fallback: lista a partir dos arquivos JSON individuais
        municipios = []
        if os.path.exists(JSON_DIR):
            for json_file in Path(JSON_DIR).glob("*.json"):
                if json_file.name in ('municipios.json', 'meta.json'):
                    continue
                try:
                    with open(json_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    if not isinstance(data, list):
                        # Pula arquivos que não são listas de pontos (ex.: meta)
                        continue
                    if data and len(data) > 0 and isinstance(data[0], dict):
                        nome = data[0].get('municipio') or data[0].get('MUNICÍPIO') or data[0].get('MUNICIPIO') or ''
                        if nome:
                            municipios.append(nome)
                            continue
                except Exception as e:
                    logger.warning(f"Falha ao ler {json_file.name}: {e}")
                    continue
                municipios.append(json_file.stem.replace('_', ' ').upper())

        if municipios:
            return sorted(set(municipios))

        # Fallback final: GeoJSON
        if os.path.exists(GEOJSON_DIR):
            for geojson_file in Path(GEOJSON_DIR).glob("*.geojson"):
                if geojson_file.name.lower() == 'all.geojson':
                    continue
                nome_municipio = geojson_file.stem.replace('_', ' ').upper()
                municipios.append(nome_municipio)
            if municipios:
                return sorted(set(municipios))

        return []
    except Exception as e:
        logger.error(f'Erro ao obter lista de municípios: {e}')
        return []


def obter_dados_municipio(municipio):
    """
    Retorna os dados de um município específico (prioriza JSON).
    """
    try:
        # Prioriza JSON (dados completos, sem perda na conversão GeoDataFrame)
        caminho_json = _resolver_arquivo_municipio(JSON_DIR, municipio, "json")
        if os.path.exists(caminho_json):
            with open(caminho_json, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, list):
                return []
            return [item for item in data if isinstance(item, dict)]

        # Fallback: GeoJSON
        caminho_geojson = _resolver_arquivo_municipio(GEOJSON_DIR, municipio, "geojson")
        if os.path.exists(caminho_geojson):
            with open(caminho_geojson, 'r', encoding='utf-8') as f:
                data = json.load(f)

            registros = []
            for feature in data.get('features', []):
                geometry = feature.get('geometry') or {}
                coords = geometry.get('coordinates') or [0, 0]
                lon, lat = (coords + [0, 0])[:2]
                props = feature.get('properties', {})
                registros.append({
                    'id': str(props.get('id', '')),
                    'latitude': lat,
                    'longitude': lon,
                    'status': props.get('status', ''),
                    'municipio': props.get('municipio', municipio),
                    'empresa': props.get('empresa', ''),
                    'ocupantes': props.get('ocupantes', ''),
                    'empresas_ocupantes': props.get('empresas_ocupantes', ''),
                    'qtd_empresas_ocupantes': props.get('qtd_empresas_ocupantes', props.get('qtd_empresas', 0)),
                    'atividade': props.get('atividade', '')
                })
            return registros

        return []
    except Exception as e:
        logger.error(f"Erro ao obter dados do município {municipio}: {e}")
        return []


def calcular_hash_arquivo(caminho_arquivo):
    """
    Calcula o hash MD5 de um arquivo para verificar mudanças.
    """
    try:
        if not os.path.exists(caminho_arquivo):
            return None
            
        hasher = hashlib.md5()
        with open(caminho_arquivo, 'rb') as arquivo:
            buf = arquivo.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = arquivo.read(65536)
        return hasher.hexdigest()
    except Exception as e:
        logger.error(f"Erro ao calcular hash do arquivo {caminho_arquivo}: {e}")
        return None

def salvar_hash_atual():
    """
    Salva o hash atual do arquivo Excel.
    """
    try:
        hash_atual = calcular_hash_arquivo(EXCEL_FILE)
        if hash_atual:
            os.makedirs(os.path.dirname(HASH_FILE), exist_ok=True)
            with open(HASH_FILE, 'w') as f:
                f.write(hash_atual)
            logger.info(f"Hash do arquivo Excel salvo: {hash_atual}")
            return True
        return False
    except Exception as e:
        logger.error(f"Erro ao salvar hash do arquivo: {e}")
        return False

def verificar_mudancas_arquivo():
    """
    Verifica se o arquivo Excel foi modificado comparando o hash atual com o hash salvo.
    """
    try:
        # Se o arquivo de hash não existir, cria-o e retorna True (primeira execução)
        if not os.path.exists(HASH_FILE):
            return salvar_hash_atual() or True
        
        # Lê o hash salvo
        with open(HASH_FILE, 'r') as f:
            hash_salvo = f.read().strip()
        
        # Calcula o hash atual
        hash_atual = calcular_hash_arquivo(EXCEL_FILE)
        
        # Compara os hashes
        if hash_atual and hash_atual != hash_salvo:
            logger.info(f"Mudanças detectadas no arquivo Excel. Hash anterior: {hash_salvo}, Hash atual: {hash_atual}")
            return True
        
        return False
    except Exception as e:
        logger.error(f"Erro ao verificar mudanças no arquivo: {e}")
        return False

class ExcelFileHandler(FileSystemEventHandler):
    """
    Manipulador de eventos para monitorar mudanças no arquivo Excel.
    """
    def __init__(self):
        self.last_modified = time.time()
    
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith(EXCEL_FILE):
            # Evita processamentos duplicados (alguns sistemas de arquivos disparam múltiplos eventos)
            current_time = time.time()
            if current_time - self.last_modified > 5:  # Ignora eventos em menos de 5 segundos
                self.last_modified = current_time
                logger.info(f"Mudança detectada no arquivo {EXCEL_FILE}")
                
                # Verifica se realmente houve mudança no conteúdo (usando hash)
                if verificar_mudancas_arquivo():
                    logger.info("Conteúdo do arquivo Excel foi modificado. Iniciando atualização automática...")
                    atualizar_dados_background()
                    # Atualiza o hash após o processamento
                    salvar_hash_atual()

def iniciar_monitoramento_arquivo():
    """
    Inicia o monitoramento do arquivo Excel usando watchdog.
    """
    try:
        path = os.path.dirname(os.path.abspath(EXCEL_FILE)) or '.'
        event_handler = ExcelFileHandler()
        observer = Observer()
        observer.schedule(event_handler, path, recursive=False)
        observer.start()
        logger.info(f"Monitoramento do arquivo {EXCEL_FILE} iniciado.")
        return observer
    except Exception as e:
        logger.error(f"Erro ao iniciar monitoramento do arquivo: {e}")
        return None

def verificar_periodicamente():
    """
    Verifica periodicamente se houve mudanças no arquivo Excel.
    """
    logger.info("Verificando mudanças no arquivo Excel...")
    if verificar_mudancas_arquivo():
        logger.info("Mudanças detectadas. Iniciando atualização automática...")
        atualizar_dados_background()
        # Atualiza o hash após o processamento
        salvar_hash_atual()

def iniciar_verificacao_periodica():
    """
    Inicia a verificação periódica de mudanças no arquivo Excel.
    """
    schedule.every(CHECK_INTERVAL).seconds.do(verificar_periodicamente)
    
    # Inicia a thread para executar o agendador
    def run_scheduler():
        while True:
            schedule.run_pending()
            time.sleep(1)
    
    scheduler_thread = threading.Thread(target=run_scheduler)
    scheduler_thread.daemon = True
    scheduler_thread.start()
    logger.info(f"Verificação periódica iniciada a cada {CHECK_INTERVAL} segundos.")

# Executa o processamento inicial se este arquivo for executado diretamente
if __name__ == "__main__":
    logger.info("Iniciando processamento inicial de dados...")
    if processar_dados():
        logger.info("Processamento inicial concluído com sucesso.")
    else:
        logger.error("Falha no processamento inicial.")
    
    # Inicia o monitoramento do arquivo Excel
    observer = iniciar_monitoramento_arquivo()
    
    # Inicia a verificação periódica
    iniciar_verificacao_periodica()
    
    try:
        # Mantém o programa em execução
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        if observer:
            observer.stop()
        logger.info("Monitoramento encerrado.")
    
    if observer:
        observer.join()


