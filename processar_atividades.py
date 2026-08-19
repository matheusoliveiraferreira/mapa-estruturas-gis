import pandas as pd
import numpy as np
import re

def processar_atividades():
    print("Carregando arquivos...")

    df_pira = pd.read_excel('ARQUIVOS/postes_totais.xlsx')
    df_comp = pd.read_excel('ARQUIVOS/projetos_ocupantes_filtrado.xlsx')

    print(f"PIRA: {len(df_pira)} linhas")
    print(f"Comparativo: {len(df_comp)} linhas")

    # --- Criação do mapeamento atividade -> empresas ---
    atividade_empresas = {}
    for _, row in df_comp.iterrows():
        atividade = str(row['ATIVIDADE']).strip()
        empresa = str(row['EMPRESA_OCUPANTE']).strip()
        if not atividade:
            continue
        if atividade not in atividade_empresas:
            atividade_empresas[atividade] = []
        if empresa not in atividade_empresas[atividade]:
            atividade_empresas[atividade].append(empresa)

    print(f"Total de atividades únicas no comparativo: {len(atividade_empresas)}")

    # --- Função para buscar empresas por atividade ---
    def buscar_empresas(atividades_str):
        if pd.isna(atividades_str):
            return []
        atividades_lista = [a.strip() for a in re.split(r'[,/]', str(atividades_str)) if a.strip()]
        empresas_encontradas = []
        for atividade in atividades_lista:
            if atividade in atividade_empresas:
                empresas_encontradas.extend(atividade_empresas[atividade])
        return empresas_encontradas

    # --- Aplicar regra das atividades ---
    df_pira['EMPRESAS_OCUPANTES'] = df_pira['ATIVIDADE'].apply(buscar_empresas)

    # --- Função de normalização (preserva TODAS as empresas do mapeamento) ---
    def normalizar_empresas(empresas_existentes):
        # Converte para maiúsculas e remove espaços extras
        empresas = [str(e).upper().strip() for e in empresas_existentes if e]

        # --- Normalização APENAS de nomes equivalentes (não adiciona nem remove empresas) ---
        nomes_padrao = {
            'EMPRESA B D T S/A EMBRATEL': 'CLARO S/A',
            'EMBRATEL': 'CLARO S/A',
            'CLARO S.A.': 'CLARO S/A',
            'CLARO SA': 'CLARO S/A',
            'TELEFONICA BRASIL S.A.': 'TELEFONICA BRASIL SA',
            'TELEFONICA BRASIL S/A': 'TELEFONICA BRASIL SA',
            'TELEFONICA S.A.': 'TELEFONICA BRASIL SA',
            'TELEFONICA S/A': 'TELEFONICA BRASIL SA',
            'TIM S.A.': 'TIM S/A',
            'TIM SA': 'TIM S/A'
        }

        empresas_normalizadas = []
        for empresa in empresas:
            empresa_normalizada = empresa
            # Verifica se o nome da empresa contém alguma das chaves para normalizar
            for chave, valor in nomes_padrao.items():
                if chave in empresa_normalizada:
                    empresa_normalizada = valor
                    break
            empresas_normalizadas.append(empresa_normalizada)

        # --- Remove duplicatas preservando ordem ---
        empresas_finais = []
        for e in empresas_normalizadas:
            if e not in empresas_finais:
                empresas_finais.append(e)

        return empresas_finais

    # --- Aplicar normalização (preserva todas as empresas do mapeamento) ---
    df_pira['EMPRESAS_OCUPANTES'] = df_pira['EMPRESAS_OCUPANTES'].apply(normalizar_empresas)

    # --- Converter lista em string ---
    df_pira['EMPRESAS_OCUPANTES_STR'] = df_pira['EMPRESAS_OCUPANTES'].apply(
        lambda x: ', '.join(x) if x else ''
    )

    print(f"\nLinhas com empresas encontradas: {(df_pira['EMPRESAS_OCUPANTES_STR'] != '').sum()}")
    print(f"Linhas sem empresas: {(df_pira['EMPRESAS_OCUPANTES_STR'] == '').sum()}")

    print("\nExemplos de resultados:")
    exemplos = df_pira[df_pira['EMPRESAS_OCUPANTES_STR'] != ''].head(10)
    for _, row in exemplos.iterrows():
        print(f"ATIVIDADE: {row['ATIVIDADE']} -> EMPRESAS: {row['EMPRESAS_OCUPANTES_STR']}")

    print("\nSalvando arquivo postes_totais.xlsx atualizado...")
    df_pira.to_excel('ARQUIVOS/postes_totais.xlsx', index=False)
    print("Arquivo salvo com sucesso!")

    return df_pira

if __name__ == "__main__":
    processar_atividades()
