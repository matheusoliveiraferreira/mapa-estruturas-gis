"""
inspection_processor.py
-----------------------
Processa dados de inspeção de campo (dados_final.xlsx) cruzando com a base GISD
(postes_totais.xlsx) para detectar empresas em possível revelia.

Gera:
  - data/inspecao/inspecao.geojson   → GeoJSON para o mapa de inspeção
  - data/inspecao/resumo.json        → Resumo estatístico (por município / empresa)
  - database/inspecao.db             → SQLite com dados processados
"""

import os
import json
import ast
import re
import hashlib
import sqlite3
import logging
from datetime import datetime
from difflib import SequenceMatcher

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

# Threshold de distância para matching espacial (~15 metros em graus)
MATCH_THRESHOLD_DEG = 0.00015

# --------------- CONFIG ---------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARQUIVOS_DIR = os.path.join(BASE_DIR, 'ARQUIVOS')
MAPA_ESTRUTURAS_ARQUIVOS = os.path.join(
    os.path.dirname(BASE_DIR), 'MAPA_DE_ESTRUTURAS', 'ARQUIVOS'
)

DADOS_FINAL_PATH = os.path.join(MAPA_ESTRUTURAS_ARQUIVOS, 'dados_final.xlsx')
POSTES_TOTAIS_PATH = os.path.join(ARQUIVOS_DIR, 'postes_totais.xlsx')

INSPECAO_DIR = os.path.join(BASE_DIR, 'data', 'inspecao')
INSPECAO_DB = os.path.join(BASE_DIR, 'database', 'inspecao.db')

logger = logging.getLogger('inspection_processor')
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

# --------------- EMPRESA NAME NORMALIZATION ---------------

# Mapeamento de nomes conhecidos para normalização
EMPRESA_ALIASES = {
    'VIVO': ['VIVO', 'VIVVO', 'TELEFONICA', 'TELEFÔNICA', 'VIVO TELEFONICA'],
    'CLARO': ['CLARO', 'CLARRO', 'NET CLARO', 'CLARO NET'],
    'TIM': ['TIM', 'TIMM'],
    'OI': ['OI', 'OII', 'TELEMAR'],
    'NET INFINITO': ['NET INFINITO', 'NETINFINITO', 'NET  INFINITO'],
    'ONE CENTER': ['ONE CENTER', 'ONECENTER', 'ONE  CENTER'],
    'ZAAZ': ['ZAAZ', 'ZAAAZ', 'ZAZ'],
    'LPNET': ['LPNET', 'LP NET', 'LPPNET'],
    'NETSTYLE': ['NETSTYLE', 'NET STYLE', 'NETESTYLE'],
    'FASTERNET': ['FASTERNET', 'FASTER NET', 'FASTERNETT'],
    'ALGAR': ['ALGAR', 'ALGGAR'],
    'DESKTOP': ['DESKTOP', 'DESKTOPP'],
    'BRISANET': ['BRISANET', 'BRISA NET'],
    'COPEL': ['COPEL', 'COPELL'],
    'AMERICANET': ['AMERICANET', 'AMERICA NET'],
    'MOB TELECOM': ['MOB TELECOM', 'MOB', 'MOBTELECOM'],
    'UNIFIQUE': ['UNIFIQUE', 'UNIFIQE'],
    'LIGGA': ['LIGGA', 'LIGA'],
    'SUMICITY': ['SUMICITY', 'SUMI CITY'],
    'V.TAL': ['V.TAL', 'VTAL', 'V TAL'],
}

# Constrói lookup reverso: alias → nome canônico
_ALIAS_LOOKUP = {}
for canonical, aliases in EMPRESA_ALIASES.items():
    for alias in aliases:
        _ALIAS_LOOKUP[alias.upper().strip()] = canonical


# Cache de normalização para evitar fuzzy matching repetido
_NORM_CACHE = {}


def normalizar_nome_empresa(nome_raw: str) -> str:
    """
    Normaliza o nome de uma empresa usando:
      1. Cache de resultados anteriores
      2. Lookup direto de aliases conhecidos
      3. Fuzzy matching (SequenceMatcher) com threshold de 0.80
    """
    if not nome_raw or not isinstance(nome_raw, str):
        return ''
    
    nome = nome_raw.upper().strip()
    nome = re.sub(r'\s+', ' ', nome)
    
    if not nome:
        return ''
    
    # 0) Cache hit
    if nome in _NORM_CACHE:
        return _NORM_CACHE[nome]
    
    # 1) Lookup direto
    if nome in _ALIAS_LOOKUP:
        _NORM_CACHE[nome] = _ALIAS_LOOKUP[nome]
        return _ALIAS_LOOKUP[nome]
    
    # 2) Fuzzy matching contra todos os aliases
    melhor_score = 0.0
    melhor_match = nome  # fallback: retorna o nome original (uppercased)
    
    for alias, canonical in _ALIAS_LOOKUP.items():
        score = SequenceMatcher(None, nome, alias).ratio()
        if score > melhor_score:
            melhor_score = score
            melhor_match = canonical
    
    resultado = melhor_match if melhor_score >= 0.80 else nome
    _NORM_CACHE[nome] = resultado
    return resultado


def parse_empresas_encontradas(valor) -> list:
    """Converte o campo EMPRESAS_ENCONTRADAS (string de lista Python) em lista real."""
    if isinstance(valor, list):
        return [e.strip().upper() for e in valor if e and str(e).strip()]
    if isinstance(valor, str):
        valor = valor.strip()
        if valor.startswith('['):
            try:
                parsed = ast.literal_eval(valor)
                if isinstance(parsed, list):
                    return [str(e).strip().upper() for e in parsed if e and str(e).strip()]
            except (ValueError, SyntaxError):
                pass
        # Tenta split por vírgula
        return [e.strip().upper() for e in valor.split(',') if e.strip()]
    return []


def parse_ocupantes_gisd(valor) -> list:
    """Converte o campo Ocupantes do GISD em lista de empresas."""
    if not valor or (isinstance(valor, float) and pd.isna(valor)):
        return []
    valor = str(valor).strip()
    if not valor:
        return []
    return [e.strip().upper() for e in valor.split(',') if e.strip()]


# --------------- DATA LOADING ---------------

def carregar_dados_final() -> pd.DataFrame:
    """Carrega dados_final.xlsx com inspeções de campo."""
    if not os.path.exists(DADOS_FINAL_PATH):
        logger.error(f"Arquivo não encontrado: {DADOS_FINAL_PATH}")
        return pd.DataFrame()
    
    logger.info(f"Carregando dados_final.xlsx de {DADOS_FINAL_PATH}...")
    df = pd.read_excel(DADOS_FINAL_PATH)
    logger.info(f"  → {len(df)} registros carregados")
    
    # Garante tipos corretos
    df['ID'] = df['ID'].astype(str)
    df['EMPRESAS_ENCONTRADAS'] = df['EMPRESAS_ENCONTRADAS'].apply(parse_empresas_encontradas)
    df['NM_MUNICIPIO'] = df['NM_MUNICIPIO'].fillna('').str.upper().str.strip()
    df['LATITUDE'] = pd.to_numeric(df['LATITUDE'], errors='coerce')
    df['LONGITUDE'] = pd.to_numeric(df['LONGITUDE'], errors='coerce')
    
    return df


def _extrair_coords_localizacao(loc_str):
    """Extrai [lat, lon] do campo localizacao JSON do GISD."""
    if not loc_str or (isinstance(loc_str, float) and pd.isna(loc_str)):
        return None, None
    try:
        obj = json.loads(str(loc_str))
        coords = obj.get('coordinates', [])
        if len(coords) >= 2:
            lon, lat = float(coords[0]), float(coords[1])
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return lat, lon
    except (json.JSONDecodeError, ValueError, TypeError):
        pass
    return None, None


def carregar_postes_gisd() -> pd.DataFrame:
    """Carrega postes_totais.xlsx (base GISD com empresas aprovadas) e extrai coordenadas."""
    if not os.path.exists(POSTES_TOTAIS_PATH):
        logger.error(f"Arquivo não encontrado: {POSTES_TOTAIS_PATH}")
        return pd.DataFrame()
    
    logger.info(f"Carregando postes_totais.xlsx de {POSTES_TOTAIS_PATH}...")
    cols = ['Id', 'Ocupantes', 'EMPRESAS_OCUPANTES_STR', 'ATIVIDADE', 'MUNICÍPIO', 'localizacao']
    df = pd.read_excel(POSTES_TOTAIS_PATH, usecols=cols)
    logger.info(f"  → {len(df)} registros carregados")
    
    df['Id'] = df['Id'].astype(str)
    df['MUNICÍPIO'] = df['MUNICÍPIO'].fillna('').str.upper().str.strip()
    
    # Extrai lat/lon do campo localizacao JSON
    logger.info("Extraindo coordenadas do GISD...")
    coords = df['localizacao'].apply(_extrair_coords_localizacao)
    df['lat_gisd'] = coords.apply(lambda x: x[0])
    df['lon_gisd'] = coords.apply(lambda x: x[1])
    
    valid = df['lat_gisd'].notna() & df['lon_gisd'].notna()
    logger.info(f"  → {valid.sum()} postes GISD com coordenadas válidas")
    
    return df


# --------------- CORE PROCESSING ---------------

def processar_inspecao() -> dict:
    """
    Processa os dados de inspeção cruzando com a base GISD.
    
    Retorna dict com:
      - 'pontos': lista de dicts com dados processados por ponto
      - 'resumo_municipio': dict {municipio: {total, ok, revelia}}
      - 'resumo_empresa': dict {empresa: {total_encontrada, total_revelia}}
      - 'empresas_encontradas_unicas': lista de todas as empresas encontradas
    """
    df_inspecao = carregar_dados_final()
    df_gisd = carregar_postes_gisd()
    
    if df_inspecao.empty:
        logger.error("Dados de inspeção vazios!")
        return {'pontos': [], 'resumo_municipio': {}, 'resumo_empresa': {}, 'empresas_encontradas_unicas': []}
    
    # --- 1) NORMALIZA NOMES ÚNICOS DO GISD ---
    logger.info("Normalizando nomes de empresas do GISD...")
    
    all_occ_raw = set()
    for val in df_gisd['Ocupantes'].dropna().unique():
        for part in str(val).split(','):
            nome = part.strip().upper()
            if nome:
                all_occ_raw.add(nome)
    
    logger.info(f"  → {len(all_occ_raw)} nomes únicos de ocupantes no GISD")
    
    nome_norm_map = {}
    for nome in all_occ_raw:
        nome_norm_map[nome] = normalizar_nome_empresa(nome)
    
    # --- 2) CONSTRÓI KDTree ESPACIAL DO GISD ---
    logger.info("Construindo índice espacial (KDTree) dos postes GISD...")
    
    # Filtra GISD com coordenadas válidas E ocupantes
    df_gisd_valid = df_gisd[
        df_gisd['lat_gisd'].notna() &
        df_gisd['lon_gisd'].notna() &
        df_gisd['Ocupantes'].notna() &
        (df_gisd['Ocupantes'] != '')
    ].copy()
    
    logger.info(f"  → {len(df_gisd_valid)} postes GISD com coordenadas + ocupantes")
    
    # Pré-processa empresas aprovadas por índice no array
    gisd_coords = np.column_stack([
        df_gisd_valid['lat_gisd'].values,
        df_gisd_valid['lon_gisd'].values
    ])
    gisd_tree = cKDTree(gisd_coords)
    
    # Array paralelo: empresas aprovadas normalizadas por posição
    gisd_aprovadas_arr = []
    for ocupantes_str in df_gisd_valid['Ocupantes'].values:
        aprovadas_norm = set()
        for part in str(ocupantes_str).split(','):
            nome = part.strip().upper()
            if nome and nome in nome_norm_map:
                norm = nome_norm_map[nome]
                if norm:
                    aprovadas_norm.add(norm)
        gisd_aprovadas_arr.append(aprovadas_norm)
    
    logger.info(f"  → KDTree construído com {len(gisd_coords)} pontos")
    
    # --- 3) AGREGA INSPEÇÕES POR POSTE ---
    logger.info("Agrupando inspeções por poste...")
    
    df_first = df_inspecao.drop_duplicates(subset='ID', keep='first')
    
    empresas_por_poste = {}
    for pole_id, emp_list in zip(df_inspecao['ID'], df_inspecao['EMPRESAS_ENCONTRADAS']):
        if pole_id not in empresas_por_poste:
            empresas_por_poste[pole_id] = set()
        for emp in emp_list:
            empresas_por_poste[pole_id].add(emp)
    
    logger.info(f"  → {len(empresas_por_poste)} postes inspecionados únicos")
    
    # --- 4) MATCHING ESPACIAL + DETECÇÃO DE REVELIA ---
    logger.info(f"Matching espacial (threshold={MATCH_THRESHOLD_DEG} graus ~15m)...")
    
    # Prepara coordenadas de inspeção para query em batch
    insp_ids = df_first['ID'].values
    insp_lats = df_first['LATITUDE'].values
    insp_lons = df_first['LONGITUDE'].values
    insp_muns = df_first['NM_MUNICIPIO'].values
    insp_emps = df_first['EMPRESA'].values if 'EMPRESA' in df_first.columns else [''] * len(df_first)
    insp_coms = df_first['COMENTARIO'].values if 'COMENTARIO' in df_first.columns else [''] * len(df_first)
    insp_pts = df_first['PONTO'].values if 'PONTO' in df_first.columns else [''] * len(df_first)
    
    # Filtra pontos de inspeção com coordenadas válidas
    valid_mask = ~(np.isnan(insp_lats) | np.isnan(insp_lons) | (insp_lats == 0) | (insp_lons == 0))
    valid_idx = np.where(valid_mask)[0]
    
    insp_coords_valid = np.column_stack([insp_lats[valid_idx], insp_lons[valid_idx]])
    
    # Query KDTree em batch: encontra o poste GISD mais próximo de cada ponto de inspeção
    distances, indices = gisd_tree.query(insp_coords_valid)
    
    matched_count = 0
    unmatched_count = 0
    
    pontos_processados = []
    resumo_municipio = {}
    resumo_empresa = {}
    todas_empresas = set()
    
    for i, orig_i in enumerate(valid_idx):
        pole_id = str(insp_ids[orig_i])
        lat = float(insp_lats[orig_i])
        lon = float(insp_lons[orig_i])
        mun = str(insp_muns[orig_i]) if pd.notna(insp_muns[orig_i]) else ''
        
        # Normaliza empresas encontradas em campo
        encontradas_raw = empresas_por_poste.get(pole_id, set())
        encontradas_norm = set()
        for emp_raw in encontradas_raw:
            norm = normalizar_nome_empresa(emp_raw)
            if norm:
                encontradas_norm.add(norm)
                todas_empresas.add(norm)
        
        # Busca empresas aprovadas via matching espacial
        dist = distances[i]
        idx = indices[i]
        
        if dist <= MATCH_THRESHOLD_DEG:
            aprovadas = gisd_aprovadas_arr[idx]
            sem_dados_gisd = False
            matched_count += 1
        else:
            aprovadas = set()
            sem_dados_gisd = True
            unmatched_count += 1
        
        # Detecta revelia: empresas encontradas que NÃO estão aprovadas
        if aprovadas:
            revelia = encontradas_norm - aprovadas
        else:
            # Sem dados GISD → todas encontradas são possível revelia
            revelia = encontradas_norm if encontradas_norm else set()
        
        tem_revelia = len(revelia) > 0
        status = 'revelia' if tem_revelia else 'ok'
        
        ponto = {
            'id': pole_id,
            'latitude': lat,
            'longitude': lon,
            'municipio': mun,
            'ponto': str(insp_pts[orig_i]) if pd.notna(insp_pts[orig_i]) else '',
            'empresa_inspecao': str(insp_emps[orig_i]) if pd.notna(insp_emps[orig_i]) else '',
            'comentario': str(insp_coms[orig_i])[:500] if pd.notna(insp_coms[orig_i]) else '',
            'empresas_encontradas': sorted(encontradas_norm),
            'empresas_aprovadas': sorted(aprovadas),
            'empresas_revelia': sorted(revelia),
            'status': status,
            'tem_revelia': tem_revelia,
            'sem_dados_gisd': sem_dados_gisd,
            'qtd_encontradas': len(encontradas_norm),
            'qtd_aprovadas': len(aprovadas),
            'qtd_revelia': len(revelia),
        }
        pontos_processados.append(ponto)
        
        # Atualiza resumo por município
        if mun not in resumo_municipio:
            resumo_municipio[mun] = {'total': 0, 'ok': 0, 'revelia': 0}
        resumo_municipio[mun]['total'] += 1
        if tem_revelia:
            resumo_municipio[mun]['revelia'] += 1
        else:
            resumo_municipio[mun]['ok'] += 1
        
        # Atualiza resumo por empresa (encontradas)
        for emp in encontradas_norm:
            if emp not in resumo_empresa:
                resumo_empresa[emp] = {'total_encontrada': 0, 'total_revelia': 0, 'total_aprovada': 0}
            resumo_empresa[emp]['total_encontrada'] += 1
            if emp in revelia:
                resumo_empresa[emp]['total_revelia'] += 1
        
        # Marca aprovadas
        for emp in aprovadas:
            if emp not in resumo_empresa:
                resumo_empresa[emp] = {'total_encontrada': 0, 'total_revelia': 0, 'total_aprovada': 0}
            resumo_empresa[emp]['total_aprovada'] += 1
    
    logger.info(f"  → {matched_count} pontos com match espacial no GISD")
    logger.info(f"  → {unmatched_count} pontos sem match (sem dados GISD próximo)")
    logger.info(f"  → {len(pontos_processados)} pontos processados")
    logger.info(f"  → {sum(1 for p in pontos_processados if p['tem_revelia'])} com possível revelia")
    logger.info(f"  → {len(todas_empresas)} empresas únicas encontradas")
    
    return {
        'pontos': pontos_processados,
        'resumo_municipio': resumo_municipio,
        'resumo_empresa': resumo_empresa,
        'empresas_encontradas_unicas': sorted(todas_empresas),
    }


# --------------- OUTPUT GENERATORS ---------------

def gerar_geojson(pontos: list) -> dict:
    """Gera GeoJSON FeatureCollection a partir dos pontos processados."""
    features = []
    for p in pontos:
        feature = {
            'type': 'Feature',
            'geometry': {
                'type': 'Point',
                'coordinates': [p['longitude'], p['latitude']]
            },
            'properties': {
                'id': p['id'],
                'municipio': p['municipio'],
                'ponto': p['ponto'],
                'status': p['status'],
                'tem_revelia': p['tem_revelia'],
                'empresas_encontradas': ', '.join(p['empresas_encontradas']),
                'empresas_aprovadas': ', '.join(p['empresas_aprovadas']),
                'empresas_revelia': ', '.join(p['empresas_revelia']),
                'qtd_encontradas': p['qtd_encontradas'],
                'qtd_aprovadas': p['qtd_aprovadas'],
                'qtd_revelia': p['qtd_revelia'],
                'empresa_inspecao': p['empresa_inspecao'],
                'sem_dados_gisd': p['sem_dados_gisd'],
            }
        }
        features.append(feature)
    
    return {
        'type': 'FeatureCollection',
        'features': features
    }


def salvar_no_sqlite(pontos: list, resumo_municipio: dict, resumo_empresa: dict):
    """Salva dados processados no SQLite para consulta rápida."""
    os.makedirs(os.path.dirname(INSPECAO_DB), exist_ok=True)
    
    conn = sqlite3.connect(INSPECAO_DB)
    conn.execute("PRAGMA journal_mode=WAL")
    
    conn.executescript('''
        DROP TABLE IF EXISTS inspecao_pontos;
        DROP TABLE IF EXISTS inspecao_resumo_municipio;
        DROP TABLE IF EXISTS inspecao_resumo_empresa;
        DROP TABLE IF EXISTS inspecao_meta;
        
        CREATE TABLE inspecao_pontos (
            id TEXT PRIMARY KEY,
            latitude REAL,
            longitude REAL,
            municipio TEXT,
            ponto TEXT,
            status TEXT,
            tem_revelia INTEGER,
            empresas_encontradas TEXT,
            empresas_aprovadas TEXT,
            empresas_revelia TEXT,
            qtd_encontradas INTEGER,
            qtd_aprovadas INTEGER,
            qtd_revelia INTEGER,
            empresa_inspecao TEXT,
            comentario TEXT,
            sem_dados_gisd INTEGER
        );
        CREATE INDEX idx_insp_municipio ON inspecao_pontos(municipio);
        CREATE INDEX idx_insp_status ON inspecao_pontos(status);
        
        CREATE TABLE inspecao_resumo_municipio (
            municipio TEXT PRIMARY KEY,
            total INTEGER,
            ok INTEGER,
            revelia INTEGER
        );
        
        CREATE TABLE inspecao_resumo_empresa (
            empresa TEXT PRIMARY KEY,
            total_encontrada INTEGER,
            total_revelia INTEGER,
            total_aprovada INTEGER
        );
        
        CREATE TABLE inspecao_meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    ''')
    
    # Insere pontos
    for p in pontos:
        conn.execute('''
            INSERT OR REPLACE INTO inspecao_pontos
            (id, latitude, longitude, municipio, ponto, status, tem_revelia,
             empresas_encontradas, empresas_aprovadas, empresas_revelia,
             qtd_encontradas, qtd_aprovadas, qtd_revelia, empresa_inspecao,
             comentario, sem_dados_gisd)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            p['id'], p['latitude'], p['longitude'], p['municipio'],
            p['ponto'], p['status'], int(p['tem_revelia']),
            ', '.join(p['empresas_encontradas']),
            ', '.join(p['empresas_aprovadas']),
            ', '.join(p['empresas_revelia']),
            p['qtd_encontradas'], p['qtd_aprovadas'], p['qtd_revelia'],
            p['empresa_inspecao'], p.get('comentario', ''),
            int(p.get('sem_dados_gisd', False))
        ))
    
    # Insere resumo por município
    for mun, stats in resumo_municipio.items():
        conn.execute('''
            INSERT OR REPLACE INTO inspecao_resumo_municipio (municipio, total, ok, revelia)
            VALUES (?,?,?,?)
        ''', (mun, stats['total'], stats['ok'], stats['revelia']))
    
    # Insere resumo por empresa
    for emp, stats in resumo_empresa.items():
        conn.execute('''
            INSERT OR REPLACE INTO inspecao_resumo_empresa
            (empresa, total_encontrada, total_revelia, total_aprovada)
            VALUES (?,?,?,?)
        ''', (emp, stats['total_encontrada'], stats['total_revelia'], stats['total_aprovada']))
    
    # Meta
    conn.execute("INSERT OR REPLACE INTO inspecao_meta (key, value) VALUES ('last_update', ?)",
                 (datetime.now().isoformat(),))
    conn.execute("INSERT OR REPLACE INTO inspecao_meta (key, value) VALUES ('total_pontos', ?)",
                 (str(len(pontos)),))
    
    conn.commit()
    conn.close()
    logger.info(f"SQLite salvo em {INSPECAO_DB}")


def executar_processamento():
    """Executa o pipeline completo de processamento de inspeções."""
    logger.info("=" * 60)
    logger.info("INICIANDO PROCESSAMENTO DE INSPEÇÕES")
    logger.info("=" * 60)
    
    resultado = processar_inspecao()
    
    if not resultado['pontos']:
        logger.error("Nenhum ponto processado! Verifique os arquivos de entrada.")
        return resultado
    
    # Cria diretório de saída
    os.makedirs(INSPECAO_DIR, exist_ok=True)
    
    # Gera e salva GeoJSON
    geojson = gerar_geojson(resultado['pontos'])
    geojson_path = os.path.join(INSPECAO_DIR, 'inspecao.geojson')
    with open(geojson_path, 'w', encoding='utf-8') as f:
        json.dump(geojson, f, ensure_ascii=False)
    logger.info(f"GeoJSON salvo em {geojson_path} ({len(geojson['features'])} features)")
    
    # Gera e salva resumo JSON
    resumo = {
        'last_update': datetime.now().isoformat(),
        'total_pontos': len(resultado['pontos']),
        'total_ok': sum(1 for p in resultado['pontos'] if not p['tem_revelia']),
        'total_revelia': sum(1 for p in resultado['pontos'] if p['tem_revelia']),
        'municipios': resultado['resumo_municipio'],
        'empresas': resultado['resumo_empresa'],
        'empresas_encontradas_unicas': resultado['empresas_encontradas_unicas'],
    }
    resumo_path = os.path.join(INSPECAO_DIR, 'resumo.json')
    with open(resumo_path, 'w', encoding='utf-8') as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)
    logger.info(f"Resumo salvo em {resumo_path}")
    
    # Salva no SQLite
    salvar_no_sqlite(resultado['pontos'], resultado['resumo_municipio'], resultado['resumo_empresa'])
    
    logger.info("=" * 60)
    logger.info(f"PROCESSAMENTO CONCLUÍDO: {len(resultado['pontos'])} pontos")
    logger.info(f"  OK: {resumo['total_ok']} | Revelia: {resumo['total_revelia']}")
    logger.info("=" * 60)
    
    return resultado


if __name__ == '__main__':
    executar_processamento()
