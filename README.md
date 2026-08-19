# Mapa de Estruturas GIS

Plataforma web para consolidar ativos de infraestrutura, explorar grandes conjuntos geográficos e gerar produtos de campo a partir de filtros, seleções e desenhos técnicos.

> **Versão demonstrativa:** usa dados fictícios e não inclui fontes, credenciais ou caminhos do ambiente profissional original.

## O que a ferramenta faz

O sistema converte bases tabulares e geográficas dispersas em uma visão operacional. O usuário escolhe empresa, município e ocupante, visualiza os ativos no mapa, consulta atributos de um ponto e exporta apenas o recorte necessário. Um módulo separado acompanha inspeções e outro transforma arquivos DXF em geometrias utilizáveis no mapa.

## Fluxos principais

### Consulta cartográfica

1. Os processadores leem planilhas e GeoJSON e normalizam coordenadas e atributos.
2. Os pontos são armazenados em cache SQLite para reduzir o custo das consultas.
3. A API aplica filtros territoriais e entrega GeoJSON ou dados de apoio ao mapa.
4. MapLibre exibe a navegação principal; mapas Folium podem ser gerados com camadas temáticas.
5. O usuário seleciona ativos e exporta o resultado para TXT, Excel ou imagem.

### Projeto de rede de telecomunicações

O usuário registra uma rede, associa pontos selecionados, persiste o projeto e pode gerar um script de apoio para o fluxo GISD. O banco conserva projetos, redes e pontos sem misturá-los à base cartográfica de origem.

### Inspeção

O painel consolida situação, empresa e município, disponibiliza os pontos em GeoJSON, abre o detalhe de cada estrutura e exporta a seleção para XLSX.

### Conversão de desenho técnico

Arquivos DXF podem ser enviados, lidos por camada e convertidos em elementos geográficos. Quando aplicável, o fluxo também oferece geocodificação para posicionar o desenho.

## Módulos

| Módulo | Responsabilidade |
| --- | --- |
| Dashboard | Métricas gerais e atalhos para consultas e projetos. |
| Mapa MapLibre | Visualização responsiva, filtros e consulta detalhada de ativos. |
| Gerador Folium | Produção de mapa com postes, transformadores, chaves, fusíveis, religadores e linhas. |
| Seleção e exportação | Recorta objetos e gera TXT, XLSX, imagem ou mapa da seleção. |
| Telecom | Salva redes, pontos associados e projetos de trabalho. |
| Inspeções | Resumo, filtros, detalhe do ponto e exportação operacional. |
| DXF | Upload, leitura das camadas, extração das geometrias e geocodificação. |
| Administração | Login, troca de senha, usuários, logs de atividade e estatísticas de acesso. |
| Atualização | Executa a atualização em segundo plano e expõe seu status para a interface. |

## Arquitetura e dados

```mermaid
flowchart LR
    INPUT[Excel / GeoJSON / DXF] --> PROC[Pandas + GeoPandas + Shapely]
    PROC --> CACHE[(SQLite e cache)]
    CACHE --> FLASK[Flask API]
    FLASK --> MAP[MapLibre / Folium]
    FLASK --> EXPORT[TXT / XLSX / imagem]
```

As entidades locais abrangem usuários, mapeamentos de identificadores, logs, estatísticas, mapas gerados, redes de telecomunicações, pontos e projetos. Os arquivos de origem permanecem separados do banco de configuração.

## Stack

Python, Flask, Pandas, GeoPandas, Shapely, Folium, MapLibre GL JS, OpenLayers, ezdxf e SQLite.

## Executar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:MAPA_SECRET_KEY = "chave-local"
$env:MAPA_ADMIN_PASSWORD = "senha-demonstrativa"
python app.py
```

Acesse `http://localhost:5045`. Em uma base vazia, o usuário inicial é `admin`; a senha vem de `MAPA_ADMIN_PASSWORD` e o padrão local é `admin123`.

## Estrutura principal

```text
app.py                   rotas, autenticação e serviços da aplicação
data_processor.py        leitura, limpeza e preparação cartográfica
inspection_processor.py processamento das inspeções
templates/               páginas e componentes da interface
static/                  mapas, JavaScript, estilos e ícones
```

## Limites da demonstração

O desempenho final depende do volume e da qualidade das bases de entrada. Para produção, o cache local deve ser substituído por uma infraestrutura geoespacial adequada, com tarefas assíncronas, controle de upload, testes de geometria, observabilidade e gestão externa de segredos.
