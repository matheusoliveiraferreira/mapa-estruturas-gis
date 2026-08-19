#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import pandas as pd
from pathlib import Path
import time
import csv

def criar_estrutura_pastas():
    """Cria a pasta principal ATIVIDADES_SALVAS"""
    pasta_principal = Path("ATIVIDADES_SALVAS")
    if not pasta_principal.exists():
        pasta_principal.mkdir()
        print(f"Pasta {pasta_principal} criada com sucesso!")
    return pasta_principal

def processar_dados():
    """Processa os dados dos arquivos Excel e cria a estrutura de pastas e arquivos JSON"""
    inicio = time.time()
    
    # Criar pasta principal
    pasta_principal = criar_estrutura_pastas()
    
    # Carregar arquivo comparativo_gisd_projetos.xlsx
    print("Carregando arquivo comparativo_gisd_projetos.xlsx...")
    try:
        df_projetos = pd.read_excel("comparativo_gisd_projetos.xlsx")
    except Exception as e:
        print(f"Erro ao carregar o arquivo comparativo_gisd_projetos.xlsx: {e}")
        return
    
    # Verificar se as colunas necessárias existem
    colunas_necessarias = ["MUNICIPIO", "ATIVIDADE", "FINAL", "quantidade"]
    for coluna in colunas_necessarias:
        if coluna not in df_projetos.columns:
            print(f"Coluna {coluna} não encontrada no arquivo comparativo_gisd_projetos.xlsx")
            return
    
    # Filtrar apenas os casos onde FINAL é igual a APROVADO e quantidade tem valor
    df_projetos = df_projetos[(df_projetos["FINAL"] == "APROVADO") & (df_projetos["quantidade"].notna()) & (df_projetos["quantidade"] > 0)]
    print(f"Filtrados {len(df_projetos)} registros com FINAL = APROVADO e com quantidade > 0")
    
    # Carregar arquivo postes_totais.xlsx
    print("Carregando arquivo ARQUIVOS/postes_totais.xlsx...")
    try:
        df_postes = pd.read_excel("ARQUIVOS/postes_totais.xlsx")
    except Exception as e:
        print(f"Erro ao carregar o arquivo ARQUIVOS/postes_totais.xlsx: {e}")
        return
    
    # Verificar se as colunas necessárias existem no arquivo postes_totais.xlsx
    if "ATIVIDADE" not in df_postes.columns:
        print("Coluna ATIVIDADE não encontrada no arquivo ARQUIVOS/postes_totais.xlsx")
        return
    
    if "localizacao" not in df_postes.columns:
        print("Coluna localizacao não encontrada no arquivo ARQUIVOS/postes_totais.xlsx")
        return
    
    # Obter lista única de municípios
    municipios = df_projetos["MUNICIPIO"].unique()
    print(f"Encontrados {len(municipios)} municípios")
    
    # Contador para acompanhar o progresso
    total_municipios = len(municipios)
    municipios_processados = 0
    total_atividades = 0
    atividades_processadas = 0
    
    # Lista para armazenar dados do relatório
    relatorio_dados = []
    
    # Criar pastas para cada município
    for municipio in municipios:
        municipios_processados += 1
        if pd.isna(municipio):
            continue
            
        # Criar pasta do município
        pasta_municipio = pasta_principal / str(municipio)
        if not pasta_municipio.exists():
            pasta_municipio.mkdir()
            print(f"Pasta {pasta_municipio} criada com sucesso!")
        
        # Filtrar atividades por município
        df_atividades_municipio = df_projetos[df_projetos["MUNICIPIO"] == municipio]
        atividades_municipio = df_atividades_municipio["ATIVIDADE"].unique()
        total_atividades += len(atividades_municipio)
        print(f"Processando município {municipios_processados}/{total_municipios}: {municipio} - {len(atividades_municipio)} atividades")
        
        # Contador de atividades processadas por município
        atividades_municipio_processadas = 0
        
        # Para cada atividade, criar um arquivo JSON
        for atividade in atividades_municipio:
            if pd.isna(atividade):
                continue
                
            # Converter para string para garantir consistência
            str_atividade = str(atividade)
            
            # Obter a quantidade da atividade do DataFrame de projetos
            try:
                quantidade = df_atividades_municipio[df_atividades_municipio["ATIVIDADE"] == atividade]["quantidade"].values[0]
            except IndexError:
                quantidade = 0
                print(f"Aviso: Não foi possível obter a quantidade para a atividade {atividade}")
            except Exception as e:
                quantidade = 0
                print(f"Erro ao obter quantidade para atividade {atividade}: {e}")
            
            # Buscar localizações diretamente no arquivo postes_totais.xlsx
            localizacoes = []
            
            # Filtrar as linhas que contêm a atividade
            for idx, row in df_postes.iterrows():
                if pd.notna(row["ATIVIDADE"]) and pd.notna(row["localizacao"]):
                    atividades_celula = str(row["ATIVIDADE"]).split(",")
                    atividades_celula = [a.strip() for a in atividades_celula]
                    
                    if str_atividade in atividades_celula:
                        localizacoes.append(row["localizacao"])
            
            # Se encontrou localizações, criar o arquivo JSON
            if localizacoes:
                # Criar dados para o arquivo JSON
                dados_json = {
                    "atividade": str_atividade,
                    "municipio": str(municipio),
                    "quantidade": int(quantidade) if pd.notna(quantidade) else 0,
                    "localizacoes": localizacoes
                }
                
                # Criar arquivo JSON
                arquivo_json = pasta_municipio / f"{atividade}.json"
                with open(arquivo_json, "w", encoding="utf-8") as f:
                    json.dump(dados_json, f, ensure_ascii=False, indent=4)
                
                # Adicionar dados ao relatório
                relatorio_dados.append({
                    "municipio": str(municipio),
                    "atividade": str_atividade,
                    "quantidade": int(quantidade) if pd.notna(quantidade) else 0,
                    "localizacoes_encontradas": len(localizacoes)
                })
                
                atividades_processadas += 1
                atividades_municipio_processadas += 1
                if atividades_processadas % 10 == 0:
                    print(f"Progresso: {atividades_processadas} arquivos JSON criados")
        
        print(f"Município {municipio}: {atividades_municipio_processadas} atividades processadas com sucesso")
    
    # Gerar relatório em CSV
    arquivo_relatorio = "relatorio_processamento.csv"
    print(f"\nGerando relatório em {arquivo_relatorio}...")
    
    try:
        with open(arquivo_relatorio, 'w', newline='', encoding='utf-8') as f:
            if relatorio_dados:
                writer = csv.DictWriter(f, fieldnames=relatorio_dados[0].keys())
                writer.writeheader()
                writer.writerows(relatorio_dados)
                print(f"Relatório gerado com sucesso: {arquivo_relatorio}")
            else:
                print("Nenhum dado para gerar relatório")
    except Exception as e:
        print(f"Erro ao gerar relatório: {e}")
    
    # Gerar relatório resumido em JSON
    resumo = {
        "total_municipios": municipios_processados,
        "total_atividades": total_atividades,
        "atividades_processadas": atividades_processadas,
        "municipios": {}
    }
    
    # Agrupar por município
    for item in relatorio_dados:
        municipio = item["municipio"]
        if municipio not in resumo["municipios"]:
            resumo["municipios"][municipio] = {
                "total_atividades": 0,
                "total_localizacoes": 0
            }
        
        resumo["municipios"][municipio]["total_atividades"] += 1
        resumo["municipios"][municipio]["total_localizacoes"] += item["localizacoes_encontradas"]
    
    # Salvar resumo em JSON
    arquivo_resumo = "resumo_processamento.json"
    try:
        with open(arquivo_resumo, 'w', encoding='utf-8') as f:
            json.dump(resumo, f, ensure_ascii=False, indent=4)
            print(f"Resumo gerado com sucesso: {arquivo_resumo}")
    except Exception as e:
        print(f"Erro ao gerar resumo: {e}")
    
    # Exibir estatísticas finais
    fim = time.time()
    tempo_total = fim - inicio
    print("\nEstatísticas do processamento:")
    print(f"Total de municípios processados: {municipios_processados}")
    print(f"Total de atividades encontradas: {total_atividades}")
    print(f"Total de atividades processadas: {atividades_processadas}")
    print(f"Tempo total de processamento: {tempo_total:.2f} segundos")
    print(f"Relatório gerado: {arquivo_relatorio}")
    print(f"Resumo gerado: {arquivo_resumo}")

if __name__ == "__main__":
    print("Iniciando processamento de atividades por município...")
    processar_dados()
    print("Processamento concluído!")