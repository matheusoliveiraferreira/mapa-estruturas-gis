import json

# Carregar o JSON
with open("sorocaba copy.json", "r", encoding="utf-8") as f:
    dados = json.load(f)

# Remover os campos indesejados
for item in dados:
    for campo in ["ocupantes", "empresas_ocupantes", "atividade", "empresa", 'id', 'status']:
        item.pop(campo, None)

# Salvar o novo JSON sem esses campos
with open("sorocab.json", "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, indent=4)
