import logging

import data_processor
from processar_objetos import ProcessadorObjetos

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(message)s")


def main():
    """
    Executa todo o pipeline:
    - processa postes (gera GeoJSON por município e all.geojson)
    - processa objetos (gera GeoJSON por município e objetos_all.geojson)
    """
    logging.info("Iniciando processamento completo de postes e objetos...")
    ok = data_processor.processar_dados()

    if ok:
        logging.info("Postes processados com sucesso.")
    else:
        logging.error("Falha ao processar postes.")

    try:
        proc = ProcessadorObjetos()
        proc.processar_todos_objetos(data_processor.CAMINHOS_OBJETOS)
        proc.salvar_geojson_por_municipio(data_processor.OBJETOS_GEOJSON_DIR)
        logging.info("Objetos processados com sucesso.")
    except Exception as exc:
        logging.error("Falha ao processar objetos: %s", exc)
        ok = False

    if ok:
        logging.info("Processamento completo finalizado com sucesso.")
    else:
        logging.error("Processamento completo finalizado com erros.")


if __name__ == "__main__":
    main()
