import random
import json

features = []

for i in range(1_000_000):
    lon = random.uniform(-74, -34)  # Brasil
    lat = random.uniform(-33, 5)

    features.append({
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "id": i,
            "nome": f"Ponto {i}",
            "tipo": random.choice(["A", "B", "C"]),
            "status": random.choice(["Ativo", "Inativo", "Pendente"]),
            "valor": random.randint(1, 9999),
            "prioridade": random.choice(["Alta", "Média", "Baixa"])
        }
    })

geojson = {"type": "FeatureCollection", "features": features}

with open("pontos_3m.geojson", "w") as f:
    json.dump(geojson, f)

print("Arquivo criado: pontos_3m.geojson (~400 MB)")
