import json
import os
from pyproj import Proj, transform, CRS
import glob

def converter_coordenadas_wgs84(x, y):
    """
    Converte coordenadas de um sistema de projeção para WGS84 SIRGAS 2000
    Assumindo que as coordenadas de entrada estão em UTM Zone 23S (SIRGAS 2000)
    """
    try:
        # Sistema de origem: UTM Zone 23S SIRGAS 2000 (EPSG:31983)
        # Sistema de destino: WGS84 SIRGAS 2000 (EPSG:4674)
        origem = CRS.from_epsg(31983)  # UTM Zone 23S SIRGAS 2000
        destino = CRS.from_epsg(4674)  # WGS84 SIRGAS 2000
        
        # Converte as coordenadas
        lon, lat = transform(origem, destino, x, y)
        
        return lat, lon
    except Exception as e:
        print(f"Erro na conversão: {e}")
        return 0.0, 0.0

def processar_arquivo_json(caminho_arquivo):
    """
    Processa um arquivo JSON convertendo as coordenadas
    """
    print(f"Processando: {caminho_arquivo}")
    
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Processa cada tipo de equipamento
    for tipo_equipamento in ['posto_transformador', 'chave_faca', 'fusivel', 'recloser']:
        if tipo_equipamento in data:
            for equipamento in data[tipo_equipamento]:
                x = equipamento.get('longitude', 0.0)
                y = equipamento.get('latitude', 0.0)
                
                # Converte apenas se as coordenadas não são zero e estão em formato de projeção
                if x != 0.0 and y != 0.0 and (abs(x) > 180 or abs(y) > 90):
                    lat_wgs84, lon_wgs84 = converter_coordenadas_wgs84(x, y)
                    equipamento['latitude'] = lat_wgs84
                    equipamento['longitude'] = lon_wgs84
    
    # Salva o arquivo atualizado
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"Arquivo atualizado: {caminho_arquivo}")

def main():
    """
    Processa todos os arquivos JSON na pasta objetos
    """
    pasta_objetos = 'data/json/objetos'
    
    if not os.path.exists(pasta_objetos):
        print(f"Pasta {pasta_objetos} não encontrada!")
        return
    
    # Encontra todos os arquivos JSON
    arquivos_json = glob.glob(os.path.join(pasta_objetos, '*.json'))
    
    print(f"Encontrados {len(arquivos_json)} arquivos JSON para processar")
    
    # Processa cada arquivo
    for arquivo in arquivos_json:
        try:
            processar_arquivo_json(arquivo)
        except Exception as e:
            print(f"Erro ao processar {arquivo}: {e}")
    
    print("Conversão concluída!")

if __name__ == '__main__':
    main()