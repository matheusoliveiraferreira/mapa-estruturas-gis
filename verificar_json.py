import json

# Carregar o arquivo JSON de Salto
with open('data/json/salto.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Filtrar registros com empresas ocupantes
registros_com_empresas = [r for r in data if r['qtd_empresas_ocupantes'] > 0]
registros_multiplas_empresas = [r for r in data if r['qtd_empresas_ocupantes'] > 1]

print(f'Total de registros em Salto: {len(data)}')
print(f'Registros com empresas ocupantes: {len(registros_com_empresas)}')
print(f'Registros com múltiplas empresas: {len(registros_multiplas_empresas)}')

if registros_multiplas_empresas:
    print('\nExemplos de registros com múltiplas empresas:')
    for i, registro in enumerate(registros_multiplas_empresas[:3]):
        print(f'{i+1}. ID: {registro["id"]}')
        print(f'   Empresas: {registro["empresas_ocupantes"]}')
        print(f'   Quantidade: {registro["qtd_empresas_ocupantes"]}')
        print(f'   Atividade: {registro["atividade"]}')
        print()
else:
    print('\nNenhum registro com múltiplas empresas encontrado em Salto.')

print('\nExemplos de registros com empresas únicas:')
for i, registro in enumerate(registros_com_empresas[:3]):
    print(f'{i+1}. ID: {registro["id"]}')
    print(f'   Empresas: {registro["empresas_ocupantes"]}')
    print(f'   Quantidade: {registro["qtd_empresas_ocupantes"]}')
    print(f'   Atividade: {registro["atividade"]}')
    print()

# Verificar estatísticas gerais
print('\nEstatísticas das empresas ocupantes:')
empresas_count = {}
for registro in registros_com_empresas:
    for empresa in registro['empresas_ocupantes']:
        empresas_count[empresa] = empresas_count.get(empresa, 0) + 1

print('Top 5 empresas mais frequentes:')
for empresa, count in sorted(empresas_count.items(), key=lambda x: x[1], reverse=True)[:5]:
    print(f'  {empresa}: {count} registros')