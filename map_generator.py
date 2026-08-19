import os
import json
import folium
import pandas as pd
from folium.plugins import Geocoder, MeasureControl, TagFilterButton
import data_processor

# Diretórios para armazenar os mapas pré-gerados
MAPS_DIR = os.path.join('static', 'maps')
os.makedirs(MAPS_DIR, exist_ok=True)

# Cores para status
STATUS_COLORS = {
    'disponivel': 'darkgreen',
    'possivel_disponivel': 'darkgoldenrod',
    'indisponivel': 'darkred',
    'particular': 'purple'
}

def gerar_mapa(municipio='', empresa=''):
    """
    Gera um mapa com base nos filtros e salva como arquivo HTML.
    
    Args:
        municipio (str): Nome do município para filtrar
        empresa (str): Nome da empresa para filtrar
        
    Returns:
        str: Caminho do arquivo HTML gerado
    """
    # Determina o nome do arquivo
    filename = f"mapa_{municipio.replace(' ', '_')}_{empresa.replace(' ', '_')}.html"
    if municipio == '' and empresa == '':
        filename = "mapa_completo.html"
    elif municipio == '':
        filename = f"mapa_empresa_{empresa.replace(' ', '_')}.html"
    elif empresa == '':
        filename = f"mapa_municipio_{municipio.replace(' ', '_')}.html"
    
    filepath = os.path.join(MAPS_DIR, filename)
    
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
    
    # Cria o mapa
    if pontos:
        # Usa o primeiro ponto como centro do mapa
        coords = [pontos[0].get('latitude', 0), pontos[0].get('longitude', 0)]
    else:
        # Coordenadas padrão se não houver pontos
        coords = [-23.5015, -47.4526]
    
    mapa = folium.Map(location=coords, zoom_start=18, tiles='OpenStreetMap', control_scale=True)
    
    # Adiciona controles ao mapa
    folium.TileLayer('CartoDB positron', name='CartoDB Positron').add_to(mapa)
    folium.TileLayer('CartoDB dark_matter', name='CartoDB Dark Matter').add_to(mapa)
    folium.TileLayer('Stamen Terrain', name='Stamen Terrain').add_to(mapa)
    folium.TileLayer('Stamen Toner', name='Stamen Toner').add_to(mapa)
    folium.LayerControl().add_to(mapa)
    Geocoder().add_to(mapa)
    MeasureControl(position='topleft', primary_length_unit='meters', secondary_length_unit='kilometers').add_to(mapa)
    
    # Cria camadas para diferentes tipos de objetos
    layer_postes = folium.FeatureGroup(name='Postes')
    layer_transformadores = folium.FeatureGroup(name='Postos Transformadores')
    layer_chaves_faca = folium.FeatureGroup(name='Chaves Faca')
    layer_chaves_fusivel = folium.FeatureGroup(name='Chaves Fusível')
    layer_religadores = folium.FeatureGroup(name='Religadores')
    
    # Adiciona as camadas ao mapa
    layer_postes.add_to(mapa)
    layer_transformadores.add_to(mapa)
    layer_chaves_faca.add_to(mapa)
    layer_chaves_fusivel.add_to(mapa)
    layer_religadores.add_to(mapa)
    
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
                    
                    # Cria ícone personalizado com a imagem do transformador
                    icon = folium.CustomIcon(
                        icon_image='images/transformer.png',
                        icon_size=(20, 20)
                    )
                    
                    folium.Marker(
                        location=[lat, lng],
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=objeto.get('numero_operativo', objeto.get('nome', 'Posto Transformador')),
                        icon=icon
                    ).add_to(layer_transformadores)
            
            else:
                # Verifica se o objeto tem coordenadas de início e fim ou apenas uma coordenada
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
                    
                    # Adiciona marcador para o objeto
                    folium.CircleMarker(
                        location=[lat_simples, lng_simples],
                        radius=5,
                        color=cores_objetos[tipo_objeto],
                        fill=True,
                        fill_color=cores_objetos[tipo_objeto],
                        fill_opacity=0.8,
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{objeto.get('numero_operativo', objeto.get('nome', nome_tipo))}"
                    ).add_to(layer_destino)
    
    # Salva o mapa como arquivo HTML
    mapa.save(filepath)
    
    return filename

def gerar_mapas_por_municipio():
    """
    Gera mapas apenas para cada município, sem combinações adicionais.
    """
    print("Iniciando geração de mapas por município...")
    
    # Obtém a lista de todos os municípios
    municipios = data_processor.obter_municipios()
    
    # Gera mapas para cada município
    for municipio in municipios:
        print(f"Gerando mapa para o município: {municipio}")
        gerar_mapa(municipio=municipio)
    
    print("Geração de mapas por município concluída!")

def gerar_todos_mapas():
    """
    Gera mapas para todas as combinações de municípios e empresas.
    """
    print("Iniciando geração de mapas pré-carregados...")
    
    # Obtém a lista de todos os municípios
    municipios = data_processor.obter_municipios()
    
    # Obtém a lista de todas as empresas
    empresas = set()
    for municipio in municipios:
        dados_municipio = data_processor.obter_dados_municipio(municipio)
        for ponto in dados_municipio:
            if 'empresa' in ponto and ponto['empresa']:
                empresas.add(ponto['empresa'])
    
    # Converte para lista e ordena
    empresas = sorted(list(empresas))
    
    # Gera o mapa completo (sem filtros)
    print("Gerando mapa completo...")
    gerar_mapa()
    
    # Gera mapas para cada município
    for municipio in municipios:
        print(f"Gerando mapa para o município: {municipio}")
        gerar_mapa(municipio=municipio)
    
    # Gera mapas para cada empresa
    for empresa in empresas:
        print(f"Gerando mapa para a empresa: {empresa}")
        gerar_mapa(empresa=empresa)
    
    # Gera mapas para cada combinação de município e empresa
    for municipio in municipios:
        for empresa in empresas:
            print(f"Gerando mapa para o município {municipio} e empresa {empresa}")
            gerar_mapa(municipio=municipio, empresa=empresa)
    
    print("Geração de mapas concluída!")

if __name__ == "__main__":
    gerar_todos_mapas()