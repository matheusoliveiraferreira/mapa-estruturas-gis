import json
import os
from typing import Dict, List, Any, Tuple

import pandas as pd


class ProcessadorObjetos:
    """
    Processa planilhas de objetos do mapa (transformadores, chaves e RAs).
    Todos possuem apenas uma coordenada (latitude, longitude).
    """

    def __init__(self):
        self.objetos_processados = {
            'posto_transformador': [],
            'chave_faca': [],
            'chave_fusivel': [],
            'ra': []
        }

    @staticmethod
    def _slug_municipio(nome: str) -> str:
        """Normaliza o nome do municipio para gerar nome de arquivo."""
        return str(nome).strip().lower().replace(' ', '_') if nome else 'desconhecido'

    @staticmethod
    def _extrair_coordenadas(row) -> Tuple[float, float]:
        """
        Tenta extrair latitude/longitude das colunas padrao ou do campo COORDENADAS (lon;lat).
        """
        try:
            lat = row.get('LATITUDE', 0) or row.get('latitude', 0) or 0
            lon = row.get('LONGITUDE', 0) or row.get('longitude', 0) or 0

            if (not lat or not lon) or (lat == 0 and lon == 0):
                coord_str = str(row.get('COORDENADAS', '')).strip()
                if coord_str and ';' in coord_str:
                    lon_str, lat_str = coord_str.split(';', 1)
                    lon = float(lon_str)
                    lat = float(lat_str)

            return float(lat), float(lon)
        except Exception:
            return 0.0, 0.0

    def _organizar_por_municipio(self) -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
        """Agrupa os objetos já processados por municipio."""
        objetos_por_municipio: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}

        for tipo_objeto, objetos in self.objetos_processados.items():
            for objeto in objetos:
                municipio = objeto.get('municipio', 'Desconhecido')
                if municipio not in objetos_por_municipio:
                    objetos_por_municipio[municipio] = {
                        'posto_transformador': [],
                        'chave_faca': [],
                        'chave_fusivel': [],
                        'ra': []
                    }
                objetos_por_municipio[municipio][tipo_objeto].append(objeto)

        return objetos_por_municipio

    def processar_objeto(self, arquivo_excel: str, tipo_objeto: str) -> List[Dict[str, Any]]:
        """Processa dados de qualquer objeto (1 coordenada)."""
        try:
            df = pd.read_excel(arquivo_excel)
            objetos = []

            for index, row in df.iterrows():
                latitude, longitude = self._extrair_coordenadas(row)
                if latitude == 0 and longitude == 0:
                    # Pula linhas sem coordenada valida
                    continue

                municipio = str(row.get('MUNICIPIO', 'Desconhecido')).strip() or 'Desconhecido'

                objeto = {
                    'id': str(row.get('ID', f"{tipo_objeto}_{index + 1}")),
                    'numero_operativo': str(row.get('NUMERO_OPERATIVO', '')),
                    'tipo': tipo_objeto,
                    'latitude': latitude,
                    'longitude': longitude,
                    'nome': str(
                        row.get(
                            'LOCALIZACAO_FORMATADA',
                            row.get('NOME', f'{tipo_objeto.replace("_", " ").title()} {index + 1}')
                        )
                    ),
                    'municipio': municipio,
                    'status': str(row.get('STATUS', row.get('status', 'Ativo'))),
                    'observacoes': str(row.get('observacoes', ''))
                }
                objetos.append(objeto)

            self.objetos_processados[tipo_objeto] = objetos
            return objetos

        except Exception as e:
            print(f"Erro ao processar {tipo_objeto}: {e}")
            return []

    def processar_todos_objetos(self, caminhos_arquivos: Dict[str, str]) -> Dict[str, List[Dict[str, Any]]]:
        """Processa todos os objetos de uma vez."""
        resultados = {}

        for tipo_objeto, caminho in caminhos_arquivos.items():
            resultados[tipo_objeto] = self.processar_objeto(caminho, tipo_objeto)

        return resultados

    def salvar_json_por_municipio(self, diretorio_saida: str = 'data/json/objetos'):
        """Salva os objetos processados em arquivos JSON organizados por municipio."""
        os.makedirs(diretorio_saida, exist_ok=True)

        objetos_por_municipio = self._organizar_por_municipio()

        for municipio, objetos in objetos_por_municipio.items():
            municipio_slug = self._slug_municipio(municipio)
            arquivo_json = os.path.join(diretorio_saida, f'{municipio_slug}_objetos.json')

            with open(arquivo_json, 'w', encoding='utf-8') as f:
                json.dump(objetos, f, ensure_ascii=False, indent=2)

            print(f"Arquivo salvo: {arquivo_json}")

    def salvar_geojson_por_municipio(self, diretorio_saida: str = 'data/geojson/objetos'):
        """Gera um GeoJSON para cada municipio com todos os objetos em um FeatureCollection."""
        os.makedirs(diretorio_saida, exist_ok=True)
        objetos_por_municipio = self._organizar_por_municipio()

        # Coleção agregada com todos os municípios
        all_features = []

        for municipio, objetos in objetos_por_municipio.items():
            municipio_slug = self._slug_municipio(municipio)
            features = []

            for tipo_objeto, lista_objetos in objetos.items():
                for obj in lista_objetos:
                    lat = obj.get('latitude', 0) or 0
                    lon = obj.get('longitude', 0) or 0
                    if lat == 0 or lon == 0:
                        continue

                    props = obj.copy()
                    props.pop('latitude', None)
                    props.pop('longitude', None)
                    props['tipo'] = tipo_objeto

                    features.append({
                        'type': 'Feature',
                        'geometry': {
                            'type': 'Point',
                            'coordinates': [lon, lat]
                        },
                'properties': props
            })

            arquivo_geojson = os.path.join(diretorio_saida, f'{municipio_slug}_objetos.geojson')
            with open(arquivo_geojson, 'w', encoding='utf-8') as f:
                json.dump({'type': 'FeatureCollection', 'features': features}, f, ensure_ascii=False, indent=2)

            print(f"GeoJSON salvo: {arquivo_geojson}")

            # Acumula na coleção total
            for feat in features:
                all_features.append(feat)

        # Escreve o agregado único (objetos_all.geojson)
        if all_features:
            arquivo_all = os.path.join(diretorio_saida, 'objetos_all.geojson')
            with open(arquivo_all, 'w', encoding='utf-8') as f:
                json.dump({'type': 'FeatureCollection', 'features': all_features}, f, ensure_ascii=False, indent=2)
            print(f"GeoJSON agregado salvo: {arquivo_all}")

    def obter_estatisticas(self) -> Dict[str, int]:
        """Retorna estatisticas dos objetos processados."""
        stats = {}
        for tipo, objetos in self.objetos_processados.items():
            stats[tipo] = len(objetos)

        stats['total'] = sum(stats.values())
        return stats


def main():
    processador = ProcessadorObjetos()

    caminhos_exemplo = {
        'posto_transformador': 'EQUIPAMENTOS/transformer.xlsx',
        'chave_faca': 'EQUIPAMENTOS/switch.xlsx',
        'chave_fusivel': 'EQUIPAMENTOS/fuse.xlsx',
        'ra': 'EQUIPAMENTOS/recloser.xlsx'
    }

    processador.processar_todos_objetos(caminhos_exemplo)
    processador.salvar_json_por_municipio()
    processador.salvar_geojson_por_municipio()
    stats = processador.obter_estatisticas()
    print(f"\nEstatisticas: {stats}")


if __name__ == '__main__':
    main()
