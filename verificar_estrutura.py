import pandas as pd

for arquivo in ['switch.xlsx', 'fuse.xlsx', 'recloser.xlsx']:
    print(f'\n=== {arquivo} ===')
    try:
        df = pd.read_excel(f'EQUIPAMENTOS/{arquivo}')
        print('Colunas:', df.columns.tolist())
        if len(df) > 0:
            print('Primeira linha:', df.iloc[0].to_dict())
        else:
            print('Arquivo vazio')
    except Exception as e:
        print(f'Erro ao ler {arquivo}: {e}')