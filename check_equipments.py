import pandas as pd
import os

equipment_files = ['fuse.xlsx', 'transformer.xlsx', 'switch.xlsx', 'recloser.xlsx']

for file in equipment_files:
    filepath = os.path.join('EQUIPAMENTOS', file)
    if os.path.exists(filepath):
        df = pd.read_excel(filepath)
        print(f'\n{file}:')
        print('Colunas:', df.columns.tolist())
        print('Total registros:', len(df))
        print('Primeiras 2 linhas:')
        print(df.head(2))
    else:
        print(f'\n{file}: Arquivo não encontrado')