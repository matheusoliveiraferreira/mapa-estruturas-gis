import subprocess
import time


inicio = time.time()
subprocess.call(['python', 'scripts/juntar_dados.py'])

subprocess.call(['python', 'scripts/extracao_total.py'])


subprocess.call(['python', 'scripts/juncao_equipamentos.py'])

subprocess.call(['python', 'scripts/extrair_projetos_pp.py'])

subprocess.call(['python', 'scripts/formatar_ocupantes.py'])
subprocess.call(['python', 'scripts/formatar_coordenadas.py'])

subprocess.call(['python', 'processar_atividades.py'])

subprocess.call(['python', 'processar_objetos.py'])


subprocess.call(['python', 'data_processor.py'])


final = time.time()

total = final - inicio

print(f"TEMPO TOTAL DE EXECUÇÃO EM SEGUNDOS {total:.2f}  :) jamon")