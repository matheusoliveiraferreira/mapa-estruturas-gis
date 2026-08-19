import pandas as pd
import numpy as np

# Carregar o arquivo gerado
df = pd.read_excel('PIRA_com_empresas.xlsx')

print('Colunas do arquivo gerado:')
print(df.columns.tolist())

print('\nExemplos com múltiplas atividades:')
multiplas = df[
    df['ATIVIDADE'].astype(str).str.contains(',', na=False) & 
    (df['EMPRESAS_OCUPANTES_STR'].notna()) & 
    (df['EMPRESAS_OCUPANTES_STR'] != '') &
    (df['EMPRESAS_OCUPANTES_STR'] != 'nan')
].head(5)

for _, row in multiplas.iterrows():
    print(f'ATIVIDADE: {row["ATIVIDADE"]} -> EMPRESAS: {row["EMPRESAS_OCUPANTES_STR"]}')

print('\nExemplos com atividade única:')
unicas = df[
    (~df['ATIVIDADE'].astype(str).str.contains(',', na=False)) & 
    (df['EMPRESAS_OCUPANTES_STR'].notna()) & 
    (df['EMPRESAS_OCUPANTES_STR'] != '') &
    (df['EMPRESAS_OCUPANTES_STR'] != 'nan')
].head(5)

for _, row in unicas.iterrows():
    print(f'ATIVIDADE: {row["ATIVIDADE"]} -> EMPRESAS: {row["EMPRESAS_OCUPANTES_STR"]}')

print('\nEstatísticas:')
print(f'Total de linhas: {len(df)}')

# Contar linhas com empresas válidas (não vazias e não NaN)
com_empresas = df[
    (df['EMPRESAS_OCUPANTES_STR'].notna()) & 
    (df['EMPRESAS_OCUPANTES_STR'] != '') &
    (df['EMPRESAS_OCUPANTES_STR'] != 'nan')
]

sem_empresas = df[
    (df['EMPRESAS_OCUPANTES_STR'].isna()) | 
    (df['EMPRESAS_OCUPANTES_STR'] == '') |
    (df['EMPRESAS_OCUPANTES_STR'] == 'nan')
]

print(f'Linhas com empresas válidas: {len(com_empresas)}')
print(f'Linhas sem empresas: {len(sem_empresas)}')

# Verificar se há casos com múltiplas empresas para uma mesma atividade
print('\nVerificando casos com múltiplas empresas:')
multiplas_empresas = df[
    (df['EMPRESAS_OCUPANTES_STR'].notna()) &
    (df['EMPRESAS_OCUPANTES_STR'].str.contains(',', na=False))
]
print(f'Linhas com múltiplas empresas: {len(multiplas_empresas)}')

if len(multiplas_empresas) > 0:
    print('Exemplos:')
    for _, row in multiplas_empresas.head(3).iterrows():
        print(f'ATIVIDADE: {row["ATIVIDADE"]} -> EMPRESAS: {row["EMPRESAS_OCUPANTES_STR"]}')

# Verificar algumas atividades que não foram encontradas
print('\nExemplos de atividades sem correspondência:')
sem_correspondencia = df[
    (df['ATIVIDADE'].notna()) & 
    (df['ATIVIDADE'].astype(str) != 'nan') &
    ((df['EMPRESAS_OCUPANTES_STR'].isna()) | (df['EMPRESAS_OCUPANTES_STR'] == '') | (df['EMPRESAS_OCUPANTES_STR'] == 'nan'))
].head(5)

for _, row in sem_correspondencia.iterrows():
    print(f'ATIVIDADE: {row["ATIVIDADE"]} -> SEM EMPRESA ENCONTRADA')