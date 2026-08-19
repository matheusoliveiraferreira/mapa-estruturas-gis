import pandas as pd
import re

# Carregar arquivos
df_postes = pd.read_excel('ARQUIVOS/postes_totais.xlsx')
df_mapeamento = pd.read_excel('ARQUIVOS/projetos_ocupantes_filtrado.xlsx')

# Buscar poste específico
poste_id = 2212397
poste = df_postes[df_postes['Id'] == poste_id]

if len(poste) == 0:
    print(f"Poste {poste_id} não encontrado!")
else:
    print("=" * 80)
    print(f"ANÁLISE DO POSTE {poste_id}")
    print("=" * 80)
    
    atividades_str = str(poste['ATIVIDADE'].values[0])
    print(f"\nATIVIDADES (string original):\n{atividades_str}")
    
    # Separar atividades
    atividades_lista = [a.strip() for a in re.split(r'[,/]', atividades_str) if a.strip()]
    print(f"\nATIVIDADES (lista separada): {len(atividades_lista)} atividades")
    for i, ativ in enumerate(atividades_lista, 1):
        print(f"  {i}. {ativ}")
    
    print("\n" + "=" * 80)
    print("MAPEAMENTO ATIVIDADE -> EMPRESA")
    print("=" * 80)
    
    todas_empresas = []
    for i, atividade in enumerate(atividades_lista, 1):
        # Buscar no arquivo de mapeamento
        empresas = df_mapeamento[df_mapeamento['ATIVIDADE'].astype(str).str.strip() == atividade]['EMPRESA_OCUPANTE'].unique()
        
        print(f"\n{i}. ATIVIDADE: {atividade}")
        if len(empresas) > 0:
            print(f"   EMPRESAS ENCONTRADAS: {len(empresas)}")
            for emp in empresas:
                print(f"   - {emp}")
                todas_empresas.append(emp)
        else:
            print(f"   ❌ NÃO ENCONTRADA NO ARQUIVO DE MAPEAMENTO")
    
    print("\n" + "=" * 80)
    print("EMPRESAS ACUMULADAS (com duplicatas)")
    print("=" * 80)
    print(f"Total: {len(todas_empresas)} empresas")
    for i, emp in enumerate(todas_empresas, 1):
        print(f"{i}. {emp}")
    
    print("\n" + "=" * 80)
    print("EMPRESAS ÚNICAS (após remoção de duplicatas)")
    print("=" * 80)
    empresas_unicas = []
    for emp in todas_empresas:
        if emp not in empresas_unicas:
            empresas_unicas.append(emp)
    
    print(f"Total: {len(empresas_unicas)} empresas únicas")
    for i, emp in enumerate(empresas_unicas, 1):
        print(f"{i}. {emp}")
    
    print("\n" + "=" * 80)
    print("RESULTADO FINAL NO SISTEMA")
    print("=" * 80)
    if 'EMPRESAS_OCUPANTES_STR' in poste.columns:
        empresas_sistema = poste['EMPRESAS_OCUPANTES_STR'].values[0]
        print(f"EMPRESAS_OCUPANTES_STR:\n{empresas_sistema}")
        
        empresas_sistema_lista = [e.strip() for e in str(empresas_sistema).split(',') if e.strip()]
        print(f"\nQuantidade final: {len(empresas_sistema_lista)} empresas")
    else:
        print("Coluna EMPRESAS_OCUPANTES_STR não existe")
    
    print("\n" + "=" * 80)
    print("DIAGNÓSTICO")
    print("=" * 80)
    print(f"✓ Atividades no poste: {len(atividades_lista)}")
    print(f"✓ Empresas encontradas no mapeamento: {len(todas_empresas)}")
    print(f"✓ Empresas únicas (sem duplicatas): {len(empresas_unicas)}")
    if 'EMPRESAS_OCUPANTES_STR' in poste.columns:
        print(f"✓ Empresas no resultado final: {len(empresas_sistema_lista)}")
        
        if len(empresas_sistema_lista) < len(atividades_lista):
            print(f"\n⚠️  PROBLEMA IDENTIFICADO:")
            print(f"   Esperado: {len(atividades_lista)} empresas (1 por atividade)")
            print(f"   Obtido: {len(empresas_sistema_lista)} empresas")
            print(f"   Diferença: {len(atividades_lista) - len(empresas_sistema_lista)} empresas faltando")
