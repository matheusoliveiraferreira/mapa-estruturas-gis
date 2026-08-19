import os
import json
import base64
import uuid
import math
import tempfile
import pandas as pd
import folium
import sqlite3
import hashlib
import time
import threading
import unicodedata
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory, after_this_request, send_file, abort
from folium.plugins import Geocoder, MeasureControl, TagFilterButton
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

# Importa o processador de dados
import data_processor

# ------------------------- CONFIGURAÇÕES DA APLICAÇÃO -------------------------

app = Flask(__name__)
app.secret_key = os.environ.get('MAPA_SECRET_KEY') or os.urandom(32)

# Diretórios e arquivos de dados
EXCEL_FILE = os.path.join('ARQUIVOS', 'postes_totais_atualizado.xlsx')
JSON_DIR = os.path.join('data', 'json')
TILES_DIR = os.path.join('static', 'tiles')
API_CONFIG_PATH = 'api_config.json'

def load_api_base_url():
    """Retorna a URL base da API de exportação."""
    default_base = 'http://localhost:5046'
    if os.path.exists(API_CONFIG_PATH):
        try:
            with open(API_CONFIG_PATH, encoding='utf-8') as cfg:
                config = json.load(cfg)
                return config.get('api_config', {}).get('base_url', default_base)
        except Exception:
            pass
    return default_base

API_BASE_URL = load_api_base_url()

# Cores padrão dos status (usadas em mapas, popups e legendas)
STATUS_COLORS = {
    'disponivel': 'darkgreen',
    'possivel_disponivel': 'darkgoldenrod',
    'indisponivel': 'darkred',
    'particular': 'purple'
}

# Flags para controlar processamento/monitoramento no start
PROCESS_DATA_ON_START = os.getenv('PROCESS_DATA_ON_START', '0') == '1'
MONITOR_DATA_ON_START = os.getenv('MONITOR_DATA_ON_START', '0') == '1'

# ----------------------- CACHE DE MÉTRICAS -----------------------
METRICAS_JSON_DIR = os.path.join('data', 'metricas')
_metricas_cache = {}          # cache_key -> resultado
_metricas_cache_ts = {}       # cache_key -> timestamp
METRICAS_CACHE_TTL = 3600     # 1 hora

def _metricas_cache_invalidar():
    """Invalida todo o cache de métricas (chamar após atualização de dados)."""
    _metricas_cache.clear()
    _metricas_cache_ts.clear()

# ----------------------- CACHE DB DE PONTOS -----------------------
PONTOS_CACHE_DB = os.path.join('database', 'pontos_cache.db')
PROJETOS_DB = os.path.join('database', 'projetos.db')
_pontos_cache_lock = threading.Lock()

def _get_pontos_cache_conn():
    conn = sqlite3.connect(PONTOS_CACHE_DB, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def _init_pontos_cache_db():
    """Cria a tabela de cache de pontos se não existir."""
    os.makedirs('database', exist_ok=True)
    conn = _get_pontos_cache_conn()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS pontos (
            id TEXT PRIMARY KEY,
            latitude REAL,
            longitude REAL,
            status TEXT,
            municipio TEXT,
            empresa TEXT,
            ocupantes TEXT,
            empresas_ocupantes TEXT,
            qtd_empresas_ocupantes INTEGER DEFAULT 0,
            atividade TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_pontos_municipio ON pontos(municipio);
        CREATE INDEX IF NOT EXISTS idx_pontos_empresa ON pontos(empresa);
        CREATE TABLE IF NOT EXISTS cache_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    ''')
    conn.commit()
    conn.close()

def _get_data_hash():
    """Calcula um hash rápido com base nos arquivos JSON (primário) ou GeoJSON (fallback)."""
    parts = []
    # Prioriza arquivos JSON
    json_dir = os.path.join('data', 'json')
    if os.path.isdir(json_dir):
        for fname in sorted(os.listdir(json_dir)):
            fpath = os.path.join(json_dir, fname)
            if os.path.isdir(fpath) or not fname.endswith('.json') or fname == 'municipios.json':
                continue
            stat = os.stat(fpath)
            parts.append(f"json/{fname}:{stat.st_size}:{stat.st_mtime}")
    # Também inclui GeoJSON para detectar mudanças
    geojson_dir = os.path.join('data', 'geojson')
    if os.path.isdir(geojson_dir):
        for fname in sorted(os.listdir(geojson_dir)):
            fpath = os.path.join(geojson_dir, fname)
            if os.path.isdir(fpath) or not fname.endswith('.geojson') or fname == 'all.geojson':
                continue
            stat = os.stat(fpath)
            parts.append(f"geojson/{fname}:{stat.st_size}:{stat.st_mtime}")
    if not parts:
        return ''
    return hashlib.md5('|'.join(parts).encode()).hexdigest()

def _pontos_cache_needs_refresh():
    """Verifica se o cache de pontos precisa ser atualizado."""
    conn = _get_pontos_cache_conn()
    row = conn.execute("SELECT value FROM cache_meta WHERE key='geojson_hash'").fetchone()
    conn.close()
    stored_hash = row['value'] if row else ''
    current_hash = _get_data_hash()
    return stored_hash != current_hash

def _popular_pontos_cache():
    """Popula o cache de pontos a partir dos arquivos GeoJSON."""
    conn = _get_pontos_cache_conn()
    conn.execute("DELETE FROM pontos")
    municipios = data_processor.obter_municipios()
    for mun in municipios:
        dados = data_processor.obter_dados_municipio(mun)
        for p in dados:
            emp_oc = p.get('empresas_ocupantes', '')
            if isinstance(emp_oc, list):
                emp_oc = ', '.join(emp_oc)
            conn.execute('''
                INSERT OR REPLACE INTO pontos
                (id, latitude, longitude, status, municipio, empresa, ocupantes,
                 empresas_ocupantes, qtd_empresas_ocupantes, atividade)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            ''', (
                str(p.get('id', '')),
                p.get('latitude', 0),
                p.get('longitude', 0),
                p.get('status', ''),
                p.get('municipio', ''),
                p.get('empresa', ''),
                str(p.get('ocupantes', '')),
                emp_oc,
                int(p.get('qtd_empresas_ocupantes', 0) or 0),
                str(p.get('atividade', ''))
            ))
    current_hash = _get_data_hash()
    conn.execute("INSERT OR REPLACE INTO cache_meta (key, value) VALUES ('geojson_hash', ?)", (current_hash,))
    conn.commit()
    conn.close()
    _metricas_cache_invalidar()
    # Pre-generate metrics JSON files
    try:
        _gerar_metricas_json()
    except Exception as e:
        print(f'Erro ao gerar métricas JSON: {e}')

def _ensure_pontos_cache():
    """Garante que o cache de pontos está atualizado."""
    if _pontos_cache_needs_refresh():
        if _pontos_cache_lock.acquire(blocking=False):
            try:
                if _pontos_cache_needs_refresh():
                    _popular_pontos_cache()
            finally:
                _pontos_cache_lock.release()

def _obter_pontos_do_cache(municipio='', empresa=''):
    """Obtém pontos do cache DB, opcionalmente filtrados."""
    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    query = "SELECT * FROM pontos WHERE 1=1"
    params = []
    if municipio:
        query += " AND municipio = ?"
        params.append(municipio)
    if empresa:
        query += " AND UPPER(empresa) = UPPER(?)"
        params.append(empresa)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def _obter_municipios_do_cache():
    """Retorna lista de municípios distintos do cache."""
    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    rows = conn.execute("SELECT DISTINCT municipio FROM pontos ORDER BY municipio").fetchall()
    conn.close()
    return [r['municipio'] for r in rows]

def _obter_empresas_do_cache():
    """Retorna lista de empresas distintas do cache."""
    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    rows = conn.execute("SELECT DISTINCT empresa FROM pontos WHERE empresa != '' ORDER BY empresa").fetchall()
    conn.close()
    return [r['empresa'] for r in rows]

def _listar_empresas_ocupantes(valor):
    """Normaliza o campo de ocupantes, armazenado como lista ou texto separado por vírgulas."""
    if isinstance(valor, list):
        itens = valor
    else:
        itens = str(valor or '').split(',')
    return [str(item).strip() for item in itens if str(item).strip()]

def _obter_empresas_ocupantes_do_cache():
    """Retorna as empresas que efetivamente ocupam ao menos um poste."""
    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    rows = conn.execute(
        "SELECT DISTINCT empresas_ocupantes FROM pontos WHERE empresas_ocupantes != ''"
    ).fetchall()
    conn.close()
    empresas = {
        empresa
        for row in rows
        for empresa in _listar_empresas_ocupantes(row['empresas_ocupantes'])
    }
    return sorted(empresas, key=str.casefold)

# ----------------------- DB DE PROJETOS -----------------------

def _get_projetos_conn():
    conn = sqlite3.connect(PROJETOS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def _init_projetos_db():
    """Cria as tabelas do banco de dados de projetos."""
    os.makedirs('database', exist_ok=True)
    conn = _get_projetos_conn()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS redes_telecom (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plaqueta TEXT NOT NULL,
            atividade TEXT NOT NULL,
            user_id INTEGER,
            num_pontos INTEGER DEFAULT 0,
            filename TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS redes_telecom_pontos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rede_id INTEGER NOT NULL,
            ponto_id TEXT,
            latitude REAL,
            longitude REAL,
            ordem INTEGER DEFAULT 0,
            FOREIGN KEY (rede_id) REFERENCES redes_telecom(id)
        );
        CREATE TABLE IF NOT EXISTS projetos_mapa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL,
            descricao TEXT,
            user_id INTEGER,
            dados TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conn.commit()
    conn.close()

SCRIPTS_DIR = os.path.join('ARQUIVOS', 'scripts_gisd')
os.makedirs(SCRIPTS_DIR, exist_ok=True)

def slug_municipio(nome: str) -> str:
    """Normaliza o nome do município para caminhos/URLs."""
    texto = corrigir_texto_mojibake(nome).strip().lower()
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join(ch for ch in texto if not unicodedata.combining(ch))
    texto = texto.replace('-', ' ')
    return '_'.join(texto.split())

def corrigir_texto_mojibake(valor):
    """
    Corrige textos com codificação corrompida comum (ex.: AVARÃ‰ -> AVARÉ).
    """
    if valor is None:
        return ''
    s = str(valor)
    for _ in range(4):
        if not any(token in s for token in ('Ã', 'Â', 'â', '\ufffd', '€', '™', 'œ', 'Ÿ')):
            break
        mudou = False
        for origem in ('latin-1', 'cp1252'):
            try:
                corrigido = s.encode(origem).decode('utf-8')
            except UnicodeError:
                continue
            if corrigido != s:
                s = corrigido
                mudou = True
                break
        if not mudou:
            break
    return s

def resolver_geojson_por_slug(base_dir: str, municipio_slug: str, sufixo: str = "") -> str:
    """
    Resolve o caminho do arquivo GeoJSON de município tolerando acentuação.
    """
    esperado = os.path.join(base_dir, f"{municipio_slug}{sufixo}.geojson")
    if os.path.exists(esperado):
        return esperado
    if not os.path.isdir(base_dir):
        return esperado

    alvo_norm = slug_municipio(municipio_slug)
    for fname in os.listdir(base_dir):
        if not fname.lower().endswith(".geojson"):
            continue
        stem = os.path.splitext(fname)[0]
        if sufixo and stem.endswith(sufixo):
            stem = stem[: -len(sufixo)]
        if slug_municipio(stem) == alvo_norm:
            return os.path.join(base_dir, fname)
    return esperado

# ------------------------- FUNÇÕES DE BANCO DE DADOS -------------------------

def get_db_connection():
    """Cria uma conexão com o banco de dados SQLite."""
    conn = sqlite3.connect('database/mapa_login.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Inicializa o banco de dados com as tabelas necessárias."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tabela de usuários
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL
    )
    ''')
    
    # Tabela de mapeamento de IDs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS id_mapping (
        original_id TEXT PRIMARY KEY,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        status TEXT NOT NULL,
        municipio TEXT NOT NULL,
        empresa TEXT NOT NULL
    )
    ''')
    
    # Tabela de logs de atividades dos usuários
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS user_activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        activity_type TEXT NOT NULL,
        description TEXT NOT NULL,
        details TEXT,
        ip_address TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    
    # Tabela de estatísticas de acesso
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS access_stats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        page TEXT NOT NULL,
        user_id INTEGER,
        ip_address TEXT,
        user_agent TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    
    # Tabela de mapas gerados
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS generated_maps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        municipio TEXT,
        empresa TEXT,
        num_points INTEGER,
        selected_points INTEGER,
        filename TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
    ''')
    
    # Verifica se já existe um usuário admin
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    admin = cursor.fetchone()
    
    if not admin:
        # Cria usuário admin padrão
        initial_password = os.environ.get('MAPA_ADMIN_PASSWORD', 'admin123')
        hashed_password = generate_password_hash(initial_password)
        cursor.execute(
            "INSERT INTO users (username, password, name, role) VALUES (?, ?, ?, ?)",
            ('admin', hashed_password, 'Administrador', 'admin')
        )
    
    conn.commit()
    conn.close()

# Inicializa o banco de dados ao iniciar a aplicação
init_db()
_init_pontos_cache_db()
_init_projetos_db()

# ------------------------- FUNÇÕES DE MANIPULAÇÃO DE DADOS -------------------------

def log_user_activity(user_id, activity_type, description, details=None, ip_address=None):
    """
    Registra uma atividade do usuário no banco de dados.
    
    Args:
        user_id (int): ID do usuário que realizou a atividade
        activity_type (str): Tipo de atividade (login, logout, map_view, export, etc.)
        description (str): Descrição curta da atividade
        details (str, optional): Detalhes adicionais da atividade em formato JSON
        ip_address (str, optional): Endereço IP do usuário
    """
    try:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO user_activities (user_id, activity_type, description, details, ip_address) VALUES (?, ?, ?, ?, ?)",
            (user_id, activity_type, description, details, ip_address)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Erro ao registrar atividade do usuário: {e}")

def log_page_access(page, user_id=None, ip_address=None, user_agent=None):
    """
    Registra um acesso a uma página no banco de dados.
    
    Args:
        page (str): Página acessada
        user_id (int, optional): ID do usuário que acessou a página
        ip_address (str, optional): Endereço IP do usuário
        user_agent (str, optional): User-Agent do navegador do usuário
    """
    try:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO access_stats (page, user_id, ip_address, user_agent) VALUES (?, ?, ?, ?)",
            (page, user_id, ip_address, user_agent)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Erro ao registrar acesso à página: {e}")

def log_map_generation(user_id, municipio=None, empresa=None, num_points=0, selected_points=0, filename=None, atividade=None):
    """
    Registra a geração de um mapa no banco de dados.
    
    Args:
        user_id (int): ID do usuário que gerou o mapa
        municipio (str, optional): Município selecionado
        empresa (str, optional): Empresa selecionada
        num_points (int, optional): Número total de pontos no mapa
        selected_points (int, optional): Número de pontos selecionados
        filename (str, optional): Nome do arquivo do mapa gerado
        atividade (str, optional): Número da atividade
    """
    try:
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO generated_maps (user_id, municipio, empresa, num_points, selected_points, filename, atividade) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, municipio, empresa, num_points, selected_points, filename, atividade)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Erro ao registrar geração de mapa: {e}")


def extrair_equipamento(geojson: str) -> list:
    """Extrai latitude e longitude de um GeoJSON."""
    geojson_data = json.loads(geojson)
    longitude, latitude = geojson_data['coordinates']
    return [latitude, longitude]

def carregar_dados() -> pd.DataFrame:
    """
    Carrega os dados dos postes a partir do arquivo Excel.
    """
    if os.path.exists(EXCEL_FILE):
        df_postes = pd.read_excel(EXCEL_FILE)
        print(f"Arquivo Excel '{EXCEL_FILE}' carregado com sucesso.")
    else:
        # Carrega arquivos de origem do projeto original
        df_santa = pd.read_excel('SANTA.xlsx')
        df_pira = pd.read_excel('PIRA.xlsx')
        df_grupo_pira = pd.read_excel('grupo_economico_pira.xlsx')
        df_grupo_santa = pd.read_excel('grupo_economico_santa_cruz.xlsx')
        
        # Processamento similar ao projeto original
        # ...
        
        # Simplificado para este exemplo
        df_postes = pd.concat([df_santa, df_pira], ignore_index=True)
        
    return df_postes

def mapear_ids():
    """
    Mapeia os IDs originais dos postes e salva no banco de dados.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verifica se já existem mapeamentos
    cursor.execute("SELECT COUNT(*) FROM id_mapping")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Se não existem mapeamentos, carrega os dados e cria
        df_postes = carregar_dados()
        
        for _, row in df_postes.iterrows():
            # Determina o status com base nas regras do projeto original
            quantidade_atividades = row.get('QUANTIDADE DE ATIVIDADES', 0)
            identificador = row.get('Id', '')
            atividade = row.get('ATIVIDADE', '')
            propriedade = row.get('Propriedade', '')
            
            # Simplificação da lógica de status do projeto original
            if isinstance(atividade, str) and any(ativ.strip().startswith('INS') for ativ in atividade.split(',')):
                status = 'infotec'
            elif propriedade == "Particular":
                status = 'particular'
            elif quantidade_atividades <= 3:
                status = 'disponivel'
            elif quantidade_atividades == 4:
                status = 'possivel_disponivel'
            else:
                status = 'indisponivel'
            
            # Extrai coordenadas
            try:
                lat, lon = row.get('LATITUDE', 0), row.get('LONGITUDE', 0)
                if lat == 0 and lon == 0 and 'localizacao' in row:
                    lat, lon = extrair_equipamento(row['localizacao'])
            except:
                lat, lon = 0, 0
            
            # Insere no banco de dados usando o ID original como identificador
            cursor.execute(
                "INSERT INTO id_mapping (original_id, latitude, longitude, status, municipio, empresa) VALUES (?, ?, ?, ?, ?, ?)",
                (str(identificador), lat, lon, status, row.get('MUNICÍPIO', ''), row.get('EMPRESA', ''))
            )
    
    conn.commit()
    conn.close()

# Tenta mapear os IDs ao iniciar a aplicação
try:
    mapear_ids()
except Exception as e:
    print(f"Erro ao mapear IDs: {e}")

# ------------------------- DECORADORES -------------------------

def login_required(f):
    """Decorador para verificar se o usuário está logado."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Faça login para continuar.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorador para verificar se o usuário é administrador."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Acesso restrito a administradores.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ------------------------- ROTAS DA APLICAÇÃO -------------------------

@app.route('/get_municipios_por_empresa', methods=['POST'])
@login_required
def get_municipios_por_empresa():
    """
    Retorna os municípios disponíveis para uma empresa específica.
    """
    payload = request.get_json(silent=True) or {}
    empresa = str(payload.get('empresa', '')).strip()

    # Consulta o cache indexado para não precisar abrir o arquivo de cada município
    # sempre que o usuário altera o filtro de empresa.
    conn = _get_pontos_cache_conn()
    rows = conn.execute(
        "SELECT municipio, empresas_ocupantes FROM pontos WHERE municipio != ''"
    ).fetchall()
    conn.close()

    empresa_normalizada = empresa.casefold()
    municipios = sorted({
        row['municipio'] for row in rows
        if not empresa or any(
            ocupante.casefold() == empresa_normalizada
            for ocupante in _listar_empresas_ocupantes(row['empresas_ocupantes'])
        )
    }, key=str.casefold)
    if not municipios and not empresa:
        municipios = sorted(data_processor.obter_municipios())

    return jsonify({'municipios': municipios})

@app.route('/get_empresas_ocupantes_por_municipio', methods=['POST'])
@login_required
def get_empresas_ocupantes_por_municipio():
    """Retorna somente as empresas ocupantes presentes no município informado."""
    payload = request.get_json(silent=True) or {}
    municipio = str(payload.get('municipio', '')).strip()

    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    if municipio:
        rows = conn.execute(
            """SELECT DISTINCT empresas_ocupantes FROM pontos
               WHERE empresas_ocupantes != '' AND municipio = ?""",
            (municipio,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT DISTINCT empresas_ocupantes FROM pontos WHERE empresas_ocupantes != ''"
        ).fetchall()
    conn.close()

    empresas = sorted({
        empresa
        for row in rows
        for empresa in _listar_empresas_ocupantes(row['empresas_ocupantes'])
    }, key=str.casefold)
    return jsonify({'empresas': empresas})

@app.route('/')
def index():
    """Página inicial com o portfólio de mapas."""
    return render_template(
        'home.html',
        estruturas_url=url_for('login'),
        inspecao_url=url_for('login', next='inspecao')
    )

@app.route('/admin-area', methods=['GET', 'POST'])
def admin_area():
    """Área administrativa geral com login dedicado."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Informe usuário e senha para continuar.', 'error')
            return redirect(url_for('admin_area'))

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if not user or not check_password_hash(user['password'], password):
            flash('Usuário ou senha incorretos.', 'error')
            return redirect(url_for('admin_area'))

        if user['role'] != 'admin':
            flash('Acesso restrito somente para administradores.', 'error')
            return redirect(url_for('admin_area'))

        session['user_id'] = user['id']
        session['username'] = user['username']
        session['name'] = user['name']
        session['role'] = user['role']

        log_user_activity(
            user_id=user['id'],
            activity_type='admin_login',
            description='Acesso à área administrativa principal',
            ip_address=request.remote_addr
        )

        flash('Bem-vindo de volta, administrador.', 'success')
        return redirect(url_for('users'))

    return render_template('admin_area_login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Página de login e autenticação."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Informe usuário e senha.', 'error')
            return redirect(url_for('login'))

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if not user or not check_password_hash(user['password'], password):
            flash('Usuário ou senha incorretos.', 'error')
            return redirect(url_for('login'))

        session['user_id'] = user['id']
        session['username'] = user['username']
        session['name'] = user['name']
        session['role'] = user['role']
        log_user_activity(
            user_id=user['id'],
            activity_type='login',
            description=f'Login do usuário {username}',
            ip_address=request.remote_addr
        )

        flash('Login realizado com sucesso.', 'success')
        next_param = request.args.get('next', '') or request.form.get('next', '')
        if next_param == 'inspecao':
            return redirect(url_for('inspecao_dashboard'))
        return redirect(url_for('dashboard'))

    return render_template('login.html', next=request.args.get('next', ''))

@app.route('/change_password', methods=['POST'])
def change_password():
    """Altera a senha do usuário."""
    if request.method == 'POST':
        username = request.form.get('username')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        # Validações básicas
        if not all([username, current_password, new_password, confirm_password]):
            flash('Todos os campos são obrigatórios.', 'error')
            return redirect(url_for('login'))
            
        if new_password != confirm_password:
            flash('A nova senha e a confirmação não coincidem.', 'error')
            return redirect(url_for('login'))
            
        if len(new_password) < 6:
            flash('A nova senha deve ter pelo menos 6 caracteres.', 'error')
            return redirect(url_for('login'))
        
        # Verifica se o usuário existe e se a senha atual está correta
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if not user:
            flash('Usuário não encontrado.', 'error')
            conn.close()
            return redirect(url_for('login'))
            
        if not check_password_hash(user['password'], current_password):
            flash('Senha atual incorreta.', 'error')
            conn.close()
            return redirect(url_for('login'))
        
        # Atualiza a senha
        hashed_password = generate_password_hash(new_password)
        conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed_password, user['id']))
        conn.commit()
        conn.close()
        
        flash('Senha alterada com sucesso! Faça login com sua nova senha.', 'success')
        return redirect(url_for('login'))
    
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    """Encerra a sessão do usuário."""
    # Registra a atividade de logout se o usuário estiver logado
    if 'user_id' in session:
        user_id = session.get('user_id')
        username = session.get('username')
        ip_address = request.remote_addr
        
        log_user_activity(
            user_id=user_id,
            activity_type='logout',
            description=f'Logout do usuário {username}',
            ip_address=ip_address
        )
    
    session.clear()
    flash('Sessão encerrada. Faça login para continuar.', 'success')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard principal após o login."""
    # Registra o acesso à página de dashboard
    user_id = session.get('user_id')
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent')
    
    log_page_access('dashboard', user_id=user_id, ip_address=ip_address, user_agent=user_agent)
    
    # Registra a atividade de acesso ao dashboard
    log_user_activity(
        user_id=user_id,
        activity_type='dashboard_access',
        description='Acesso ao dashboard principal',
        ip_address=ip_address
    )
    
    # Usa o cache DB para municípios e empresas (atualiza automaticamente se fonte mudar)
    municipios = _obter_municipios_do_cache()
    empresas = _obter_empresas_do_cache()
    empresas_ocupantes = _obter_empresas_ocupantes_do_cache()

    # Fallback para dados do data_processor se cache estiver vazio
    if not municipios:
        municipios = data_processor.obter_municipios()
    if not empresas:
        empresas_set = set()
        for mun in data_processor.obter_municipios():
            for registro in data_processor.obter_dados_municipio(mun):
                if not isinstance(registro, dict):
                    continue
                if registro.get('empresa'):
                    empresas_set.add(registro['empresa'])
        empresas = sorted(empresas_set)
    
    return render_template('dashboard.html', 
                          municipios=municipios, 
                          empresas=empresas, 
                          empresas_ocupantes=empresas_ocupantes,
                          user_name=session.get('name', ''),
                          user_role=session.get('role', ''))

@app.route('/users')
@admin_required
def users():
    """Tela de gerenciamento de usuários."""
    conn = get_db_connection()
    usuarios = conn.execute('SELECT id, username, name, role FROM users ORDER BY name COLLATE NOCASE').fetchall()
    conn.close()
    return render_template('users.html', users=usuarios)

@app.route('/admin')
@admin_required
def admin_dashboard():
    """Painel de atividades desativado."""
    return redirect(url_for('users'))

@app.route('/add_user', methods=['POST'])
@admin_required
def add_user():
    """Adiciona um novo usuário (apenas para administradores)."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        role = request.form.get('role')
        
        # Validações básicas
        if not all([username, password, name, role]):
            flash('Todos os campos são obrigatórios.', 'error')
            return redirect(url_for('users'))
            
        if len(password) < 6:
            flash('A senha deve ter pelo menos 6 caracteres.', 'error')
            return redirect(url_for('users'))
            
        if role not in ['admin', 'company']:
            flash('Tipo de usuário inválido.', 'error')
            return redirect(url_for('users'))
        
        # Verifica se o nome de usuário já existe
        conn = get_db_connection()
        existing_user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if existing_user:
            flash(f'O nome de usuário "{username}" já está em uso.', 'error')
            conn.close()
            return redirect(url_for('users'))
        
        # Cria o novo usuário
        hashed_password = generate_password_hash(password)
        conn.execute(
            'INSERT INTO users (username, password, name, role) VALUES (?, ?, ?, ?)',
            (username, hashed_password, name, role)
        )
        conn.commit()
        conn.close()
        
        flash(f'Usuário "{name}" criado com sucesso!', 'success')
        return redirect(url_for('users'))
    
    return redirect(url_for('users'))

@app.route('/edit_user', methods=['POST'])
@admin_required
def edit_user():
    """Edita um usuário existente (apenas para administradores)."""
    if request.method == 'POST':
        user_id = request.form.get('id')
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        role = request.form.get('role')
        
        # Validações básicas
        if not all([user_id, username, name, role]):
            flash('Todos os campos são obrigatórios, exceto a senha.', 'error')
            return redirect(url_for('users'))
            
        if password and len(password) < 6:
            flash('A senha deve ter pelo menos 6 caracteres.', 'error')
            return redirect(url_for('users'))
            
        if role not in ['admin', 'company']:
            flash('Tipo de usuário inválido.', 'error')
            return redirect(url_for('users'))
        
        conn = get_db_connection()
        
        # Verifica se o usuário existe
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        if not user:
            flash('Usuário não encontrado.', 'error')
            conn.close()
            return redirect(url_for('users'))
        
        # Verifica se o nome de usuário já está em uso por outro usuário
        existing_user = conn.execute('SELECT * FROM users WHERE username = ? AND id != ?', 
                                     (username, user_id)).fetchone()
        if existing_user:
            flash(f'O nome de usuário "{username}" já está em uso por outro usuário.', 'error')
            conn.close()
            return redirect(url_for('users'))
        
        # Atualiza o usuário
        if password:
            # Se uma nova senha foi fornecida, atualiza a senha
            hashed_password = generate_password_hash(password)
            conn.execute(
                'UPDATE users SET username = ?, password = ?, name = ?, role = ? WHERE id = ?',
                (username, hashed_password, name, role, user_id)
            )
        else:
            # Se não, mantém a senha atual
            conn.execute(
                'UPDATE users SET username = ?, name = ?, role = ? WHERE id = ?',
                (username, name, role, user_id)
            )
        
        conn.commit()
        conn.close()
        
        flash(f'Usuário "{name}" atualizado com sucesso!', 'success')
        return redirect(url_for('users'))
    
    return redirect(url_for('users'))

@app.route('/delete_user', methods=['POST'])
@admin_required
def delete_user():
    """Exclui um usuário (apenas para administradores)."""
    if request.method == 'POST':
        user_id = request.form.get('id')
        
        if not user_id:
            flash('ID de usuário inválido.', 'error')
            return redirect(url_for('users'))
        
        # Verifica se o usuário está tentando excluir a si mesmo
        if int(user_id) == session.get('user_id'):
            flash('Você não pode excluir seu próprio usuário.', 'error')
            return redirect(url_for('users'))
        
        conn = get_db_connection()
        
        # Verifica se o usuário existe
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
        if not user:
            flash('Usuário não encontrado.', 'error')
            conn.close()
            return redirect(url_for('users'))
        
        # Verifica se é o usuário admin padrão
        if user['username'] == 'admin':
            flash('O usuário administrador padrão não pode ser excluído.', 'error')
            conn.close()
            return redirect(url_for('users'))
        
        # Exclui o usuário
        conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        flash('Usuário excluído com sucesso!', 'success')
        return redirect(url_for('users'))
    
    return redirect(url_for('users'))

@app.route('/get_data', methods=['POST'])
@login_required
def get_data():
    """
    Retorna os dados filtrados por município e empresa.
    Apenas retorna IDs, localizações e status.
    """
    municipio = request.json.get('municipio', '')
    empresa = request.json.get('empresa', '')
    
    # Se um município foi especificado, carrega apenas os dados desse município
    if municipio:
        dados = data_processor.obter_dados_municipio(municipio)
    else:
        # Se nenhum município foi especificado, carrega dados de todos os municípios
        dados = []
        for m in data_processor.obter_municipios():
            dados.extend(data_processor.obter_dados_municipio(m))
    
    # Filtra pela empresa ocupante, e não pela distribuidora/dona do poste.
    if empresa:
        empresa_normalizada = empresa.casefold()
        dados = [
            ponto for ponto in dados
            if any(
                ocupante.casefold() == empresa_normalizada
                for ocupante in _listar_empresas_ocupantes(ponto.get('empresas_ocupantes'))
            )
        ]
    
    # Converte para o formato esperado pelo frontend
    pontos_lista = []
    for ponto in dados:
        # Determina o status baseado na quantidade de empresas ocupantes
        qtd_empresas = ponto.get('qtd_empresas_ocupantes', 0)
        if qtd_empresas <= 4:
            status = 'disponivel'
        elif qtd_empresas == 5:
            status = 'possivel_disponivel'
        else:
            status = 'indisponivel'
            
        pontos_lista.append({
            'id': ponto.get('id', ''),
            'lat': ponto.get('latitude', 0),
            'lng': ponto.get('longitude', 0),
            'status': status
        })
    
    return jsonify({
        'pontos': pontos_lista,
        'quantidade': len(pontos_lista)
    })

def _calcular_metricas(empresa_filtro=''):
    """Calcula métricas agregadas, com filtro opcional de empresa. Usa cache DB."""
    municipios = _obter_municipios_do_cache()

    total_postes = 0
    postes_proprios = 0
    total_ocupantes = 0
    possiveis_disponiveis = 0
    indisponiveis = 0
    por_municipio = []

    # Per-distribuidora counters
    DISTRIBUIDORAS = ['PIRATININGA', 'SANTA CRUZ']
    por_dist = {d: {'total_postes': 0, 'postes_proprios': 0, 'total_ocupantes': 0,
                    'possiveis': 0, 'indisponiveis': 0} for d in DISTRIBUIDORAS}

    for mun in municipios:
        dados = _obter_pontos_do_cache(municipio=mun, empresa=empresa_filtro)

        mun_total = len(dados)
        mun_proprios = 0
        mun_ocupantes = 0
        mun_possiveis = 0
        mun_indisponiveis = 0

        for p in dados:
            qtd = p.get('qtd_empresas_ocupantes', 0)
            try:
                qtd = int(qtd)
            except (ValueError, TypeError):
                qtd = 0

            status = str(p.get('status', '')).lower()
            is_particular = status == 'particular'
            empresa_p = str(p.get('empresa', '')).upper()

            if not is_particular:
                mun_proprios += 1

            mun_ocupantes += qtd

            if qtd == 5:
                mun_possiveis += 1
            elif qtd > 5:
                mun_indisponiveis += 1

            # Per-distribuidora
            for d in DISTRIBUIDORAS:
                if empresa_p == d:
                    pd = por_dist[d]
                    pd['total_postes'] += 1
                    if not is_particular:
                        pd['postes_proprios'] += 1
                    pd['total_ocupantes'] += qtd
                    if qtd == 5:
                        pd['possiveis'] += 1
                    elif qtd > 5:
                        pd['indisponiveis'] += 1

        mun_pontos_totais = mun_proprios * 5
        mun_disponiveis = max(0, mun_pontos_totais - mun_ocupantes)
        mun_taxa = round((mun_ocupantes / mun_pontos_totais * 100), 1) if mun_pontos_totais > 0 else 0

        por_municipio.append({
            'municipio': mun,
            'total': mun_total,
            'proprios': mun_proprios,
            'pontos_totais': mun_pontos_totais,
            'ocupados': mun_ocupantes,
            'disponiveis': mun_disponiveis,
            'possiveis': mun_possiveis,
            'indisponiveis': mun_indisponiveis,
            'taxa': mun_taxa
        })

        total_postes += mun_total
        postes_proprios += mun_proprios
        total_ocupantes += mun_ocupantes
        possiveis_disponiveis += mun_possiveis
        indisponiveis += mun_indisponiveis

    total_pontos_ocupacao = postes_proprios * 5
    pontos_disponiveis = max(0, total_pontos_ocupacao - total_ocupantes)
    taxa_ocupacao = round((total_ocupantes / total_pontos_ocupacao * 100), 1) if total_pontos_ocupacao > 0 else 0

    por_municipio.sort(key=lambda x: x['total'], reverse=True)

    # Build per-distribuidora summary
    por_distribuidora = {}
    for d in DISTRIBUIDORAS:
        pd = por_dist[d]
        pp = pd['postes_proprios']
        occ = pd['total_ocupantes']
        pts = pp * 5
        disp = max(0, pts - occ)
        taxa = round((occ / pts * 100), 1) if pts > 0 else 0
        por_distribuidora[d] = {
            'total_postes': pd['total_postes'],
            'postes_proprios': pp,
            'total_pontos_ocupacao': pts,
            'pontos_ocupados': occ,
            'pontos_disponiveis': disp,
            'taxa_ocupacao': taxa,
            'possiveis': pd['possiveis'],
            'indisponiveis': pd['indisponiveis'],
        }

    return {
        'total_postes': total_postes,
        'postes_proprios': postes_proprios,
        'total_pontos_ocupacao': total_pontos_ocupacao,
        'pontos_ocupados': total_ocupantes,
        'pontos_disponiveis': pontos_disponiveis,
        'taxa_ocupacao': taxa_ocupacao,
        'possiveis_disponiveis': possiveis_disponiveis,
        'indisponiveis': indisponiveis,
        'por_municipio': por_municipio,
        'por_distribuidora': por_distribuidora,
    }


def _gerar_metricas_json():
    """Pré-gera arquivos JSON de métricas para cada empresa e para 'todas'."""
    os.makedirs(METRICAS_JSON_DIR, exist_ok=True)
    # Gera métricas sem filtro (todas as empresas)
    resultado_all = _calcular_metricas('')
    with open(os.path.join(METRICAS_JSON_DIR, 'metricas_all.json'), 'w', encoding='utf-8') as f:
        json.dump(resultado_all, f, ensure_ascii=False)
    print(f"Métricas pré-geradas: metricas_all.json")
    # Gera métricas por empresa
    empresas = _obter_empresas_do_cache()
    for emp in empresas:
        slug = emp.upper().replace(' ', '_')
        resultado = _calcular_metricas(emp)
        fname = f'metricas_{slug}.json'
        with open(os.path.join(METRICAS_JSON_DIR, fname), 'w', encoding='utf-8') as f:
            json.dump(resultado, f, ensure_ascii=False)
    print(f"Métricas pré-geradas para {len(empresas)} empresas + geral")


@app.route('/get_metricas')
@login_required
def get_metricas():
    """Retorna métricas agregadas. Lê de arquivo pré-gerado; recalcula só se necessário."""
    empresa = request.args.get('empresa', '').strip()
    slug = empresa.upper().replace(' ', '_') if empresa else 'all'
    metricas_file = os.path.join(METRICAS_JSON_DIR, f'metricas_{slug}.json')

    # Serve from pre-generated file
    if os.path.exists(metricas_file):
        try:
            with open(metricas_file, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        except Exception:
            pass

    # Fallback: compute and cache in memory
    cache_key = f'metricas_{empresa.upper()}'
    now = time.time()
    if (cache_key in _metricas_cache and
            now - _metricas_cache_ts.get(cache_key, 0) < METRICAS_CACHE_TTL):
        return jsonify(_metricas_cache[cache_key])

    resultado = _calcular_metricas(empresa)
    _metricas_cache[cache_key] = resultado
    _metricas_cache_ts[cache_key] = now
    return jsonify(resultado)

@app.route('/tiles/<string:municipio_slug>/<int:z>/<int:x>/<int:y>.pbf')
@login_required
def serve_tile(municipio_slug, z, x, y):
    tile_path = os.path.join(TILES_DIR, municipio_slug, str(z), str(x), f"{y}.pbf")
    if not os.path.exists(tile_path):
        abort(404)
    return send_file(tile_path, mimetype='application/x-protobuf')

@app.route('/api/municipios_slugs')
@login_required
def api_municipios_slugs():
    """Retorna a lista de slugs de municípios com GeoJSON disponível."""
    geojson_dir = os.path.join('data', 'geojson')
    slugs = []
    if os.path.isdir(geojson_dir):
        for fname in sorted(os.listdir(geojson_dir)):
            path = os.path.join(geojson_dir, fname)
            if os.path.isdir(path):
                continue
            if not fname.lower().endswith('.geojson'):
                continue
            if fname.lower() == 'all.geojson':
                continue
            slugs.append(os.path.splitext(fname)[0])
    return jsonify({'slugs': slugs})

@app.route('/geojson/all.geojson')
@login_required
def serve_all_geojson():
    """Serve todos os GeoJSON de municípios combinados em um único FeatureCollection."""
    geojson_dir = os.path.join('data', 'geojson')
    features = []

    if not os.path.isdir(geojson_dir):
        abort(404)

    for fname in os.listdir(geojson_dir):
        path = os.path.join(geojson_dir, fname)
        if os.path.isdir(path):
            continue
        if not fname.lower().endswith('.geojson'):
            continue
        if fname.lower() == 'all.geojson':
            continue
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            feats = data.get('features', [])
            municipio_nome = (data.get('name') or os.path.splitext(fname)[0]).upper()
            for feat in feats:
                if isinstance(feat, dict):
                    props = feat.setdefault('properties', {})
                    if not props.get('municipio'):
                        props['municipio'] = municipio_nome
                    features.append(feat)
        except Exception as exc:
            print(f"Falha ao juntar geojson {fname}: {exc}")
            continue

    if not features:
        abort(404)

    return jsonify({
        "type": "FeatureCollection",
        "features": features
    })

@app.route('/geojson/<string:municipio_slug>.geojson')
@login_required
def serve_geojson(municipio_slug):
    """Serve GeoJSON gerado por municipio."""
    geojson_path = resolver_geojson_por_slug(os.path.join('data', 'geojson'), municipio_slug)
    if not os.path.exists(geojson_path):
        abort(404)
    return send_file(geojson_path, mimetype='application/geo+json')


@app.route('/geojson/objetos/<string:municipio_slug>.geojson')
@login_required
def serve_objetos_geojson(municipio_slug):
    """Serve GeoJSON dos objetos adicionais (transformador, chave etc) por município."""
    geojson_path = resolver_geojson_por_slug(data_processor.OBJETOS_GEOJSON_DIR, municipio_slug, "_objetos")
    if not os.path.exists(geojson_path):
        abort(404)
    return send_file(geojson_path, mimetype='application/geo+json')

@app.route('/geojson/objetos_all.geojson')
@login_required
def serve_all_objetos_geojson():
    """Serve todos os objetos (transformador/chaves/RA) combinados."""
    objetos_dir = data_processor.OBJETOS_GEOJSON_DIR

    # Serve pre-built combined file if it exists
    combined_path = os.path.join(objetos_dir, 'objetos_all.geojson')
    if os.path.exists(combined_path):
        return send_file(combined_path, mimetype='application/geo+json')

    if not os.path.isdir(objetos_dir):
        abort(404)

    features = []
    for fname in os.listdir(objetos_dir):
        if not fname.lower().endswith('.geojson'):
            continue
        # Skip combined files and invalid entries
        if fname.lower() in ('objetos_all.geojson',) or fname.lower().startswith('nan'):
            continue
        path = os.path.join(objetos_dir, fname)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            feats = data.get('features', [])
            municipio_nome = os.path.splitext(fname.replace('_objetos', ''))[0].upper()
            for feat in feats:
                if isinstance(feat, dict):
                    props = feat.setdefault('properties', {})
                    if not props.get('municipio'):
                        props['municipio'] = municipio_nome
                    features.append(feat)
        except Exception as exc:
            print(f"Falha ao juntar objetos {fname}: {exc}")
            continue

    if not features:
        abort(404)

    return jsonify({
        "type": "FeatureCollection",
        "features": features
    })


@app.route('/maplibre_map')
@login_required
def maplibre_map():
    """Retorna o mapa MapLibre (pode receber filtros ou carregar todos)."""
    municipio = request.args.get('municipio', '')
    empresa = request.args.get('empresa', '')

    municipio_slug = slug_municipio(municipio) if municipio else ''
    geojson_url = url_for('serve_geojson', municipio_slug=municipio_slug) if municipio_slug else url_for('serve_all_geojson')
    objetos_url = url_for('serve_objetos_geojson', municipio_slug=municipio_slug) if municipio_slug else url_for('serve_all_objetos_geojson')

    return render_template(
        'maplibre_map.html',
        municipio=municipio,
        municipio_slug=municipio_slug,
        empresa=empresa,
        geojson_url=geojson_url,
        objetos_url=objetos_url
    )

@app.route('/obter_objetos_municipio/<string:municipio>')
@login_required
def obter_objetos_municipio(municipio):
    """Retorna os objetos (posto transformador, chave faca, etc.) de um município específico."""
    try:
        objetos = data_processor.obter_objetos_municipio(municipio)
        return jsonify({
            'success': True,
            'objetos': objetos,
            'municipio': municipio
        })
    except Exception as e:
        logger.error(f"Erro ao obter objetos do município {municipio}: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/visualizar_mapa', methods=['POST'])
@login_required
def visualizar_mapa():
    """Gera o mapa com base nos filtros selecionados e retorna o HTML diretamente."""
    municipio = request.form.get('municipio', '')
    empresa = request.form.get('empresa', '')
    user_id = session.get('user_id')
    
    # Se um município foi especificado, carrega apenas os dados desse município
    if municipio:
        pontos = data_processor.obter_dados_municipio(municipio)
        objetos = data_processor.obter_objetos_municipio(municipio)
    else:
        # Se nenhum município foi especificado, carrega dados de todos os municípios
        pontos = []
        objetos = {
            'posto_transformador': [],
            'chave_faca': [],
            'chave_fusivel': [],
            'ra': []
        }
        for m in data_processor.obter_municipios():
            pontos.extend(data_processor.obter_dados_municipio(m))
            objetos_municipio = data_processor.obter_objetos_municipio(m)
            for tipo_objeto, lista_objetos in objetos_municipio.items():
                objetos[tipo_objeto].extend(lista_objetos)
    
    # Filtra por empresa se necessário
    if empresa:
        pontos = [ponto for ponto in pontos if ponto.get('empresa') == empresa]
        
    # Registra a geração do mapa
    log_map_generation(
        user_id=user_id,
        municipio=municipio,
        empresa=empresa,
        num_points=len(pontos),
        selected_points=0
    )
    log_user_activity(
        user_id=user_id,
        activity_type='map_view',
        description=f'Visualização de mapa: Município={municipio or "Todos"}, Empresa={empresa or "Todas"}',
        details=json.dumps({'municipio': municipio, 'empresa': empresa, 'num_points': len(pontos)}),
        ip_address=request.remote_addr
    )
    
    # Cria o mapa
    if pontos:
        coords = [pontos[0].get('latitude', 0), pontos[0].get('longitude', 0)]
    else:
        # Coordenadas padrão se não houver pontos
        coords = [-23.5015, -47.4526]
    
    mapa = folium.Map(location=coords, zoom_start=18, tiles='OpenStreetMap', control_scale=True)
    
    # Cria grupos de camadas para cada tipo de equipamento
    layer_postes = folium.FeatureGroup(name="Postes", show=True)
    layer_transformadores = folium.FeatureGroup(name="Transformadores", show=False)
    layer_chaves_faca = folium.FeatureGroup(name="Chaves Faca", show=False)
    layer_chaves_fusivel = folium.FeatureGroup(name="Chaves Fusível", show=False)
    layer_religadores = folium.FeatureGroup(name="Religadores (RA)", show=False)
    
    # Adiciona os pontos ao mapa
    for ponto in pontos:
        # Obtém os valores do ponto com valores padrão caso não existam
        ponto_id = ponto.get('id', '')
        ponto_lat = ponto.get('latitude', 0)
        ponto_lng = ponto.get('longitude', 0)
        
        # Determina o status baseado na quantidade de empresas ocupantes
        qtd_empresas = ponto.get('qtd_empresas_ocupantes', 0)
        if qtd_empresas <= 4:
            ponto_status = 'disponivel'
        elif qtd_empresas == 5:
            ponto_status = 'possivel_disponivel'
        else:
            ponto_status = 'indisponivel'
        
        # Cria o popup com link para detalhes
        popup_html = f"""
        <div style="min-width: 180px;">
            <h6 style="margin-bottom: 5px;">ID: {ponto_id}</h6>
            <p style="margin-bottom: 5px;">Status: <span style="color: {STATUS_COLORS.get(ponto_status, 'gray')}; font-weight: bold;">
                {ponto_status.upper()}
            </span></p>
            <div class="d-flex justify-content-between mt-2">
                <button 
                    onclick="parent.mostrarDetalhes('{ponto_id}')" 
                    style="background-color: #E66C37; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">
                    Ver Detalhes
                </button>
                <button 
                    onclick="parent.toggleSelecao('{ponto_id}', '{ponto_lat}', '{ponto_lng}'); return false;" 
                    style="background-color: #007bff; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">
                    Selecionar
                </button>
            </div>
        </div>
        """
        
        # Adiciona o ponto ao mapa com ID para referência no JavaScript
        folium.CircleMarker(
            location=[ponto_lat, ponto_lng],
            radius=3,
            color=STATUS_COLORS.get(ponto_status, 'gray'),
            fill=True,
            fill_color=STATUS_COLORS.get(ponto_status, 'gray'),
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"ID: {ponto_id}",
            name=f"ponto_{ponto_id}"
        ).add_to(layer_postes)
    
    # Adiciona os objetos ao mapa (posto transformador, chave faca, chave fusível, RA)
    cores_objetos = {
        'posto_transformador': '#FF6B35',  # Laranja
        'chave_faca': '#4ECDC4',          # Turquesa
        'chave_fusivel': '#45B7D1',       # Azul claro
        'ra': '#96CEB4'                   # Verde claro
    }
    
    for tipo_objeto, lista_objetos in objetos.items():
        for objeto in lista_objetos:
            if tipo_objeto == 'posto_transformador':
                # Posto transformador tem apenas 1 coordenada
                lat = objeto.get('latitude', 0)
                lng = objeto.get('longitude', 0)
                
                if lat != 0 and lng != 0:
                    popup_html = f"""
                    <div style="min-width: 180px;">
                        <h6 style="margin-bottom: 5px;">{objeto.get('nome', 'Posto Transformador')}</h6>
                        <p style="margin-bottom: 5px;">Tipo: <span style="color: {cores_objetos[tipo_objeto]}; font-weight: bold;">Posto Transformador</span></p>
                        <p style="margin-bottom: 5px;">Status: {objeto.get('status', 'N/A')}</p>
                        <p style="margin-bottom: 5px;">Município: {objeto.get('municipio', 'N/A')}</p>
                        {f'<p style="margin-bottom: 5px;">Obs: {objeto.get("observacoes", "")}' if objeto.get('observacoes') else ''}
                    </div>
                    """
                    
                    icon = folium.CustomIcon(
                        icon_image='images/trafo.png',
                        icon_size=(20, 20)
                    )
                    
                    folium.Marker(
                        location=[lat, lng],
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=objeto.get('numero_operativo', objeto.get('nome', 'Posto Transformador')),
                        icon=icon
                    ).add_to(layer_transformadores)
            
            else:

                lat_inicio = objeto.get('latitude_inicio', 0)
                lng_inicio = objeto.get('longitude_inicio', 0)
                lat_fim = objeto.get('latitude_fim', 0)
                lng_fim = objeto.get('longitude_fim', 0)
                
                # Se tem coordenadas simples (latitude/longitude)
                lat_simples = objeto.get('latitude', 0)
                lng_simples = objeto.get('longitude', 0)
                
                if lat_inicio != 0 and lng_inicio != 0 and lat_fim != 0 and lng_fim != 0:
                    # Objetos com coordenadas de início e fim (linha)
                    # Determina a camada e imagem baseada no tipo de objeto
                    if tipo_objeto == 'chave_faca':
                        layer_destino = layer_chaves_faca
                        imagem = 'faca.png'
                    elif tipo_objeto == 'chave_fusivel':
                        layer_destino = layer_chaves_fusivel
                        imagem = 'bf.png'
                    elif tipo_objeto == 'ra':
                        layer_destino = layer_religadores
                        imagem = 'ra.png'
                    else:
                        layer_destino = mapa
                        imagem = 'switch.png'
                    
                    # Adiciona linha conectando os dois pontos
                    folium.PolyLine(
                        locations=[[lat_inicio, lng_inicio], [lat_fim, lng_fim]],
                        color=cores_objetos[tipo_objeto],
                        weight=4,
                        opacity=0.8
                    ).add_to(layer_destino)
                    
                    # Adiciona marcadores nos pontos de início e fim
                    nome_tipo = tipo_objeto.replace('_', ' ').title()
                    
                    popup_html = f"""
                    <div style="min-width: 180px;">
                        <h6 style="margin-bottom: 5px;">{objeto.get('nome', nome_tipo)}</h6>
                        <p style="margin-bottom: 5px;">Tipo: <span style="color: {cores_objetos[tipo_objeto]}; font-weight: bold;">{nome_tipo}</span></p>
                        <p style="margin-bottom: 5px;">Status: {objeto.get('status', 'N/A')}</p>
                        <p style="margin-bottom: 5px;">Município: {objeto.get('municipio', 'N/A')}</p>
                        {f'<p style="margin-bottom: 5px;">Obs: {objeto.get("observacoes", "")}' if objeto.get('observacoes') else ''}
                    </div>
                    """
                    
                    # Marcador de início
                    folium.CircleMarker(
                        location=[lat_inicio, lng_inicio],
                        radius=5,
                        color=cores_objetos[tipo_objeto],
                        fill=True,
                        fill_color=cores_objetos[tipo_objeto],
                        fill_opacity=0.8,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{objeto.get('numero_operativo', objeto.get('nome', nome_tipo))} - Início"
                    ).add_to(layer_destino)
                    
                    # Marcador de fim
                    folium.CircleMarker(
                        location=[lat_fim, lng_fim],
                        radius=5,
                        color=cores_objetos[tipo_objeto],
                        fill=True,
                        fill_color=cores_objetos[tipo_objeto],
                        fill_opacity=0.8,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{objeto.get('numero_operativo', objeto.get('nome', nome_tipo))} - Fim"
                    ).add_to(layer_destino)
                
                elif lat_simples != 0 and lng_simples != 0:
                    # Objetos com coordenadas simples (ponto único)
                    # Determina a camada e imagem baseada no tipo de objeto
                    if tipo_objeto == 'chave_faca':
                        layer_destino = layer_chaves_faca
                        imagem = 'switch.png'
                    elif tipo_objeto == 'chave_fusivel':
                        layer_destino = layer_chaves_fusivel
                        imagem = 'fuse.png'
                    elif tipo_objeto == 'ra':
                        layer_destino = layer_religadores
                        imagem = 'ra.png'
                    else:
                        layer_destino = mapa
                        imagem = 'switch.png'
                    
                    nome_tipo = tipo_objeto.replace('_', ' ').title()
                    
                    popup_html = f"""
                    <div style="min-width: 180px;">
                        <h6 style="margin-bottom: 5px;">{objeto.get('nome', nome_tipo)}</h6>
                        <p style="margin-bottom: 5px;">Tipo: <span style="color: {cores_objetos[tipo_objeto]}; font-weight: bold;">{nome_tipo}</span></p>
                        <p style="margin-bottom: 5px;">Status: {objeto.get('status', 'N/A')}</p>
                        <p style="margin-bottom: 5px;">Município: {objeto.get('municipio', 'N/A')}</p>
                         {f'<p style="margin-bottom: 5px;">Obs: {objeto.get("observacoes", "")}' if objeto.get('observacoes') else ''}
                    </div>
                    """
                    
                    # Cria ícone personalizado
                    icon = folium.CustomIcon(
                        icon_image=f'images/{imagem}',
                        icon_size=(18, 18)
                    )
                    
                    folium.Marker(
                        location=[lat_simples, lng_simples],
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=objeto.get('numero_operativo', objeto.get('nome', nome_tipo)),
                        icon=icon
                    ).add_to(layer_destino)
    
    # Adiciona todas as camadas ao mapa
    layer_postes.add_to(mapa)
    layer_transformadores.add_to(mapa)
    layer_chaves_faca.add_to(mapa)
    layer_chaves_fusivel.add_to(mapa)
    layer_religadores.add_to(mapa)
    
    # Adiciona controle de camadas
    folium.LayerControl(position='topright', collapsed=False).add_to(mapa)
    
    # Adiciona controles e legenda
    criar_legenda(mapa)
    
    # Adiciona o controle de medição em uma posição compacta
    measure_control = MeasureControl(position='bottomright', primary_length_unit='kilometers')
    mapa.add_child(measure_control)
    
 
    
    # Adiciona as bibliotecas do Leaflet.Draw e CSS
    leaflet_draw_css = '''
    <link rel="stylesheet" href="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.css" />
    '''
    mapa.get_root().header.add_child(folium.Element(leaflet_draw_css))
    
    # Adiciona botão de download no mapa
    download_button_js = '''
    <script>
    // Adiciona botão de download no canto superior direito
    L.Control.DownloadButton = L.Control.extend({
        onAdd: function(map) {
            var container = L.DomUtil.create('div', 'leaflet-bar leaflet-control');
            var button = L.DomUtil.create('a', 'leaflet-control-download', container);
            button.innerHTML = '<i class="fa fa-download" style="line-height:26px;"></i>';
            button.href = '#';
            button.title = 'Baixar este mapa';
            button.style.backgroundColor = 'white';
            button.style.width = '26px';
            button.style.height = '26px';
            button.style.textAlign = 'center';
            button.style.fontSize = '18px';
            button.style.fontWeight = 'bold';
            button.style.display = 'block';
            button.style.color = '#E66C37';
            
            L.DomEvent.on(button, 'click', function(e) {
                L.DomEvent.stopPropagation(e);
                L.DomEvent.preventDefault(e);
                
                // Salva o HTML atual como arquivo
                var htmlContent = document.documentElement.outerHTML;
                var blob = new Blob([htmlContent], {type: 'text/html'});
                var url = URL.createObjectURL(blob);
                
                var a = document.createElement('a');
                a.href = url;
                a.download = 'mapa_estruturas_' + new Date().toISOString().slice(0,10) + '.html';
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            });
            
            return container;
        }
    });
    
    // Adiciona o botão ao mapa
    new L.Control.DownloadButton({ position: 'topright' }).addTo(map);
    </script>
    '''
    mapa.get_root().html.add_child(folium.Element(download_button_js))
    
    # Adiciona Font Awesome para o ícone de download
    font_awesome = '''
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/5.15.3/css/all.min.css" />
    '''
    mapa.get_root().header.add_child(folium.Element(font_awesome))
    
    leaflet_draw_js = '''
    <script src="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/point-in-polygon@1.1.0/index.min.js"></script>
    '''
    mapa.get_root().header.add_child(folium.Element(leaflet_draw_js))
    
    # Adiciona JavaScript para controlar o zoom, tamanho dos marcadores e suporte ao desenho de polígono
    custom_js = '''
    <script>
    // Garantir que o Leaflet.Draw esteja disponível
    if (typeof L.Draw === 'undefined') {
        var script = document.createElement('script');
        script.src = 'https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js';
        script.onload = function() {
            console.log('Leaflet.Draw carregado dinamicamente');
        };
        document.head.appendChild(script);
    }
    
    document.addEventListener('DOMContentLoaded', function() {
        // Encontre a instância do mapa Leaflet
        var map = null;
        for (var key in window) {
            if (window.hasOwnProperty(key)) {
                if (window[key] instanceof L.Map) {
                    map = window[key];
                    break;
                }
            }
        }

        if (map) {
            function updateMarkers() {
                var currentZoom = map.getZoom();
                map.eachLayer(function(layer) {
                    if (layer instanceof L.CircleMarker) {
                        if (currentZoom <= 12) {
                            // No zoom 12 ou menor, oculta o marcador
                            layer.setStyle({opacity: 0, fillOpacity: 0});
                        } else {
                            // Exibe o marcador e define o raio de acordo com o zoom
                            var newRadius;
                            if (currentZoom >= 17) {
                                newRadius = 3;
                            } else if (currentZoom >= 16) {
                                newRadius = 2.5;
                            } else if (currentZoom >= 15) {
                                newRadius = 2;
                            } else if (currentZoom >= 14) {
                                newRadius = 1;
                            } else if (currentZoom = 13) {
                                newRadius = 0.001;
                            }
                            layer.setStyle({
                                radius: newRadius,
                                opacity: 0.8,
                                fillOpacity: 0.8
                            });
                        }
                    }
                });
            }

            // Atualiza os marcadores no carregamento inicial
            updateMarkers();

            // Atualiza os marcadores sempre que o zoom mudar
            map.on('zoomend', function() {
                updateMarkers();
            });
            
            // Configuração para o desenho de polígono
            var drawnItems = new L.FeatureGroup();
            map.addLayer(drawnItems);
            
            var drawControl = new L.Control.Draw({
                draw: {
                    marker: false,
                    circlemarker: false,
                    circle: false,
                    rectangle: false,
                    polyline: false,
                    polygon: {
                        allowIntersection: false,
                        drawError: {
                            color: '#e1e100',
                            message: '<strong>Erro:</strong> Polígonos não podem se cruzar!'
                        },
                        shapeOptions: {
                            color: '#3388ff',
                            weight: 2
                        }
                    }
                },
                edit: {
                    featureGroup: drawnItems,
                    remove: true
                }
            });
            
            // Variável para controlar se o modo de desenho está ativo
            var drawingActive = false;
            
            // Função para ativar/desativar o modo de desenho
            function toggleDrawing(activate) {
                if (activate && !drawingActive) {
                    map.addControl(drawControl);
                    drawingActive = true;
                } else if (!activate && drawingActive) {
                    map.removeControl(drawControl);
                    drawingActive = false;
                }
            }
            
            // Evento para quando um polígono é criado
            map.on(L.Draw.Event.CREATED, function(event) {
                var layer = event.layer;
                drawnItems.addLayer(layer);
                
                // Obtém as coordenadas do polígono
                var polygon = [];
                if (layer instanceof L.Polygon) {
                    var latlngs = layer.getLatLngs()[0];
                    for (var i = 0; i < latlngs.length; i++) {
                        polygon.push({
                            lat: latlngs[i].lat,
                            lng: latlngs[i].lng
                        });
                    }
                    
                    // Envia as coordenadas para a página principal
                    window.parent.postMessage({
                        action: 'polygonDrawn',
                        polygon: polygon
                    }, '*');
                }
            });
            
            // Listener para mensagens da página principal
            window.addEventListener('message', function(event) {
                if (event.data && event.data.action === 'activateDrawing') {
                    toggleDrawing(true);
                } else if (event.data && event.data.action === 'deactivateDrawing') {
                    toggleDrawing(false);
                    drawnItems.clearLayers(); // Limpa os polígonos desenhados
                }
            });
        } else {
            console.log("Instância do mapa Leaflet não encontrada.");
        }
    });
    </script>
    '''
    mapa.get_root().html.add_child(folium.Element(custom_js))
    
    # Adiciona título com informações dos filtros e logo
    titulo_html = f'''
    <div style="position: absolute; top: 10px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.3);">
        <div style="display: flex; align-items: center;">
            <img src="/static/logo.png" alt="Logo" style="height: 30px; margin-right: 10px;">
            <div>
                <h4 style="margin: 0;">Mapa de Pontos</h4>
                <p style="margin: 5px 0 0 0;">
                    Empresa: {empresa if empresa else 'Todas'} | 
                    Município: {municipio if municipio else 'Todos'}
                </p>
            </div>
        </div>
    </div>
    '''
    mapa.get_root().html.add_child(folium.Element(titulo_html))
    
    # Retorna o HTML diretamente
    return mapa.get_root().render()

@app.route('/get_ponto_detalhes/<string:ponto_id>', methods=['GET'])
@login_required
def get_ponto_detalhes(ponto_id):
    """
    Retorna os detalhes completos de um ponto específico.
    Usa o cache SQLite para busca rápida por ID (indexed).
    """
    _ensure_pontos_cache()
    conn = _get_pontos_cache_conn()
    row = conn.execute("SELECT * FROM pontos WHERE id = ?", (ponto_id,)).fetchone()
    conn.close()

    if not row:
        return jsonify({'error': 'Ponto não encontrado'}), 404

    ponto_encontrado = dict(row)
    
    # Determina o status baseado na quantidade de empresas ocupantes
    qtd_empresas = ponto_encontrado.get('qtd_empresas_ocupantes', 0) or 0
    if qtd_empresas <= 4:
        status = 'disponivel'
        status_descricao = 'DISPONÍVEL'
    elif qtd_empresas == 5:
        status = 'possivel_disponivel'
        status_descricao = 'POSSÍVEL DISPONÍVEL'
    else:
        status = 'indisponivel'
        status_descricao = 'INDISPONÍVEL'
    
    # Obtém a cor do status
    status_color = STATUS_COLORS.get(status, 'gray')
    
    # Processa as empresas ocupantes para exibição
    empresas_ocupantes = ponto_encontrado.get('empresas_ocupantes', '')
    if isinstance(empresas_ocupantes, str) and empresas_ocupantes.strip():
        empresas_texto = empresas_ocupantes
    elif isinstance(empresas_ocupantes, list) and empresas_ocupantes:
        empresas_texto = ', '.join(empresas_ocupantes)
    else:
        empresas_texto = 'Nenhuma empresa ocupante'
    
    return jsonify({
        'original_id': ponto_id,
        'latitude': ponto_encontrado.get('latitude', 0),
        'longitude': ponto_encontrado.get('longitude', 0),
        'status': status,
        'status_descricao': status_descricao,
        'status_color': status_color,
        'municipio': ponto_encontrado.get('municipio', ''),
        'empresa': ponto_encontrado.get('empresa', ''),
        'ocupantes': ponto_encontrado.get('ocupantes', 'Não informado'),
        'empresas_ocupantes': empresas_texto,
        'qtd_empresas_ocupantes': qtd_empresas,
        'atividade': ponto_encontrado.get('atividade', 'Não informado')
    })

# ------------------------- FUNÇÕES DE RENDERIZAÇÃO DO MAPA -------------------------

def criar_legenda(mapa: folium.Map):
    """Adiciona uma legenda fixa no canto inferior direito do mapa."""
    legend_html = '''
    <style>
        .map-legend {
            position: absolute;
            bottom: 20px;
            right: 10px;
            padding: 10px 20px;
            border: 2px solid grey;
            z-index: 9999;
            font-size: 14px;
            background-color: white;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            border-radius: 8px;
        }
        .map-legend b { font-size: 16px; }
        .map-legend i { margin-right: 8px; }
    </style>
    <div class="map-legend" id="map-legend">
        <b>SITUAÇÃO POSTES</b><br>
        <i style="background: darkgreen; width: 18px; height: 18px; display: inline-block;"></i> DISPONÍVEL<br>
        <i style="background: darkgoldenrod; width: 18px; height: 18px; display: inline-block;"></i> POSSÍVEL DISP.<br>
        <i style="background: darkred; width: 18px; height: 18px; display: inline-block;"></i> INDISPONÍVEL<br>
        <i style="background: purple; width: 18px; height: 18px; display: inline-block;"></i> PARTICULAR<br>
        <br>
        <b>OBJETOS DO MAPA</b><br>
        <i style="background: #FF6B35; width: 18px; height: 18px; display: inline-block;"></i> POSTO TRANSF.<br>
        <i style="background: #4ECDC4; width: 18px; height: 18px; display: inline-block;"></i> CHAVE FACA<br>
        <i style="background: #45B7D1; width: 18px; height: 18px; display: inline-block;"></i> CHAVE FUSÍVEL<br>
        <i style="background: #96CEB4; width: 18px; height: 18px; display: inline-block;"></i> RA<br>
    </div>
    '''
    mapa.get_root().html.add_child(folium.Element(legend_html))

# ------------------------- ROTAS DE ARQUIVOS -------------------------

@app.route('/arquivos_gerados/<filename>')
@login_required
def download_arquivo_gerado(filename):
    """Serve arquivos da pasta arquivos_gerados para download."""
    try:
        return send_from_directory(
            directory='arquivos_gerados',
            path=filename,
            as_attachment=True
        )
    except FileNotFoundError:
        return jsonify({
            'success': False,
            'message': 'Arquivo não encontrado.'
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao baixar arquivo: {str(e)}'
        }), 500

# ------------------------- ROTAS DE EXPORTAÇÃO -------------------------

@app.route('/exportar_selecao_txt', methods=['POST'])
@login_required
def exportar_selecao_txt():
    """Exporta os IDs dos pontos selecionados para um arquivo TXT."""
    try:
        data = request.json
        ids = data.get('ids', [])
        pontos = data.get('pontos', [])
        user_id = session.get('user_id')
        
        if ids:
            conteudo = '\n'.join([str(id) for id in ids])

        elif pontos:
            conteudo = '\n'.join([str(ponto['id']) for ponto in pontos])
        else:
            return jsonify({
                'success': False,
                'message': 'Nenhum ponto selecionado para exportar.'
            })
        
    
        
        # Cria um arquivo temporário
        filename = f"pontos_selecionados_{int(time.time())}.txt"
        filepath = os.path.join('static', 'exports', filename)
        
        # Garante que o diretório existe
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Escreve o conteúdo no arquivo
        with open(filepath, 'w') as f:
            f.write(conteudo)
        
        # Registra a atividade de exportação
        log_user_activity(
            user_id=user_id,
            activity_type='export',
            description=f'Exportação de {len(pontos)} pontos para TXT',
            details=json.dumps({'format': 'txt', 'num_points': len(pontos)}),
            ip_address=request.remote_addr
        )
        
        return jsonify({
            'success': True,
            'message': 'Arquivo TXT gerado com sucesso!',
            'download_url': url_for('static', filename=f'exports/{filename}')
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao gerar arquivo TXT: {str(e)}'
        }), 500

@app.route('/exportar_selecao_excel', methods=['POST'])
@login_required
def exportar_selecao_excel():
    """Exporta os pontos selecionados para um arquivo Excel usando a API externa."""
    try:
        print("[DEBUG] Iniciando exportação Excel via API")
        data = request.json
        print(f"[DEBUG] Dados recebidos: {data}")
        ids = data.get('ids', [])
        pontos = data.get('pontos', [])
        numero_atividade = data.get('numero_atividade', '')
        user_id = session.get('user_id')
        print(f"[DEBUG] IDs: {len(ids)}, Pontos: {len(pontos)}, Atividade: {numero_atividade}")
        
        if not ids and not pontos:
            return jsonify({
                'success': False,
                'message': 'Nenhum ponto selecionado para exportar.'
            })
        
        if not numero_atividade:
            return jsonify({
                'success': False,
                'message': 'Número da atividade é obrigatório.'
            })

        unique_ids = []
        seen_ids = set()
        for raw_id in ids:
            cleaned_id = str(raw_id).strip()
            if not cleaned_id or cleaned_id in seen_ids:
                continue
            seen_ids.add(cleaned_id)
            unique_ids.append(cleaned_id)

        dados_para_api = {}

        if unique_ids:
            print(f"[DEBUG] Buscando dados nos arquivos JSON para {len(unique_ids)} IDs")
            print(f"[DEBUG] IDs únicos: {unique_ids[:5]}...")
            ids_set = set(unique_ids)
            municipios = data_processor.obter_municipios()
            print(f"[DEBUG] Verificando {len(municipios)} municípios")

            for municipio in municipios:
                dados_municipio = data_processor.obter_dados_municipio(municipio)
                print(f"[DEBUG] Verificando {len(dados_municipio)} pontos em {municipio}")

                for ponto in dados_municipio:
                    ponto_id = str(ponto.get('id', '')).strip()
                    if not ponto_id or ponto_id not in ids_set or ponto_id in dados_para_api:
                        continue
                    dados_para_api[ponto_id] = {
                        'id': ponto.get('id', ''),
                        'latitude': ponto.get('latitude', 0),
                        'longitude': ponto.get('longitude', 0),
                        'status': ponto.get('status', ''),
                        'municipio': ponto.get('municipio', ''),
                        'empresa': ponto.get('empresa', ''),
                        'atividade': ponto.get('atividade', ''),
                        'qtd_empresas_ocupantes': ponto.get('qtd_empresas_ocupantes', 0),
                        'ocupantes': ponto.get('ocupantes', []),
                        'empresas_ocupantes': ponto.get('empresas_ocupantes', [])
                    }
                    print(f"[DEBUG] Ponto encontrado - ID: {ponto.get('id')} em {municipio}")

            print(f"[DEBUG] Total de pontos únicos encontrados nos JSONs: {len(dados_para_api)}")
        else:
            print(f"[DEBUG] Convertendo {len(pontos)} pontos recebidos diretamente")
            for ponto in pontos:
                ponto_id = str(ponto.get('id', '')).strip()
                if not ponto_id or ponto_id in dados_para_api:
                    continue
                dados_para_api[ponto_id] = {
                    'id': ponto.get('id', ''),
                    'latitude': ponto.get('lat', 0),
                    'longitude': ponto.get('lng', 0),
                    'status': ponto.get('status', ''),
                    'municipio': ponto.get('municipio', ''),
                    'empresa': ponto.get('empresa', ''),
                    'atividade': ponto.get('atividade', ''),
                    'qtd_empresas_ocupantes': ponto.get('qtd_empresas_ocupantes', 0),
                    'ocupantes': ponto.get('ocupantes', []),
                    'empresas_ocupantes': ponto.get('empresas_ocupantes', [])
                }

        dados_para_api = list(dados_para_api.values())
        if not dados_para_api:
            return jsonify({
                'success': False,
                'message': 'Nenhum dado encontrado para exportar.'
            })
        
        # Envia os dados para a API externa
        print(f"[DEBUG] Enviando {len(dados_para_api)} pontos para a API")
        
        api_payload = {
            'postes': dados_para_api,
            'request_id': f'{numero_atividade}',
            'metadata': {
                'source': 'mapa_login',
                'activity_number': numero_atividade,
                'user_id': user_id,
                'timestamp': time.time()
            }
        }
        
        # Faz a requisição para a API
        import requests
        api_url = f"{API_BASE_URL.rstrip('/')}/process-map-data"
        
        print(f"[DEBUG] Fazendo requisição para: {api_url}")
        response = requests.post(
            api_url,
            json=api_payload,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        if response.status_code == 200:
            api_response = response.json()
            print(f"[DEBUG] Resposta da API: {api_response}")
            
            # Registra a atividade de exportação
            log_user_activity(
                user_id=user_id,
                activity_type='export',
                description=f'Exportação de {len(dados_para_api)} pontos para Excel via API - Atividade {numero_atividade}',
                details=json.dumps({
                    'format': 'excel', 
                    'num_points': len(dados_para_api), 
                    'numero_atividade': numero_atividade,
                    'api_response': api_response
                }),
                ip_address=request.remote_addr
            )
            
            print(f"[DEBUG] Retornando resposta de sucesso da API")
            return jsonify({
                'success': True,
                'message': f'Arquivo Excel gerado com sucesso via API! {api_response.get("records_processed", len(dados_para_api))} registros processados.',
                'download_url': api_response.get('download_url', ''),
                'api_base_url': api_response.get('api_base_url', ''),
                'file_info': api_response.get('file_info', {}),
                'request_id': api_response.get('request_id', '')
            })
        else:
            print(f"[DEBUG] Erro na API: {response.status_code} - {response.text}")
            return jsonify({
                'success': False,
                'message': f'Erro na API externa: {response.status_code} - {response.text}'
            }), 500
            
    except requests.exceptions.ConnectionError:
        print(f"[DEBUG] Erro de conexão com a API")
        return jsonify({
            'success': False,
            'message': 'Não foi possível conectar com a API de processamento. Verifique se o serviço está rodando.'
        }), 503
    except requests.exceptions.Timeout:
        print(f"[DEBUG] Timeout na API")
        return jsonify({
            'success': False,
            'message': 'Timeout na API de processamento. Tente novamente.'
        }), 504
    except Exception as e:
        print(f"[DEBUG] ERRO na exportação Excel: {str(e)}")
        print(f"[DEBUG] Tipo do erro: {type(e)}")
        import traceback
        print(f"[DEBUG] Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'message': f'Erro ao gerar arquivo Excel: {str(e)}'
        }), 500

@app.route('/exportar_selecao_imagem', methods=['POST'])
@login_required
def exportar_selecao_imagem():
    """Exporta uma imagem do mapa com os pontos selecionados."""
    try:
        # Recebe os dados dos pontos selecionados
        pontos_selecionados = request.json.get('pontos', [])
        atividade = request.json.get('atividade', '')
        
        if not pontos_selecionados:
            return jsonify({'error': 'Nenhum ponto selecionado'}), 400
        
        # Cria um novo mapa focado nos pontos selecionados
        # Calcula o centro do mapa baseado na média das coordenadas
        latitudes = [float(p['lat']) for p in pontos_selecionados]
        longitudes = [float(p['lng']) for p in pontos_selecionados]
        
        centro_lat = sum(latitudes) / len(latitudes)
        centro_lng = sum(longitudes) / len(longitudes)
        
        mapa = folium.Map(location=[centro_lat, centro_lng], zoom_start=15, tiles='OpenStreetMap')
        
        # Adiciona os pontos selecionados com destaque
        for ponto in pontos_selecionados:
            folium.CircleMarker(
                location=[float(ponto['lat']), float(ponto['lng'])],
                radius=5,
                color='orange',
                fill=True,
                fill_color='orange',
                fill_opacity=0.8,
                tooltip=f"ID: {ponto['id']}"
            ).add_to(mapa)
        
        # Adiciona título com informações
        titulo_html = f'''
        <div style="position: absolute; top: 10px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border-radius: 5px; box-shadow: 0 0 10px rgba(0,0,0,0.3);">
            <h4 style="margin: 0;">Pontos Selecionados</h4>
            <p style="margin: 5px 0 0 0;">
                Total: {len(pontos_selecionados)} pontos
            </p>
        </div>
        '''
        mapa.get_root().html.add_child(folium.Element(titulo_html))
        
        # Gera um nome de arquivo único baseado na data/hora
        timestamp = int(time.time())
        nome_arquivo = f"mapa_selecao_{timestamp}.html"
        caminho_arquivo = os.path.join('static', 'exports', nome_arquivo)
        
        # Garante que o diretório existe
        os.makedirs(os.path.dirname(caminho_arquivo), exist_ok=True)
        
        # Salva o mapa
        mapa.save(caminho_arquivo)
        
        # Registra a geração do mapa no banco de dados
        user_id = session.get('user_id')
        if user_id:
            log_map_generation(
                user_id=user_id,
                municipio=None,  # Não temos essa informação nesta função
                empresa=None,    # Não temos essa informação nesta função
                num_points=len(pontos_selecionados),
                selected_points=len(pontos_selecionados),
                filename=nome_arquivo,
                atividade=atividade
            )
        
        # Retorna o caminho para visualização
        return jsonify({
            'success': True,
            'message': f'Mapa gerado com {len(pontos_selecionados)} pontos',
            'view_url': url_for('static', filename=f'exports/{nome_arquivo}')
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/visualizar_mapa_selecionados', methods=['POST'])
@login_required
def visualizar_mapa_selecionados():
    """Gera o mapa apenas com os pontos selecionados e força o download do arquivo."""
    user_id = session.get('user_id')
    
    # Obtém a lista de IDs dos pontos selecionados
    try:
        pontos_selecionados_ids = json.loads(request.form.get('pontos_selecionados', '[]'))
    except json.JSONDecodeError:
        pontos_selecionados_ids = []
    
    if not pontos_selecionados_ids:
        flash('Nenhum ponto selecionado para download.', 'error')
        return redirect(url_for('dashboard'))
    
    # Carrega todos os pontos de todos os municípios
    todos_pontos = []
    todos_objetos = {
        'posto_transformador': [],
        'chave_faca': [],
        'chave_fusivel': [],
        'ra': []
    }
    for municipio in data_processor.obter_municipios():
        todos_pontos.extend(data_processor.obter_dados_municipio(municipio))
        objetos_municipio = data_processor.obter_objetos_municipio(municipio)
        for tipo_objeto, lista_objetos in objetos_municipio.items():
            todos_objetos[tipo_objeto].extend(lista_objetos)
    
    # Filtra apenas os pontos selecionados
    pontos_selecionados = [p for p in todos_pontos if p.get('id', '') in pontos_selecionados_ids]
    
    if not pontos_selecionados:
        flash('Nenhum dos pontos selecionados foi encontrado.', 'error')
        return redirect(url_for('dashboard'))
    
    # Registra a atividade de download do mapa
    log_user_activity(
        user_id=user_id,
        activity_type='map_download',
        description=f'Download de mapa com {len(pontos_selecionados)} pontos selecionados',
        details=json.dumps({
            'num_points': len(pontos_selecionados),
            'pontos_ids': pontos_selecionados_ids
        }),
        ip_address=request.remote_addr
    )
    
    # Cria o mapa centrado no primeiro ponto selecionado
    coords = [pontos_selecionados[0].get('latitude', 0), pontos_selecionados[0].get('longitude', 0)]
    mapa = folium.Map(location=coords, zoom_start=15, tiles='OpenStreetMap', control_scale=True)
    
    # Adiciona os pontos selecionados ao mapa
    for ponto in pontos_selecionados:
        ponto_id = ponto.get('id', '')
        ponto_lat = ponto.get('latitude', 0)
        ponto_lng = ponto.get('longitude', 0)
        
        # Determina o status baseado na quantidade de empresas ocupantes
        qtd_empresas = ponto.get('qtd_empresas_ocupantes', 0)
        if qtd_empresas <= 4:
            ponto_status = 'disponivel'
        elif qtd_empresas == 5:
            ponto_status = 'possivel_disponivel'
        else:
            ponto_status = 'indisponivel'
        
        # Cria o popup com informações do ponto
        popup_html = f"""
        <div style="min-width: 180px;">
            <h6 style="margin-bottom: 5px;">ID: {ponto_id}</h6>
            <p style="margin-bottom: 5px;">Status: <span style="color: {STATUS_COLORS.get(ponto_status, 'gray')}; font-weight: bold;">
                {ponto_status.upper()}
            </span></p>
            <p style="margin-bottom: 5px;">Latitude: {ponto_lat}</p>
            <p style="margin-bottom: 5px;">Longitude: {ponto_lng}</p>
        </div>
        """
        
        # Determina a cor do marcador com base no status
        cor = STATUS_COLORS.get(ponto_status, 'gray')
        
        # Adiciona o marcador ao mapa
        folium.CircleMarker(
            location=[ponto_lat, ponto_lng],
            radius=8,
            color=cor,
            fill=True,
            fill_color=cor,
            fill_opacity=0.7,
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=f"ID: {ponto_id} - Status: {ponto_status.upper()}",
            name=f"ponto_{ponto_id}",
        ).add_to(mapa)
    
    # Adiciona os objetos ao mapa (posto transformador, chave faca, chave fusível, RA)
    cores_objetos = {
        'posto_transformador': '#FF6B35',  
        'chave_faca': '#4ECDC4',        
        'chave_fusivel': '#45B7D1',      
        'ra': '#96CEB4'                  
    }
    
    for tipo_objeto, lista_objetos in todos_objetos.items():
        for objeto in lista_objetos:
            if tipo_objeto == 'posto_transformador':
                lat = objeto.get('latitude', 0)
                lng = objeto.get('longitude', 0)
                
                if lat != 0 and lng != 0:
                    popup_html = f"""
                    <div style="min-width: 180px;">
                        <h6 style="margin-bottom: 5px;">{objeto.get('nome', 'Posto Transformador')}</h6>
                        <p style="margin-bottom: 5px;">Tipo: <span style="color: {cores_objetos[tipo_objeto]}; font-weight: bold;">Posto Transformador</span></p>
                        <p style="margin-bottom: 5px;">Status: {objeto.get('status', 'N/A')}</p>
                        <p style="margin-bottom: 5px;">Município: {objeto.get('MUNICIPIO', 'N/A')}</p>
                    </div>
                    """
                    
                    folium.Marker(
                        location=[lat, lng],
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=objeto.get('nome', 'Posto Transformador'),
                        icon=folium.Icon(color='orange', icon='flash', prefix='fa')
                    ).add_to(mapa)
            
            else:
                # Outros objetos têm 2 coordenadas (início e fim)
                lat_inicio = objeto.get('latitude_inicio', 0)
                lng_inicio = objeto.get('longitude_inicio', 0)
                lat_fim = objeto.get('latitude_fim', 0)
                lng_fim = objeto.get('longitude_fim', 0)
                
                if lat_inicio != 0 and lng_inicio != 0 and lat_fim != 0 and lng_fim != 0:
                    # Adiciona linha conectando os dois pontos
                    folium.PolyLine(
                        locations=[[lat_inicio, lng_inicio], [lat_fim, lng_fim]],
                        color=cores_objetos[tipo_objeto],
                        weight=4,
                        opacity=0.8
                    ).add_to(mapa)
                    
                    # Adiciona marcadores nos pontos de início e fim
                    nome_tipo = tipo_objeto.replace('_', ' ').title()
                    
                    popup_html = f"""
                    <div style="min-width: 180px;">
                        <h6 style="margin-bottom: 5px;">{objeto.get('nome', nome_tipo)}</h6>
                        <p style="margin-bottom: 5px;">Tipo: <span style="color: {cores_objetos[tipo_objeto]}; font-weight: bold;">{nome_tipo}</span></p>
                        <p style="margin-bottom: 5px;">Status: {objeto.get('status', 'N/A')}</p>
                        <p style="margin-bottom: 5px;">Município: {objeto.get('municipio', 'N/A')}</p>
                    </div>
                    """
                    
                    # Marcador de início
                    folium.CircleMarker(
                        location=[lat_inicio, lng_inicio],
                        radius=5,
                        color=cores_objetos[tipo_objeto],
                        fill=True,
                        fill_color=cores_objetos[tipo_objeto],
                        fill_opacity=0.8,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{objeto.get('nome', nome_tipo)} - Início"
                    ).add_to(mapa)
                    
                    # Marcador de fim
                    folium.CircleMarker(
                        location=[lat_fim, lng_fim],
                        radius=5,
                        color=cores_objetos[tipo_objeto],
                        fill=True,
                        fill_color=cores_objetos[tipo_objeto],
                        fill_opacity=0.8,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{objeto.get('nome', nome_tipo)} - Fim"
                    ).add_to(mapa)
    
    # Ajusta o zoom para mostrar todos os pontos
    if len(pontos_selecionados) > 1:
        # Cria um grupo de marcadores para ajustar o zoom
        grupo_marcadores = folium.FeatureGroup(name='pontos_selecionados')
        for ponto in pontos_selecionados:
            folium.Marker(
                location=[ponto.get('latitude', 0), ponto.get('longitude', 0)],
                opacity=0  # Marcador invisível, apenas para ajustar o zoom
            ).add_to(grupo_marcadores)
        grupo_marcadores.add_to(mapa)
        
        # Ajusta o zoom para mostrar todos os pontos
        mapa.fit_bounds(grupo_marcadores.get_bounds())
    
    # Adiciona título ao mapa
    titulo_html = f"""
    <div style="position: fixed; top: 10px; left: 50px; z-index: 1000; background-color: white; padding: 10px; border-radius: 5px; box-shadow: 0 0 5px rgba(0,0,0,0.2);">
        <h4 style="margin: 0;">Mapa de Estruturas - Pontos Selecionados ({len(pontos_selecionados)})</h4>
        <p style="margin: 5px 0 0 0; font-size: 12px;">Exportado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
    </div>
    """
    mapa.get_root().html.add_child(folium.Element(titulo_html))
    
    # Adiciona legenda ao mapa
    legenda_html = """
    <div style="position: fixed; bottom: 30px; right: 10px; z-index: 1000; background-color: white; padding: 10px; border-radius: 5px; box-shadow: 0 0 5px rgba(0,0,0,0.2);">
        <div style="margin-bottom: 5px;"><strong>Legenda</strong></div>
        <div><span style="display: inline-block; width: 12px; height: 12px; border-radius: 50%; background-color: darkgreen; margin-right: 5px;"></span> Disponível</div>
        <div><span style="display: inline-block; width: 12px; height: 12px; border-radius: 50%; background-color: darkgoldenrod; margin-right: 5px;"></span> Possível Disponível</div>
        <div><span style="display: inline-block; width: 12px; height: 12px; border-radius: 50%; background-color: darkred; margin-right: 5px;"></span> Indisponível</div>
        <div><span style="display: inline-block; width: 12px; height: 12px; border-radius: 50%; background-color: purple; margin-right: 5px;"></span> Particular</div>
    </div>
    """
    mapa.get_root().html.add_child(folium.Element(legenda_html))
    
    # Adiciona FontAwesome para o ícone de download
    mapa.get_root().header.add_child(folium.Element('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/5.15.3/css/all.min.css" />'))
    
    # Gera um nome de arquivo único baseado na data/hora
    timestamp = int(time.time())
    nome_arquivo = f"mapa_estruturas_selecionados_{timestamp}.html"
    
    # Cria o diretório para arquivos temporários se não existir
    temp_dir = os.path.join('static', 'temp')
    os.makedirs(temp_dir, exist_ok=True)
    
    # Caminho completo para o arquivo temporário
    caminho_arquivo = os.path.join(temp_dir, nome_arquivo)
    
    try:
        # Salva o mapa em um arquivo temporário
        mapa.save(caminho_arquivo)
        
        # Configura a exclusão do arquivo após o download
        @after_this_request
        def remove_file(response):
            try:
                # Programa a exclusão do arquivo após alguns segundos
                # para garantir que o download seja concluído
                def delete_file():
                    time.sleep(60)  # Aguarda 60 segundos antes de excluir
                    try:
                        if os.path.exists(caminho_arquivo):
                            os.remove(caminho_arquivo)
                            print(f"Arquivo temporário excluído: {caminho_arquivo}")
                    except Exception as e:
                        print(f"Erro ao excluir arquivo temporário: {e}")
                
                # Inicia uma thread para excluir o arquivo
                thread = threading.Thread(target=delete_file)
                thread.daemon = True
                thread.start()
            except Exception as e:
                print(f"Erro ao programar exclusão do arquivo: {e}")
            return response
        
        # Retorna o arquivo para download
        return send_from_directory(
            directory=os.path.dirname(caminho_arquivo),
            path=os.path.basename(caminho_arquivo),
            as_attachment=True,
            download_name=f"mapa_estruturas_selecionados_{datetime.now().strftime('%Y-%m-%d')}.html"
        )
        
    except Exception as e:
        # Em caso de erro, tenta excluir o arquivo se ele existir
        if os.path.exists(caminho_arquivo):
            try:
                os.remove(caminho_arquivo)
            except:
                pass
        
        flash(f'Erro ao gerar o mapa para download: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


# ------------------------- ROTAS DE ATUALIZAÇÃO DE DADOS -------------------------

@app.route('/atualizar_dados', methods=['POST'])
@admin_required
def atualizar_dados():
    """
    Inicia a atualização dos dados em segundo plano sem interromper o sistema.
    """
    try:
        # Verifica se já existe um processamento em andamento
        if data_processor.verificar_processamento():
            return jsonify({
                'success': False,
                'message': 'Já existe um processamento em andamento. Tente novamente mais tarde.'
            })
        
        # Inicia a atualização em segundo plano
        _metricas_cache_invalidar()
        if data_processor.atualizar_dados_background():
            # Agenda refresh do cache de pontos após processamento
            def _refresh_cache_after_update():
                import time as _t
                for _ in range(60):
                    _t.sleep(5)
                    if not data_processor.verificar_processamento():
                        _popular_pontos_cache()
                        break
            threading.Thread(target=_refresh_cache_after_update, daemon=True).start()
            return jsonify({
                'success': True,
                'message': 'Atualização de dados iniciada em segundo plano.'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Não foi possível iniciar a atualização de dados.'
            })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao atualizar dados: {str(e)}'
        }), 500

@app.route('/status_atualizacao', methods=['GET'])
@admin_required
def status_atualizacao():
    """
    Retorna o status da atualização de dados.
    """
    try:
        processando = data_processor.verificar_processamento()
        return jsonify({
            'processando': processando,
            'message': 'Processamento em andamento.' if processando else 'Nenhum processamento em andamento.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao verificar status: {str(e)}'
        }), 500

# ------------------------- ROTAS DE TELECOMUNICAÇÃO -------------------------

@app.route('/salvar_rede_telecom', methods=['POST'])
@login_required
def salvar_rede_telecom():
    """Salva rota de rede telecom como ocupações e gera arquivo SCRIPT_GISD."""
    try:
        data = request.get_json(force=True)
        waypoints = data.get('waypoints', [])
        plaqueta = (data.get('plaqueta') or '').strip()
        atividade = (data.get('atividade') or '').strip()

        if not waypoints:
            return jsonify({'success': False, 'error': 'Nenhum poste selecionado.'}), 400
        if not plaqueta or not atividade:
            return jsonify({'success': False, 'error': 'Plaqueta e atividade são obrigatórios.'}), 400

        # Try UTM conversion if pyproj is available
        def to_utm(lat, lng):
            try:
                from pyproj import Transformer
                t = Transformer.from_crs("EPSG:4326", "EPSG:31983", always_xy=True)
                x, y = t.transform(lng, lat)
                return int(round(x)), int(round(y))
            except Exception:
                return int(round(lng * 111320)), int(round(lat * 110540))

        linhas = []
        for wp in waypoints:
            id_poste = str(wp.get('id', ''))
            lat = float(wp.get('lat', 0))
            lng = float(wp.get('lng', 0))
            e, n = to_utm(lat, lng)
            linhas.append(f"UTMSIRGASF23|{plaqueta}|{id_poste}|{e}|{n}|{atividade}")

        conteudo = '\n'.join(linhas)
        filename = f"SCRIPT_GISD_{atividade}.txt"
        filepath = os.path.join(SCRIPTS_DIR, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(conteudo)

        # Salva no banco de projetos
        try:
            pconn = _get_projetos_conn()
            cur = pconn.execute(
                "INSERT INTO redes_telecom (plaqueta, atividade, user_id, num_pontos, filename) VALUES (?,?,?,?,?)",
                (plaqueta, atividade, session.get('user_id'), len(waypoints), filename)
            )
            rede_id = cur.lastrowid
            for idx, wp in enumerate(waypoints):
                pconn.execute(
                    "INSERT INTO redes_telecom_pontos (rede_id, ponto_id, latitude, longitude, ordem) VALUES (?,?,?,?,?)",
                    (rede_id, str(wp.get('id', '')), float(wp.get('lat', 0)), float(wp.get('lng', 0)), idx)
                )
            pconn.commit()
            pconn.close()
        except Exception as db_err:
            print(f"[WARN] Erro ao salvar rede telecom no projetos.db: {db_err}")

        # Log activity
        log_user_activity(
            user_id=session.get('user_id'),
            activity_type='telecom_route',
            description=f'Rede telecom criada: plaqueta={plaqueta}, atividade={atividade}, postes={len(waypoints)}',
            ip_address=request.remote_addr
        )

        return jsonify({
            'success': True,
            'pontos_criados': len(waypoints),
            'filename': filename,
            'download_url': url_for('download_script_gisd', filename=filename)
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/download_script_gisd/<string:filename>')
@login_required
def download_script_gisd(filename):
    """Serve o arquivo SCRIPT_GISD para download."""
    safe = os.path.basename(filename)
    filepath = os.path.join(SCRIPTS_DIR, safe)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, as_attachment=True, download_name=safe, mimetype='text/plain')


# ------------------------- ROTAS DE ADMINISTRAÇÃO -------------------------

# Rotas de administração de usuários já estão definidas anteriormente como /users

# ------------------------- EXECUÇÃO DA APLICAÇÃO -------------------------

# Processa os dados iniciais se necessario (controlado por flag)
if PROCESS_DATA_ON_START and not data_processor.obter_municipios():
    data_processor.processar_dados()

# Inicia o monitoramento automático do arquivo Excel
monitor_thread = None

def iniciar_monitoramento_automatico():
    """
    Inicia o monitoramento automático do arquivo Excel em uma thread separada.
    """
    global monitor_thread
    
    # Evita iniciar múltiplas threads de monitoramento
    if monitor_thread and monitor_thread.is_alive():
        print("Monitoramento já está em execução.")
        return
    
    def run_monitor():
        # Inicia o monitoramento do arquivo
        observer = data_processor.iniciar_monitoramento_arquivo()
        
        # Inicia a verificação periódica
        data_processor.iniciar_verificacao_periodica()
        
        # Verifica imediatamente se há mudanças
        data_processor.verificar_periodicamente()
        
        try:
            # Mantém o monitoramento em execução
            while True:
                time.sleep(1)
        except Exception as e:
            print(f"Erro no monitoramento: {e}")
            if observer:
                observer.stop()
                observer.join()
    
    # Inicia a thread de monitoramento
    monitor_thread = threading.Thread(target=run_monitor)
    monitor_thread.daemon = True  
    monitor_thread.start()
    print(f"Monitoramento automático do arquivo {data_processor.EXCEL_FILE} iniciado.")

# ====================== MAPA DE INSPEÇÃO ======================

INSPECAO_DIR = os.path.join('data', 'inspecao')
INSPECAO_DB = os.path.join('database', 'inspecao.db')

def _get_inspecao_conn():
    conn = sqlite3.connect(INSPECAO_DB)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/inspecao')
@login_required
def inspecao_dashboard():
    """Dashboard do mapa de inspeção."""
    resumo_path = os.path.join(INSPECAO_DIR, 'resumo.json')
    municipios = []
    empresas = []
    if os.path.exists(resumo_path):
        with open(resumo_path, 'r', encoding='utf-8') as f:
            resumo = json.load(f)
        municipios_brutos = resumo.get('municipios', {}).keys()
        empresas_brutas = resumo.get('empresas_encontradas_unicas', [])
        municipios = sorted({corrigir_texto_mojibake(m) for m in municipios_brutos if str(m).strip()})
        empresas = sorted({corrigir_texto_mojibake(e) for e in empresas_brutas if str(e).strip()})
    return render_template('inspecao_map.html',
                           municipios=municipios,
                           empresas=empresas,
                           user_name=session.get('name', ''),
                           user_role=session.get('role', ''))

def _filter_inspecao_features(features, municipio='', empresa='', status=''):
    """Filtra features de inspeção segundo municipio/empresa/status."""
    mun_norm = slug_municipio(municipio) if municipio else ''
    emp_up = (empresa or '').strip().upper()
    st = (status or '').strip().lower()
    out = []
    for f in features:
        p = f.get('properties', {}) or {}
        mun_feature_norm = slug_municipio(p.get('municipio', ''))
        if mun_norm and mun_feature_norm != mun_norm:
            continue
        if st and str(p.get('status', '')).lower() != st:
            continue
        if emp_up:
            enc = str(p.get('empresas_encontradas', '')).upper()
            apr = str(p.get('empresas_aprovadas', '')).upper()
            rev = str(p.get('empresas_revelia', '')).upper()
            if emp_up not in enc and emp_up not in apr and emp_up not in rev:
                continue
        out.append(f)
    return out


def _load_inspecao_features():
    geojson_path = os.path.join(INSPECAO_DIR, 'inspecao.geojson')
    if not os.path.exists(geojson_path):
        return []
    with open(geojson_path, 'r', encoding='utf-8') as f:
        gj = json.load(f)
    features = gj.get('features', []) or []
    for ft in features:
        props = ft.get('properties', {}) or {}
        props['municipio'] = corrigir_texto_mojibake(props.get('municipio', ''))
        props['empresas_encontradas'] = corrigir_texto_mojibake(props.get('empresas_encontradas', ''))
        props['empresas_aprovadas'] = corrigir_texto_mojibake(props.get('empresas_aprovadas', ''))
        props['empresas_revelia'] = corrigir_texto_mojibake(props.get('empresas_revelia', ''))
        props['empresa_inspecao'] = corrigir_texto_mojibake(props.get('empresa_inspecao', ''))
        ft['properties'] = props
    return features


@app.route('/api/inspecao/geojson')
@login_required
def api_inspecao_geojson():
    """Serve o GeoJSON de inspeção, podendo filtrar por municipio/empresa/status."""
    municipio = request.args.get('municipio', '')
    empresa = request.args.get('empresa', '')
    status = request.args.get('status', '')

    features_all = _load_inspecao_features()
    if not (municipio or empresa or status):
        return jsonify({'type': 'FeatureCollection', 'features': features_all}), 200

    features = _filter_inspecao_features(features_all, municipio, empresa, status)
    return jsonify({'type': 'FeatureCollection', 'features': features})


@app.route('/api/inspecao/export_xlsx', methods=['POST'])
@login_required
def api_inspecao_export_xlsx():
    """Exporta pontos de inspeção filtrados para XLSX."""
    payload = request.get_json(silent=True) or {}
    municipio = payload.get('municipio', '')
    empresa = payload.get('empresa', '')
    status = payload.get('status', '')
    ids = payload.get('ids')  # lista opcional de ids (após filtros client-side como polígono)

    features = _filter_inspecao_features(
        _load_inspecao_features(), municipio, empresa, status
    )

    if ids:
        ids_set = {str(i) for i in ids}
        features = [f for f in features if str((f.get('properties') or {}).get('id', '')) in ids_set]

    rows = []
    for f in features:
        props = f.get('properties', {}) or {}
        geom = f.get('geometry', {}) or {}
        coords = geom.get('coordinates', [None, None])
        lon = coords[0] if len(coords) > 0 else None
        lat = coords[1] if len(coords) > 1 else None
        rows.append({
            'ID': props.get('id', ''),
            'Município': props.get('municipio', ''),
            'Ponto': props.get('ponto', ''),
            'Status': 'Possível Revelia' if props.get('status') == 'revelia' else 'OK',
            'Latitude': lat,
            'Longitude': lon,
            'Qtd Encontradas': props.get('qtd_encontradas', 0),
            'Qtd Aprovadas': props.get('qtd_aprovadas', 0),
            'Qtd Revelia': props.get('qtd_revelia', 0),
            'Empresas Encontradas': props.get('empresas_encontradas', ''),
            'Empresas Aprovadas': props.get('empresas_aprovadas', ''),
            'Empresas Revelia': props.get('empresas_revelia', ''),
            'Empresa Inspeção': props.get('empresa_inspecao', ''),
            'Sem dados GISD': 'Sim' if props.get('sem_dados_gisd') else 'Não',
        })

    df = pd.DataFrame(rows)

    out_dir = os.path.join('arquivos_gerados')
    os.makedirs(out_dir, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    tag_mun = (municipio or 'todos').replace(' ', '_')[:30]
    filename = f'inspecao_{tag_mun}_{ts}.xlsx'
    filepath = os.path.join(out_dir, filename)

    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Inspeção', index=False)

    return send_file(filepath, as_attachment=True, download_name=filename,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/api/inspecao/resumo')
@login_required
def api_inspecao_resumo():
    """Serve o resumo estatístico de inspeção."""
    resumo_path = os.path.join(INSPECAO_DIR, 'resumo.json')
    if os.path.exists(resumo_path):
        with open(resumo_path, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify({}), 200

@app.route('/api/inspecao/ponto/<string:ponto_id>')
@login_required
def api_inspecao_ponto(ponto_id):
    """Detalhes de um ponto de inspeção."""
    if not os.path.exists(INSPECAO_DB):
        return jsonify({'error': 'DB não encontrado'}), 404
    conn = _get_inspecao_conn()
    row = conn.execute("SELECT * FROM inspecao_pontos WHERE id = ?", (ponto_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({'error': 'Ponto não encontrado'}), 404
    return jsonify(dict(row))

@app.route('/api/inspecao/municipios')
@login_required
def api_inspecao_municipios():
    """Lista municípios com dados de inspeção."""
    if not os.path.exists(INSPECAO_DB):
        return jsonify([])
    conn = _get_inspecao_conn()
    rows = conn.execute("SELECT municipio, total, ok, revelia FROM inspecao_resumo_municipio ORDER BY municipio").fetchall()
    conn.close()
    data = []
    for r in rows:
        item = dict(r)
        item['municipio'] = corrigir_texto_mojibake(item.get('municipio', ''))
        data.append(item)
    return jsonify(data)

@app.route('/api/inspecao/empresas')
@login_required
def api_inspecao_empresas():
    """Lista empresas com dados de inspeção."""
    if not os.path.exists(INSPECAO_DB):
        return jsonify([])
    conn = _get_inspecao_conn()
    rows = conn.execute("SELECT empresa, total_encontrada, total_revelia, total_aprovada FROM inspecao_resumo_empresa ORDER BY total_encontrada DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ================================================================
# ----------------------- DXF (CAD) -----------------------
DXF_TMP_DIR = os.path.join(tempfile.gettempdir(), 'mapas_projetos_dxf')
os.makedirs(DXF_TMP_DIR, exist_ok=True)
DXF_TOKEN_TTL = 3600  # 1h


def _dxf_cleanup_old():
    """Remove arquivos DXF temporários antigos."""
    try:
        now = time.time()
        for fname in os.listdir(DXF_TMP_DIR):
            fpath = os.path.join(DXF_TMP_DIR, fname)
            if os.path.isfile(fpath) and now - os.path.getmtime(fpath) > DXF_TOKEN_TTL:
                try:
                    os.remove(fpath)
                except Exception:
                    pass
    except Exception:
        pass


def _dxf_token_path(token):
    """Resolve um token para caminho de arquivo DXF, garantindo que está no diretório temp."""
    if not token or not all(c.isalnum() or c in '-_' for c in token):
        return None
    fpath = os.path.join(DXF_TMP_DIR, f"{token}.dxf")
    if not os.path.isfile(fpath):
        return None
    return fpath


def _dxf_extract_points(layout, layer_name=None):
    """
    Extrai pontos representativos de entidades do layout.
    Retorna lista de {x, y, type, layer}.
    Suporta: POINT, INSERT, CIRCLE, LINE (endpoints), LWPOLYLINE/POLYLINE (vértices),
    TEXT/MTEXT (insertion).
    """
    points = []
    try:
        for ent in layout:
            try:
                ent_layer = getattr(ent.dxf, 'layer', '')
                if layer_name and ent_layer != layer_name:
                    continue
                etype = ent.dxftype()
                if etype == 'POINT':
                    p = ent.dxf.location
                    points.append({'x': float(p.x), 'y': float(p.y), 'type': etype, 'layer': ent_layer})
                elif etype == 'INSERT':
                    p = ent.dxf.insert
                    points.append({'x': float(p.x), 'y': float(p.y), 'type': etype, 'layer': ent_layer})
                elif etype == 'CIRCLE':
                    p = ent.dxf.center
                    points.append({'x': float(p.x), 'y': float(p.y), 'type': etype, 'layer': ent_layer})
                elif etype in ('TEXT', 'MTEXT'):
                    p = ent.dxf.insert
                    points.append({'x': float(p.x), 'y': float(p.y), 'type': etype, 'layer': ent_layer})
                elif etype == 'LINE':
                    s = ent.dxf.start
                    e = ent.dxf.end
                    points.append({'x': float(s.x), 'y': float(s.y), 'type': etype, 'layer': ent_layer})
                    points.append({'x': float(e.x), 'y': float(e.y), 'type': etype, 'layer': ent_layer})
                elif etype == 'LWPOLYLINE':
                    for v in ent.get_points('xy'):
                        points.append({'x': float(v[0]), 'y': float(v[1]), 'type': etype, 'layer': ent_layer})
                elif etype == 'POLYLINE':
                    for v in ent.vertices:
                        loc = v.dxf.location
                        points.append({'x': float(loc.x), 'y': float(loc.y), 'type': etype, 'layer': ent_layer})
            except Exception:
                continue
    except Exception as exc:
        app.logger.warning(f'Erro extraindo entidades DXF: {exc}')
    return points


@app.route('/dxf/upload', methods=['POST'])
@login_required
def dxf_upload():
    """Recebe um arquivo DXF, salva em pasta temporária e retorna token + lista de camadas."""
    try:
        import ezdxf
    except ImportError:
        return jsonify({'success': False, 'message': 'Biblioteca ezdxf não instalada no servidor.'}), 500

    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'Nenhum arquivo enviado.'}), 400
    f = request.files['file']
    if not f or not f.filename:
        return jsonify({'success': False, 'message': 'Arquivo inválido.'}), 400
    if not f.filename.lower().endswith('.dxf'):
        return jsonify({'success': False, 'message': 'Apenas arquivos .dxf são suportados.'}), 400

    _dxf_cleanup_old()

    token = uuid.uuid4().hex
    fpath = os.path.join(DXF_TMP_DIR, f"{token}.dxf")
    f.save(fpath)

    try:
        doc = ezdxf.readfile(fpath)
    except Exception as exc:
        try:
            os.remove(fpath)
        except Exception:
            pass
        return jsonify({'success': False, 'message': f'Não foi possível ler o DXF: {exc}'}), 400

    msp = doc.modelspace()
    # Conta entidades por camada (apenas tipos relevantes)
    layer_counts = {}
    relevant = ('POINT', 'INSERT', 'CIRCLE', 'LINE', 'LWPOLYLINE', 'POLYLINE', 'TEXT', 'MTEXT')
    for ent in msp:
        try:
            etype = ent.dxftype()
            if etype not in relevant:
                continue
            ln = getattr(ent.dxf, 'layer', '') or '0'
            layer_counts.setdefault(ln, {'POINT': 0, 'INSERT': 0, 'CIRCLE': 0, 'LINE': 0,
                                         'LWPOLYLINE': 0, 'POLYLINE': 0, 'TEXT': 0, 'MTEXT': 0,
                                         'total': 0})
            layer_counts[ln][etype] += 1
            layer_counts[ln]['total'] += 1
        except Exception:
            continue

    layers = []
    for name in doc.layers:
        try:
            ln = name.dxf.name
            counts = layer_counts.get(ln, {})
            layers.append({
                'name': ln,
                'entity_total': counts.get('total', 0),
                'point_count': counts.get('POINT', 0) + counts.get('INSERT', 0) + counts.get('CIRCLE', 0),
                'counts': {k: v for k, v in counts.items() if k != 'total' and v}
            })
        except Exception:
            continue
    # adiciona camadas não declaradas (geralmente "0") detectadas em entidades
    declared = {l['name'] for l in layers}
    for ln, counts in layer_counts.items():
        if ln not in declared:
            layers.append({
                'name': ln,
                'entity_total': counts.get('total', 0),
                'point_count': counts.get('POINT', 0) + counts.get('INSERT', 0) + counts.get('CIRCLE', 0),
                'counts': {k: v for k, v in counts.items() if k != 'total' and v}
            })
    layers.sort(key=lambda l: (-l['entity_total'], l['name']))

    return jsonify({
        'success': True,
        'token': token,
        'filename': f.filename,
        'layers': layers
    })


@app.route('/dxf/extract', methods=['POST'])
@login_required
def dxf_extract():
    """Extrai pontos/entidades de uma camada específica do DXF previamente enviado."""
    try:
        import ezdxf
    except ImportError:
        return jsonify({'success': False, 'message': 'Biblioteca ezdxf não instalada no servidor.'}), 500

    payload = request.get_json(silent=True) or {}
    token = payload.get('token')
    layer = payload.get('layer')
    fpath = _dxf_token_path(token)
    if not fpath:
        return jsonify({'success': False, 'message': 'Token DXF inválido ou expirado.'}), 400
    try:
        doc = ezdxf.readfile(fpath)
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Erro ao reabrir DXF: {exc}'}), 500

    pts = _dxf_extract_points(doc.modelspace(), layer_name=layer)
    if not pts:
        return jsonify({'success': True, 'points': [], 'centroid': None, 'bbox': None})

    xs = [p['x'] for p in pts]
    ys = [p['y'] for p in pts]
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    bbox = {'minx': min(xs), 'maxx': max(xs), 'miny': min(ys), 'maxy': max(ys)}

    return jsonify({
        'success': True,
        'count': len(pts),
        'points': pts,
        'centroid': {'x': cx, 'y': cy},
        'bbox': bbox
    })


@app.route('/dxf/geocode', methods=['POST'])
@login_required
def dxf_geocode():
    """Geocodifica um endereço usando Nominatim (proxy server-side para evitar CORS)."""
    payload = request.get_json(silent=True) or {}
    query = (payload.get('query') or '').strip()
    if not query:
        return jsonify({'success': False, 'message': 'Endereço vazio.'}), 400
    try:
        import urllib.parse
        import urllib.request
        url = ('https://nominatim.openstreetmap.org/search?format=json&limit=5&addressdetails=1&q='
               + urllib.parse.quote(query))
        req = urllib.request.Request(url, headers={
            'User-Agent': 'mapas_projetos/1.0',
            'Accept': 'application/json'
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        results = [{
            'lat': float(r['lat']),
            'lon': float(r['lon']),
            'display_name': r.get('display_name', '')
        } for r in data]
        return jsonify({'success': True, 'results': results})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Erro ao geocodificar: {exc}'}), 500


# ================================================================

if MONITOR_DATA_ON_START:
    iniciar_monitoramento_automatico()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5045)





