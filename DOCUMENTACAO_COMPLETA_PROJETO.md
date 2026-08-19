# 📋 Documentação Completa do Projeto - Sistema de Mapa de Estruturas Elétricas

## 📌 Índice
1. [Visão Geral do Projeto](#visão-geral-do-projeto)
2. [Arquitetura do Sistema](#arquitetura-do-sistema)
3. [Tecnologias Utilizadas](#tecnologias-utilizadas)
4. [Estrutura de Diretórios](#estrutura-de-diretórios)
5. [Funcionalidades Principais](#funcionalidades-principais)
6. [Fluxo de Dados](#fluxo-de-dados)
7. [Módulos e Componentes](#módulos-e-componentes)
8. [Sistema de Autenticação](#sistema-de-autenticação)
9. [Processamento de Dados](#processamento-de-dados)
10. [Sistema de Backup](#sistema-de-backup)
11. [Interface Web](#interface-web)
12. [API e Integrações](#api-e-integrações)
13. [Instalação e Configuração](#instalação-e-configuração)
14. [Uso do Sistema](#uso-do-sistema)
15. [Manutenção e Troubleshooting](#manutenção-e-troubleshooting)

---

## 🎯 Visão Geral do Projeto

### Descrição
O **Sistema de Mapa de Estruturas Elétricas** é uma aplicação web completa desenvolvida para gerenciar, visualizar e analisar dados de infraestrutura elétrica, incluindo postes, transformadores, chaves e religadores automáticos (RAs). O sistema oferece visualização geográfica interativa, controle de acesso por usuários, processamento automatizado de dados e sistema robusto de backup.

### Objetivo
Centralizar e facilitar o acesso a informações sobre estruturas elétricas distribuídas por diversos municípios, permitindo:
- Visualização geográfica em mapas interativos
- Filtragem por município, empresa e status
- Gerenciamento de equipamentos e infraestrutura
- Controle de acesso e auditoria de atividades
- Exportação de dados para análise externa
- Backup automático e validação de integridade

### Público-Alvo
- Engenheiros e técnicos de infraestrutura elétrica
- Gestores de operação e manutenção
- Administradores de sistema
- Analistas de dados

---

## 🏗️ Arquitetura do Sistema

### Modelo de Arquitetura
O sistema segue uma arquitetura **MVC (Model-View-Controller)** com componentes adicionais:

```
┌─────────────────────────────────────────────────────────┐
│                    CAMADA DE APRESENTAÇÃO                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   HTML/CSS   │  │  JavaScript  │  │   Bootstrap  │  │
│  │  Templates   │  │   (Leaflet)  │  │     UI       │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                           ↕
┌─────────────────────────────────────────────────────────┐
│                   CAMADA DE APLICAÇÃO                    │
│  ┌──────────────────────────────────────────────────┐  │
│  │              Flask Web Framework                  │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐ │  │
│  │  │   Rotas    │  │ Controle de│  │  Sessões   │ │  │
│  │  │    HTTP    │  │   Acesso   │  │  Seguras   │ │  │
│  │  └────────────┘  └────────────┘  └────────────┘ │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                           ↕
┌─────────────────────────────────────────────────────────┐
│                   CAMADA DE NEGÓCIO                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Processador  │  │   Gerador    │  │   Sistema    │  │
│  │  de Dados    │  │   de Mapas   │  │  de Backup   │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                           ↕
┌─────────────────────────────────────────────────────────┐
│                   CAMADA DE DADOS                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   SQLite     │  │    Excel     │  │     JSON     │  │
│  │   Database   │  │    Files     │  │    Cache     │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Componentes Principais

1. **Frontend (Apresentação)**
   - Templates HTML com Jinja2
   - CSS/Bootstrap para estilização
   - JavaScript para interatividade
   - Bibliotecas de mapas (Folium, Leaflet, MapLibre, OpenLayers)

2. **Backend (Aplicação)**
   - Flask como framework web
   - Sistema de rotas e controllers
   - Middleware de autenticação
   - Gerenciamento de sessões

3. **Lógica de Negócio**
   - Processamento de dados geoespaciais
   - Geração de mapas interativos
   - Sistema de backup automatizado
   - Validação de dados

4. **Persistência de Dados**
   - SQLite para dados estruturados
   - Arquivos Excel como fonte de dados
   - JSON para cache e dados processados
   - Sistema de arquivos para backups

---

## 💻 Tecnologias Utilizadas

### Backend

#### Framework Web
- **Flask 2.3.3** - Framework web Python minimalista e flexível
  - `flask` - Core do framework
  - `flask-login` - Gerenciamento de sessões de usuário
  - `werkzeug` - Utilitários WSGI (hash de senhas, segurança)

#### Banco de Dados
- **SQLite3** - Banco de dados relacional embutido
  - Leve e sem necessidade de servidor
  - Ideal para aplicações de médio porte
  - Suporte nativo no Python

#### Processamento de Dados
- **Pandas 2.0.3** - Manipulação e análise de dados
  - Leitura de arquivos Excel
  - Transformação e limpeza de dados
  - Agregações e estatísticas
- **GeoPandas** - Extensão do Pandas para dados geoespaciais
  - Manipulação de geometrias
  - Operações espaciais
  - Conversão entre formatos geográficos
- **Shapely** - Manipulação de geometrias
  - Criação de pontos, linhas e polígonos
  - Operações geométricas

#### Visualização de Mapas
- **Folium** - Geração de mapas interativos
  - Baseado em Leaflet.js
  - Suporte a múltiplas camadas
  - Plugins para funcionalidades extras
- **Leaflet.js** - Biblioteca JavaScript para mapas
- **MapLibre GL JS** - Renderização de mapas vetoriais
- **OpenLayers** - Framework JavaScript para mapas

#### Geoespacial
- **Mercantile** - Manipulação de tiles de mapas
- **Mapbox Vector Tile** - Processamento de tiles vetoriais
- **Geobuf** - Formato binário para dados geográficos

#### Agendamento e Monitoramento
- **Schedule** - Agendamento de tarefas
  - Backups automáticos
  - Validações periódicas
  - Limpeza de arquivos antigos
- **Watchdog** - Monitoramento de sistema de arquivos
  - Detecção de mudanças em arquivos
  - Triggers automáticos

#### Utilitários
- **OpenPyXL** - Leitura/escrita de arquivos Excel (.xlsx)
- **XlsxWriter** - Criação de arquivos Excel com formatação
- **Hashlib** - Funções de hash criptográfico
- **Threading** - Processamento paralelo
- **Logging** - Sistema de logs

### Frontend

#### Frameworks CSS
- **Bootstrap 5** - Framework CSS responsivo
  - Grid system
  - Componentes UI
  - Utilitários de estilização

#### JavaScript
- **jQuery** - Manipulação DOM e AJAX
- **Leaflet.js** - Mapas interativos
- **MapLibre GL JS** - Mapas vetoriais 3D
- **OpenLayers** - Mapas avançados
- **Chart.js** (potencial) - Gráficos e visualizações

#### Template Engine
- **Jinja2** - Motor de templates Python
  - Herança de templates
  - Filtros e macros
  - Controle de fluxo

### Infraestrutura

#### Servidor Web
- **Gunicorn** (produção) - Servidor WSGI Python
- **Waitress** (Windows) - Servidor WSGI puro Python
- **Flask Development Server** (desenvolvimento)

#### Sistema Operacional
- **Windows** - Ambiente principal
- **Linux** - Suporte via scripts shell

#### Controle de Versão
- **Git** - Sistema de controle de versão

---

## 📁 Estrutura de Diretórios

```
mapa_estruturas/
│
├── 📂 ARQUIVOS/                          # Arquivos de dados fonte
│   └── postes_totais_atualizado.xlsx    # Planilha principal de postes
│
├── 📂 EQUIPAMENTOS/                      # Dados de equipamentos
│   ├── transformadores.xlsx
│   ├── chaves.xlsx
│   └── religadores.xlsx
│
├── 📂 database/                          # Banco de dados
│   ├── mapa_login.db                    # SQLite database
│   └── init_db.py                       # Script de inicialização
│
├── 📂 data/                              # Dados processados
│   ├── json/                            # Cache JSON por município
│   │   ├── objetos/                     # Equipamentos processados
│   │   ├── sorocaba.json
│   │   └── [outros_municipios].json
│   ├── geojson/                         # Dados em formato GeoJSON
│   └── pbf/                             # Protocol Buffer files
│
├── 📂 static/                            # Arquivos estáticos
│   ├── exports/                         # Arquivos exportados
│   ├── images/                          # Imagens e logos
│   ├── js/                              # JavaScript customizado
│   ├── maps/                            # Mapas pré-gerados
│   ├── tiles/                           # Tiles de mapa
│   └── style.css                        # Estilos customizados
│
├── 📂 templates/                         # Templates HTML
│   ├── admin/                           # Templates administrativos
│   ├── base.html                        # Template base
│   ├── login.html                       # Página de login
│   ├── dashboard.html                   # Dashboard principal
│   ├── admin.html                       # Painel admin
│   ├── admin_users.html                 # Gerenciamento de usuários
│   ├── data_management.html             # Gerenciamento de dados
│   ├── maplibre_map.html                # Mapa MapLibre
│   └── openlayers_map.html              # Mapa OpenLayers
│
├── 📂 scripts/                           # Scripts auxiliares
│   └── vendor/                          # Dependências vendorizadas
│
├── 📂 backups/                           # Backups automáticos
│   └── [backups_datados]
│
├── 📂 arquivos_gerados/                  # Arquivos temporários
│
├── 📄 app.py                             # Aplicação principal Flask
├── 📄 data_processor.py                  # Processador de dados
├── 📄 map_generator.py                   # Gerador de mapas
├── 📄 backup_scheduler.py                # Sistema de backup
├── 📄 processar_objetos.py               # Processador de equipamentos
├── 📄 start_backup_service.py            # Serviço de backup
├── 📄 run.py                             # Script de execução
├── 📄 wsgi.py                            # Configuração WSGI
├── 📄 setup.py                           # Setup da aplicação
├── 📄 installer.py                       # Instalador automatizado
│
├── 📄 api_config.json                    # Configuração de API
├── 📄 Iniciar_Mapa_Estruturas.bat       # Atalho de inicialização
├── 📄 install.bat                        # Instalador Windows
├── 📄 install.sh                         # Instalador Linux
│
├── 📄 README.md                          # Documentação básica
├── 📄 DOCUMENTACAO_SISTEMA.md            # Documentação do sistema
├── 📄 GUIA_INSTALACAO.md                 # Guia de instalação
├── 📄 GUIA_USUARIO.md                    # Guia do usuário
├── 📄 INTEGRACAO_API_GUIA.md             # Guia de integração API
└── 📄 DOCUMENTACAO_COMPLETA_PROJETO.md   # Este documento
```

---

## ⚙️ Funcionalidades Principais

### 1. 🗺️ Visualização Geográfica

#### Mapas Interativos
- **Múltiplas bibliotecas de mapas**:
  - Folium (padrão) - Mapas estáticos e interativos
  - MapLibre GL - Mapas vetoriais com renderização 3D
  - OpenLayers - Mapas avançados com múltiplas camadas
  
- **Recursos de mapa**:
  - Zoom e pan
  - Geocodificação (busca de endereços)
  - Medição de distâncias
  - Filtros por tags
  - Popups informativos
  - Legendas de cores

#### Visualização de Estruturas
- **Postes**: Marcadores coloridos por status
  - 🟢 Verde: Disponível
  - 🟡 Amarelo: Possível disponível
  - 🔴 Vermelho: Indisponível
  - 🟣 Roxo: Particular

- **Equipamentos**:
  - 🔷 Transformadores
  - 🔶 Chaves fusível
  - 🔸 Chaves faca
  - ⚡ Religadores automáticos (RAs)

### 2. 🔍 Filtros e Buscas

#### Filtros Disponíveis
- **Por Município**: Seleção de cidade específica
- **Por Empresa**: Filtro por concessionária
- **Por Status**: Disponibilidade do poste
- **Por Tipo de Equipamento**: Transformadores, chaves, RAs
- **Combinação de Filtros**: Múltiplos filtros simultâneos

#### Sistema de Busca
- Busca por ID de estrutura
- Busca por coordenadas
- Busca por endereço (geocoding)

### 3. 👥 Sistema de Usuários

#### Níveis de Acesso
1. **Administrador**
   - Acesso total ao sistema
   - Gerenciamento de usuários
   - Upload e validação de dados
   - Gerenciamento de backups
   - Visualização de logs
   - Configurações do sistema

2. **Usuário Comum**
   - Visualização de mapas
   - Aplicação de filtros
   - Exportação de dados
   - Visualização de equipamentos

#### Funcionalidades de Usuário
- Login seguro com hash de senha (bcrypt)
- Sessões persistentes
- Log de atividades
- Controle de acesso por rotas
- Timeout de sessão

### 4. 📊 Processamento de Dados

#### Importação de Dados
- **Fonte**: Arquivos Excel (.xlsx)
- **Validação automática**:
  - Verificação de colunas obrigatórias
  - Validação de coordenadas geográficas
  - Detecção de dados duplicados
  - Verificação de integridade

#### Processamento
- **Normalização de dados**
- **Geocodificação de endereços**
- **Agregação por município**
- **Cálculo de estatísticas**
- **Geração de cache JSON**
- **Conversão para formatos geoespaciais**

#### Otimização
- Cache de dados processados
- Tiles pré-gerados para mapas
- Compressão de dados (GeoJSON → PBF)
- Indexação por município

### 5. 💾 Sistema de Backup

#### Backup Automático
- **Agendamento**: Diariamente às 02:00
- **Validação**: A cada hora
- **Limpeza**: Domingos às 01:00
- **Retenção**: 30 backups mais recentes

#### Backup Manual
- Criação sob demanda via interface
- Validação antes do backup
- Nomenclatura com timestamp
- Compressão opcional

#### Restauração
- Listagem de backups disponíveis
- Validação antes de restaurar
- Backup do estado atual antes de restaurar
- Rollback em caso de erro

### 6. 📤 Exportação de Dados

#### Formatos Suportados
- **Excel (.xlsx)**: Dados tabulares completos
- **CSV**: Dados simples para análise
- **JSON**: Dados estruturados
- **GeoJSON**: Dados geográficos
- **KML**: Para Google Earth
- **Shapefile**: Para GIS

#### Opções de Exportação
- Exportar dados filtrados
- Exportar município completo
- Exportar equipamentos específicos
- Exportar com metadados

### 7. 🔗 Integração com API Externa

#### API de Exportação
- **Configuração**: `api_config.json`
- **Base URL**: Configurável
- **Endpoints**:
  - Exportação de dados
  - Consulta de request_id
  - Status de processamento

#### Funcionalidades
- Exportação assíncrona
- Rastreamento de requisições
- Tratamento de erros
- Retry automático

---

## 🔄 Fluxo de Dados

### 1. Fluxo de Importação

```
┌─────────────────┐
│  Arquivo Excel  │
│  (Fonte)        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Validação     │
│   - Colunas     │
│   - Coordenadas │
│   - Integridade │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Processamento  │
│  - Normalização │
│  - Agregação    │
│  - Cache        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Armazenamento  │
│  - SQLite       │
│  - JSON Cache   │
│  - GeoJSON      │
└─────────────────┘
```

### 2. Fluxo de Visualização

```
┌─────────────────┐
│  Usuário        │
│  Seleciona      │
│  Filtros        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Backend        │
│  Processa       │
│  Requisição     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Cache JSON     │
│  Carrega Dados  │
│  do Município   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Gerador de     │
│  Mapas          │
│  Cria HTML      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Frontend       │
│  Renderiza      │
│  Mapa           │
└─────────────────┘
```

### 3. Fluxo de Backup

```
┌─────────────────┐
│  Scheduler      │
│  Trigger        │
│  (02:00)        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Validação      │
│  Arquivo Fonte  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Cópia          │
│  + Timestamp    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Verificação    │
│  Integridade    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Limpeza        │
│  Backups Antigos│
└─────────────────┘
```

---

## 🧩 Módulos e Componentes

### `app.py` - Aplicação Principal

**Responsabilidades**:
- Configuração do Flask
- Definição de rotas HTTP
- Gerenciamento de sessões
- Controle de acesso
- Renderização de templates

**Principais Rotas**:
```python
# Autenticação
GET  /                    # Página de login
POST /login               # Processar login
GET  /logout              # Logout

# Dashboard
GET  /dashboard           # Dashboard principal
POST /dashboard           # Gerar mapa com filtros

# Administração
GET  /admin               # Painel administrativo
GET  /admin/users         # Gerenciar usuários
POST /admin/add-user      # Adicionar usuário
GET  /admin/data-management  # Gerenciar dados

# API
POST /admin/upload        # Upload de arquivo
POST /admin/validate-data # Validar dados
POST /admin/create-backup # Criar backup
GET  /admin/backups       # Listar backups
POST /admin/restore/<id>  # Restaurar backup
GET  /export/<format>     # Exportar dados
```

### `data_processor.py` - Processador de Dados

**Responsabilidades**:
- Leitura de arquivos Excel
- Validação de dados
- Normalização de informações
- Agregação por município
- Geração de cache JSON
- Conversão de formatos geoespaciais
- Monitoramento de mudanças

**Principais Funções**:
```python
def processar_dados_excel()
    # Processa arquivo Excel principal

def validar_coordenadas(lat, lon)
    # Valida coordenadas geográficas

def gerar_cache_municipio(municipio)
    # Gera cache JSON para município

def converter_para_geojson(dados)
    # Converte dados para GeoJSON

def gerar_tiles_vetoriais()
    # Gera tiles vetoriais (PBF)
```

### `map_generator.py` - Gerador de Mapas

**Responsabilidades**:
- Criação de mapas Folium
- Adição de marcadores
- Configuração de popups
- Aplicação de filtros
- Geração de legendas
- Exportação de HTML

**Principais Funções**:
```python
def gerar_mapa(municipio, empresa)
    # Gera mapa com filtros

def adicionar_marcadores(mapa, dados)
    # Adiciona marcadores ao mapa

def criar_popup(estrutura)
    # Cria popup informativo

def adicionar_legenda(mapa)
    # Adiciona legenda de cores
```

### `backup_scheduler.py` - Sistema de Backup

**Responsabilidades**:
- Agendamento de backups
- Validação de arquivos
- Criação de cópias
- Restauração de dados
- Limpeza de backups antigos
- Logging de operações

**Classe Principal**:
```python
class BackupSystem:
    def __init__(data_file, backup_dir, max_backups)
    def create_backup()
    def validate_data_file()
    def restore_backup(backup_file)
    def cleanup_old_backups()
    def schedule_tasks()
```

### `processar_objetos.py` - Processador de Equipamentos

**Responsabilidades**:
- Leitura de planilhas de equipamentos
- Extração de coordenadas
- Normalização de dados
- Agregação por município
- Geração de JSON por tipo

**Classe Principal**:
```python
class ProcessadorObjetos:
    def processar_transformadores()
    def processar_chaves()
    def processar_religadores()
    def extrair_coordenadas()
    def gerar_json_municipio()
```

---

## 🔐 Sistema de Autenticação

### Estrutura de Usuários

**Tabela `users`**:
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,        -- Hash bcrypt
    name TEXT NOT NULL,
    role TEXT NOT NULL             -- 'admin' ou 'user'
)
```

### Fluxo de Autenticação

1. **Login**:
   ```python
   # Usuário envia credenciais
   username, password = request.form
   
   # Busca usuário no banco
   user = get_user_by_username(username)
   
   # Verifica hash da senha
   if check_password_hash(user.password, password):
       session['user_id'] = user.id
       session['role'] = user.role
       return redirect('/dashboard')
   ```

2. **Proteção de Rotas**:
   ```python
   @login_required
   def dashboard():
       # Rota protegida
       pass
   
   @admin_required
   def admin_panel():
       # Rota apenas para admins
       pass
   ```

3. **Sessões**:
   - Armazenadas em cookies seguros
   - Timeout configurável
   - Invalidação no logout

### Log de Atividades

**Tabela `user_activities`**:
```sql
CREATE TABLE user_activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    activity_type TEXT NOT NULL,
    description TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
```

**Atividades Registradas**:
- Login/Logout
- Visualização de mapas
- Aplicação de filtros
- Upload de dados
- Criação de backups
- Exportação de dados
- Alterações de usuários

---

## 📊 Processamento de Dados

### Estrutura de Dados de Entrada

**Arquivo Excel Principal** (`postes_totais_atualizado.xlsx`):
```
Colunas Obrigatórias:
- ID / IDENTIFICADOR
- LATITUDE
- LONGITUDE
- MUNICIPIO
- EMPRESA
- STATUS
- TIPO_ESTRUTURA

Colunas Opcionais:
- ENDERECO
- BAIRRO
- CEP
- ALTURA
- MATERIAL
- OCUPANTES
- OBSERVACOES
```

### Pipeline de Processamento

1. **Leitura**:
   ```python
   df = pd.read_excel(EXCEL_FILE)
   ```

2. **Validação**:
   ```python
   # Verificar colunas obrigatórias
   required_cols = ['LATITUDE', 'LONGITUDE', 'MUNICIPIO']
   missing = [c for c in required_cols if c not in df.columns]
   
   # Validar coordenadas
   df = df[(df['LATITUDE'].between(-90, 90)) & 
           (df['LONGITUDE'].between(-180, 180))]
   ```

3. **Normalização**:
   ```python
   # Normalizar nomes de municípios
   df['MUNICIPIO'] = df['MUNICIPIO'].str.strip().str.title()
   
   # Normalizar status
   status_map = {
       'DISPONIVEL': 'disponivel',
       'POSSIVEL DISPONIVEL': 'possivel_disponivel',
       'INDISPONIVEL': 'indisponivel'
   }
   df['STATUS'] = df['STATUS'].map(status_map)
   ```

4. **Agregação**:
   ```python
   # Agrupar por município
   for municipio in df['MUNICIPIO'].unique():
       dados_municipio = df[df['MUNICIPIO'] == municipio]
       
       # Gerar JSON
       output = {
           'municipio': municipio,
           'total_postes': len(dados_municipio),
           'postes': dados_municipio.to_dict('records')
       }
       
       # Salvar cache
       with open(f'data/json/{slug(municipio)}.json', 'w') as f:
           json.dump(output, f)
   ```

5. **Geração de Tiles** (opcional):
   ```python
   # Converter para GeoDataFrame
   gdf = gpd.GeoDataFrame(
       df,
       geometry=gpd.points_from_xy(df.LONGITUDE, df.LATITUDE)
   )
   
   # Gerar tiles vetoriais
   for z in range(10, 16):  # Níveis de zoom
       tiles = generate_tiles(gdf, zoom=z)
       save_tiles(tiles, f'static/tiles/{z}/')
   ```

### Processamento de Equipamentos

**Transformadores**:
```python
df_transf = pd.read_excel('EQUIPAMENTOS/transformadores.xlsx')
# Processar coordenadas
# Agrupar por município
# Gerar JSON
```

**Chaves e Religadores**:
```python
# Similar ao processamento de transformadores
# Tipos: chave_fusivel, chave_faca, ra
```

---

## 💾 Sistema de Backup

### Configuração

**Parâmetros**:
```python
BACKUP_DIR = 'backups/'
MAX_BACKUPS = 30
BACKUP_TIME = '02:00'
VALIDATION_INTERVAL = 60  # minutos
CLEANUP_DAY = 'sunday'
CLEANUP_TIME = '01:00'
```

### Agendamento

```python
import schedule

# Backup diário
schedule.every().day.at("02:00").do(backup_system.create_backup)

# Validação a cada hora
schedule.every().hour.do(backup_system.validate_data_file)

# Limpeza semanal
schedule.every().sunday.at("01:00").do(backup_system.cleanup_old_backups)

# Loop de execução
while True:
    schedule.run_pending()
    time.sleep(60)
```

### Formato de Backup

**Nomenclatura**:
```
backup_YYYYMMDD_HHMMSS.xlsx
Exemplo: backup_20240315_020000.xlsx
```

**Metadados** (JSON):
```json
{
  "backup_id": "backup_20240315_020000",
  "timestamp": "2024-03-15T02:00:00",
  "source_file": "postes_totais_atualizado.xlsx",
  "file_size": 15728640,
  "checksum": "a1b2c3d4e5f6...",
  "total_records": 15000,
  "validation": {
    "status": "success",
    "errors": []
  }
}
```

### Validação de Integridade

```python
def validate_backup(backup_file):
    # Verificar existência
    if not os.path.exists(backup_file):
        return False
    
    # Verificar tamanho
    if os.path.getsize(backup_file) == 0:
        return False
    
    # Verificar formato Excel
    try:
        df = pd.read_excel(backup_file)
    except:
        return False
    
    # Verificar colunas obrigatórias
    required = ['LATITUDE', 'LONGITUDE', 'MUNICIPIO']
    if not all(col in df.columns for col in required):
        return False
    
    # Verificar dados
    if len(df) == 0:
        return False
    
    return True
```

### Restauração

```python
def restore_backup(backup_file):
    # Validar backup
    if not validate_backup(backup_file):
        raise ValueError("Backup inválido")
    
    # Criar backup do estado atual
    current_backup = create_backup()
    
    try:
        # Copiar backup para arquivo principal
        shutil.copy2(backup_file, EXCEL_FILE)
        
        # Reprocessar dados
        data_processor.processar_dados_excel()
        
        return True
    except Exception as e:
        # Rollback em caso de erro
        shutil.copy2(current_backup, EXCEL_FILE)
        raise e
```

---

## 🌐 Interface Web

### Templates

#### `base.html` - Template Base
```html
<!DOCTYPE html>
<html>
<head>
    <title>{% block title %}{% endblock %}</title>
    <link rel="stylesheet" href="bootstrap.css">
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <nav class="navbar">
        <!-- Navegação -->
    </nav>
    
    <div class="container">
        {% block content %}{% endblock %}
    </div>
    
    <script src="jquery.js"></script>
    <script src="bootstrap.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>
```

#### `dashboard.html` - Dashboard Principal
- Filtros de município e empresa
- Botão de visualização
- Container para mapa
- Legenda de cores
- Estatísticas

#### `admin.html` - Painel Administrativo
- Cards de estatísticas
- Links para gerenciamento
- Logs recentes
- Status do sistema

#### `data_management.html` - Gerenciamento de Dados
- Upload de arquivos
- Listagem de backups
- Botões de ação
- Logs de operações

### Componentes JavaScript

#### Inicialização de Mapa
```javascript
function initMap(data) {
    var map = L.map('map').setView([lat, lon], zoom);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
    
    data.forEach(function(point) {
        var marker = L.marker([point.lat, point.lon], {
            icon: getIcon(point.status)
        });
        
        marker.bindPopup(createPopup(point));
        marker.addTo(map);
    });
}
```

#### Filtros Dinâmicos
```javascript
$('#municipio').change(function() {
    var municipio = $(this).val();
    loadEmpresas(municipio);
});

function loadEmpresas(municipio) {
    $.get('/api/empresas', {municipio: municipio}, function(data) {
        $('#empresa').html(data);
    });
}
```

#### Upload de Arquivo
```javascript
$('#uploadForm').submit(function(e) {
    e.preventDefault();
    
    var formData = new FormData(this);
    
    $.ajax({
        url: '/admin/upload',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        success: function(response) {
            showMessage('Upload realizado com sucesso!');
            validateData();
        }
    });
});
```

---

## 🔌 API e Integrações

### API Interna

#### Endpoints de Dados
```python
@app.route('/api/municipios', methods=['GET'])
def get_municipios():
    """Retorna lista de municípios"""
    municipios = get_unique_values('MUNICIPIO')
    return jsonify(municipios)

@app.route('/api/empresas', methods=['GET'])
def get_empresas():
    """Retorna lista de empresas"""
    municipio = request.args.get('municipio')
    empresas = get_empresas_by_municipio(municipio)
    return jsonify(empresas)

@app.route('/api/dados', methods=['POST'])
def get_dados():
    """Retorna dados filtrados"""
    filters = request.json
    dados = apply_filters(filters)
    return jsonify(dados)
```

#### Endpoints de Administração
```python
@app.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_stats():
    """Retorna estatísticas do sistema"""
    stats = {
        'total_postes': count_postes(),
        'total_municipios': count_municipios(),
        'total_usuarios': count_users(),
        'ultimo_backup': get_last_backup_date()
    }
    return jsonify(stats)

@app.route('/api/admin/logs', methods=['GET'])
@admin_required
def get_logs():
    """Retorna logs do sistema"""
    limit = request.args.get('limit', 100)
    logs = read_logs(limit)
    return jsonify(logs)
```

### API Externa (Exportação)

#### Configuração
```json
{
  "api_config": {
    "base_url": "http://localhost:5046",
    "timeout": 30,
    "retry_attempts": 3
  }
}
```

#### Uso
```python
def export_to_api(data, format='json'):
    """Exporta dados para API externa"""
    url = f"{API_BASE_URL}/export"
    
    response = requests.post(
        url,
        json={'data': data, 'format': format},
        timeout=30
    )
    
    if response.status_code == 200:
        request_id = response.json()['request_id']
        return request_id
    else:
        raise Exception(f"Erro na exportação: {response.text}")

def check_export_status(request_id):
    """Verifica status da exportação"""
    url = f"{API_BASE_URL}/status/{request_id}"
    response = requests.get(url)
    return response.json()
```

---

## 🚀 Instalação e Configuração

### Requisitos do Sistema

**Hardware Mínimo**:
- Processador: 2 cores
- RAM: 4 GB
- Disco: 10 GB livres

**Hardware Recomendado**:
- Processador: 4+ cores
- RAM: 8+ GB
- Disco: 50+ GB (SSD)

**Software**:
- Python 3.8 ou superior
- pip (gerenciador de pacotes)
- Git (opcional)

### Instalação Automática

#### Windows
```batch
# Executar instalador
install.bat

# Ou usar o atalho
Iniciar_Mapa_Estruturas.bat
```

#### Linux/Mac
```bash
# Dar permissão de execução
chmod +x install.sh

# Executar instalador
./install.sh
```

### Instalação Manual

#### 1. Clonar/Baixar Projeto
```bash
git clone [url-repositorio]
cd mapa_estruturas
```

#### 2. Criar Ambiente Virtual (Recomendado)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

#### 3. Instalar Dependências
```bash
pip install flask==2.3.3
pip install pandas==2.0.3
pip install geopandas
pip install folium
pip install openpyxl
pip install xlsxwriter
pip install schedule
pip install watchdog
pip install shapely
pip install mercantile
pip install mapbox-vector-tile
pip install werkzeug
```

#### 4. Configurar Banco de Dados
```bash
python -c "from app import init_db; init_db()"
```

#### 5. Preparar Dados
```bash
# Copiar arquivo Excel para ARQUIVOS/
cp seu_arquivo.xlsx ARQUIVOS/postes_totais_atualizado.xlsx

# Processar dados
python data_processor.py
```

#### 6. Executar Aplicação
```bash
python app.py
```

### Configuração Inicial

#### 1. Acessar Sistema
- URL: `http://localhost:5010`
- Usuário padrão: `admin`
- Senha padrão: `admin123`

#### 2. Alterar Senha do Admin
```python
# Via Python
from app import get_db_connection, generate_password_hash

conn = get_db_connection()
new_password = generate_password_hash('nova_senha_segura')
conn.execute('UPDATE users SET password = ? WHERE username = ?', 
             (new_password, 'admin'))
conn.commit()
```

#### 3. Criar Usuários Adicionais
- Acessar: Admin > Gerenciar Usuários
- Clicar em "Adicionar Usuário"
- Preencher formulário
- Definir nível de acesso

#### 4. Configurar API Externa (Opcional)
```json
// api_config.json
{
  "api_config": {
    "base_url": "http://seu-servidor:porta",
    "timeout": 30
  }
}
```

#### 5. Iniciar Serviço de Backup
```bash
python start_backup_service.py
```

---

## 📖 Uso do Sistema

### Para Usuários Comuns

#### 1. Login
- Acessar `http://localhost:5010`
- Inserir credenciais
- Clicar em "Entrar"

#### 2. Visualizar Mapa
- Selecionar município (opcional)
- Selecionar empresa (opcional)
- Clicar em "Visualizar Mapa"

#### 3. Interagir com Mapa
- **Zoom**: Scroll do mouse ou botões +/-
- **Pan**: Arrastar o mapa
- **Informações**: Clicar em marcador
- **Medir**: Usar ferramenta de medição
- **Buscar**: Usar geocodificador

#### 4. Exportar Dados
- Aplicar filtros desejados
- Clicar em "Exportar"
- Escolher formato
- Download automático

### Para Administradores

#### 1. Upload de Dados
- Acessar: Admin > Gerenciamento de Dados
- Clicar em "Upload de Arquivo"
- Selecionar arquivo Excel
- Aguardar validação
- Confirmar upload

#### 2. Gerenciar Backups
- Acessar: Admin > Gerenciamento de Dados
- Ver lista de backups
- Criar backup manual (botão)
- Restaurar backup (selecionar + confirmar)

#### 3. Gerenciar Usuários
- Acessar: Admin > Gerenciar Usuários
- Ver lista de usuários
- Adicionar novo usuário
- Editar/Desativar usuário

#### 4. Visualizar Logs
- Acessar: Admin > Logs do Sistema
- Filtrar por tipo/data
- Exportar logs

---

## 🔧 Manutenção e Troubleshooting

### Tarefas de Manutenção

#### Diárias
- ✅ Verificar logs de erro
- ✅ Confirmar backup automático
- ✅ Monitorar espaço em disco

#### Semanais
- ✅ Revisar atividades de usuários
- ✅ Verificar integridade de backups
- ✅ Limpar arquivos temporários

#### Mensais
- ✅ Atualizar dependências
- ✅ Revisar configurações
- ✅ Arquivar logs antigos

#### Trimestrais
- ✅ Auditoria de segurança
- ✅ Otimização de banco de dados
- ✅ Revisão de documentação

### Problemas Comuns

#### 1. Erro ao Iniciar Aplicação

**Sintoma**: `ModuleNotFoundError: No module named 'flask'`

**Solução**:
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall

# Ou instalar Flask especificamente
pip install flask==2.3.3
```

#### 2. Banco de Dados Corrompido

**Sintoma**: Erro ao fazer login ou acessar dados

**Solução**:
```bash
# Backup do banco atual
cp database/mapa_login.db database/mapa_login.db.bak

# Recriar banco
rm database/mapa_login.db
python -c "from app import init_db; init_db()"

# Recriar usuário admin
python -c "from app import create_admin_user; create_admin_user()"
```

#### 3. Arquivo Excel Não Encontrado

**Sintoma**: `FileNotFoundError: postes_totais_atualizado.xlsx`

**Solução**:
```bash
# Verificar caminho
ls ARQUIVOS/

# Copiar arquivo correto
cp seu_arquivo.xlsx ARQUIVOS/postes_totais_atualizado.xlsx

# Ou ajustar configuração em app.py
EXCEL_FILE = 'ARQUIVOS/seu_arquivo.xlsx'
```

#### 4. Mapa Não Carrega

**Sintoma**: Página em branco ou erro JavaScript

**Solução**:
```bash
# Limpar cache
rm -rf data/json/*
rm -rf static/maps/*

# Reprocessar dados
python data_processor.py

# Verificar logs
tail -f data_processor.log
```

#### 5. Backup Não Funciona

**Sintoma**: Backups não são criados automaticamente

**Solução**:
```bash
# Verificar serviço
python start_backup_service.py --check

# Testar backup manual
python -c "from backup_scheduler import BackupSystem; bs = BackupSystem('ARQUIVOS/postes_totais_atualizado.xlsx'); bs.create_backup()"

# Verificar logs
tail -f backup_system.log
```

#### 6. Coordenadas Inválidas

**Sintoma**: Pontos não aparecem no mapa

**Solução**:
```python
# Validar coordenadas no Excel
import pandas as pd
df = pd.read_excel('ARQUIVOS/postes_totais_atualizado.xlsx')

# Verificar limites
invalidas = df[~df['LATITUDE'].between(-90, 90) | 
               ~df['LONGITUDE'].between(-180, 180)]
print(f"Coordenadas inválidas: {len(invalidas)}")
print(invalidas[['ID', 'LATITUDE', 'LONGITUDE']])
```

#### 7. Lentidão no Sistema

**Sintoma**: Mapas demoram muito para carregar

**Solução**:
```bash
# Otimizar cache
python data_processor.py --optimize

# Gerar tiles pré-processados
python data_processor.py --generate-tiles

# Limpar dados antigos
rm -rf data/json/*.old
rm -rf static/maps/*.old
```

### Comandos Úteis

#### Verificar Status
```bash
# Status da aplicação
curl http://localhost:5010/health

# Status do banco de dados
sqlite3 database/mapa_login.db "SELECT COUNT(*) FROM users;"

# Status dos dados
python -c "import pandas as pd; df = pd.read_excel('ARQUIVOS/postes_totais_atualizado.xlsx'); print(f'Total: {len(df)} registros')"
```

#### Limpar Cache
```bash
# Cache Python
rm -rf __pycache__/
find . -name "*.pyc" -delete

# Cache de dados
rm -rf data/json/*.json
rm -rf static/maps/*.html

# Logs antigos
find . -name "*.log" -mtime +30 -delete
```

#### Backup Manual
```bash
# Criar backup
python -c "from backup_scheduler import BackupSystem; bs = BackupSystem('ARQUIVOS/postes_totais_atualizado.xlsx'); bs.create_backup()"

# Listar backups
ls -lh backups/

# Validar backup
python -c "from backup_scheduler import BackupSystem; bs = BackupSystem('ARQUIVOS/postes_totais_atualizado.xlsx'); print(bs.validate_backup('backups/backup_20240315_020000.xlsx'))"
```

### Logs do Sistema

#### Localização
```
app.log                  # Log principal da aplicação
data_processor.log       # Log do processamento de dados
backup_system.log        # Log do sistema de backup
backup_service.log       # Log do serviço de backup
```

#### Visualizar Logs
```bash
# Últimas 100 linhas
tail -n 100 app.log

# Acompanhar em tempo real
tail -f app.log

# Filtrar erros
grep ERROR app.log

# Filtrar por data
grep "2024-03-15" app.log
```

---

## 📊 Estatísticas e Métricas

### Métricas do Sistema

#### Dados
- Total de postes cadastrados
- Total de municípios
- Total de empresas
- Total de equipamentos

#### Usuários
- Total de usuários ativos
- Total de administradores
- Logins nas últimas 24h
- Atividades por usuário

#### Backups
- Total de backups
- Tamanho total de backups
- Último backup realizado
- Taxa de sucesso de backups

#### Performance
- Tempo médio de carregamento de mapa
- Tempo médio de processamento
- Uso de memória
- Uso de disco

### Relatórios

#### Relatório de Uso
```python
def gerar_relatorio_uso():
    return {
        'periodo': 'últimos 30 dias',
        'total_acessos': count_logins(days=30),
        'usuarios_ativos': count_active_users(days=30),
        'mapas_gerados': count_maps_generated(days=30),
        'exportacoes': count_exports(days=30)
    }
```

#### Relatório de Dados
```python
def gerar_relatorio_dados():
    df = pd.read_excel(EXCEL_FILE)
    return {
        'total_registros': len(df),
        'por_municipio': df.groupby('MUNICIPIO').size().to_dict(),
        'por_status': df.groupby('STATUS').size().to_dict(),
        'por_empresa': df.groupby('EMPRESA').size().to_dict()
    }
```

---

## 🔒 Segurança

### Medidas Implementadas

#### Autenticação
- ✅ Hash de senhas com bcrypt
- ✅ Sessões seguras com Flask-Session
- ✅ Timeout de sessão
- ✅ Proteção contra força bruta

#### Autorização
- ✅ Controle de acesso por níveis
- ✅ Decoradores de proteção de rotas
- ✅ Validação de permissões

#### Dados
- ✅ Validação de entrada
- ✅ Sanitização de dados
- ✅ Proteção contra SQL Injection
- ✅ Proteção contra XSS

#### Logs
- ✅ Registro de todas as atividades
- ✅ Auditoria de acessos
- ✅ Detecção de anomalias

### Recomendações

#### Produção
- 🔐 Usar HTTPS (SSL/TLS)
- 🔐 Alterar chave secreta do Flask
- 🔐 Configurar firewall
- 🔐 Usar proxy reverso (Nginx)
- 🔐 Implementar rate limiting
- 🔐 Backups em local seguro
- 🔐 Monitoramento de segurança

#### Senhas
- 📝 Mínimo 8 caracteres
- 📝 Letras maiúsculas e minúsculas
- 📝 Números e caracteres especiais
- 📝 Trocar periodicamente
- 📝 Não reutilizar senhas

---

## 🚀 Melhorias Futuras

### Curto Prazo
- [ ] Implementar cache Redis
- [ ] Adicionar testes automatizados
- [ ] Melhorar responsividade mobile
- [ ] Adicionar mais formatos de exportação
- [ ] Implementar busca avançada

### Médio Prazo
- [ ] API RESTful completa
- [ ] Integração com sistemas externos
- [ ] Dashboard de analytics
- [ ] Notificações por email
- [ ] Versionamento de dados

### Longo Prazo
- [ ] Aplicativo mobile
- [ ] Machine Learning para previsões
- [ ] Integração com IoT
- [ ] Análise preditiva
- [ ] Clustering de dados

---

## 📞 Suporte e Contato

### Informações Técnicas
- **Versão do Sistema**: 2.0
- **Python**: 3.8+
- **Flask**: 2.3.3
- **Pandas**: 2.0.3
- **Última Atualização**: Março 2024

### Documentação Adicional
- `README.md` - Visão geral básica
- `GUIA_INSTALACAO.md` - Guia detalhado de instalação
- `GUIA_USUARIO.md` - Manual do usuário
- `INTEGRACAO_API_GUIA.md` - Guia de integração com API
- `DOCUMENTACAO_SISTEMA.md` - Documentação técnica do sistema

### Recursos
- Logs do sistema para diagnóstico
- Documentação inline no código
- Comentários explicativos
- Exemplos de uso

---

## 📝 Notas de Versão

### Versão 2.0 (Atual)
- ✨ Sistema completo de autenticação
- ✨ Múltiplas bibliotecas de mapas
- ✨ Sistema de backup automático
- ✨ Processamento otimizado de dados
- ✨ Interface administrativa completa
- ✨ Exportação em múltiplos formatos
- ✨ Integração com API externa
- ✨ Logs e auditoria

### Versão 1.0
- 📍 Visualização básica de mapas
- 📍 Filtros por município e empresa
- 📍 Sistema de login simples
- 📍 Leitura de arquivos Excel

---

## 📄 Licença e Créditos

### Tecnologias Open Source Utilizadas
- **Flask** - BSD License
- **Pandas** - BSD License
- **Folium** - MIT License
- **Leaflet** - BSD License
- **Bootstrap** - MIT License
- **jQuery** - MIT License

### Desenvolvido Por
Sistema de Mapa de Estruturas Elétricas
CPFL Energia S.A.

---

**Última Atualização**: 02 de Março de 2026
**Versão da Documentação**: 1.0
**Autor**: Equipe de Desenvolvimento
