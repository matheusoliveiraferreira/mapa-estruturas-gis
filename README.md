# Mapa de Estruturas GIS

Aplicação web para processar, filtrar e visualizar ativos georreferenciados em mapas interativos. O projeto demonstra um fluxo completo de dados GIS, da preparação das coordenadas à inspeção e exportação dos resultados.

> **Projeto demonstrativo:** a versão pública utiliza dados fictícios e remove integrações, credenciais e caminhos pertencentes ao ambiente profissional original.

## Funcionalidades

- autenticação e perfis de acesso;
- filtros por região, município e categoria de ativo;
- renderização com MapLibre e OpenLayers;
- agrupamento e carregamento progressivo de pontos;
- processamento de coordenadas e dados espaciais;
- importação de DXF e seleção de camadas;
- módulo de inspeção e exportação de resultados;
- administração de usuários.

## Stack

Python, Flask, Pandas, GeoPandas, Shapely, Folium, MapLibre GL JS, OpenLayers e SQLite.

## Executar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:MAPA_SECRET_KEY = "chave-local"
$env:MAPA_ADMIN_PASSWORD = "senha-demonstrativa"
python app.py
```

Acesse `http://localhost:5045`.

Quando o banco local está vazio, o sistema cria o usuário `admin`. A senha vem de `MAPA_ADMIN_PASSWORD`; sem a variável, o valor demonstrativo é `admin123`.

## Estrutura

```text
├── app.py                 # aplicação Flask principal
├── data_processor.py      # preparação dos dados
├── inspection_processor.py
├── templates/             # páginas da aplicação
├── static/                # estilos, mapas e ícones
└── requirements.txt
```

Scripts legados e integrações com fontes privadas foram deliberadamente excluídos da versão pública.
