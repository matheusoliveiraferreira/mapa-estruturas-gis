import folium
import json

# Carregar o arquivo JSON
with open("sorocaba.json", "r", encoding="utf-8") as f:
    dados = json.load(f)

# Pega o centro aproximado do mapa
lat_centro = sum([p["latitude"] for p in dados]) / len(dados)
lon_centro = sum([p["longitude"] for p in dados]) / len(dados)

# Cria o mapa
m = folium.Map(location=[lat_centro, lon_centro], zoom_start=14)

# Função para definir cor
def definir_cor(qtd):
    if qtd <= 4:
        return "green"
    elif qtd == 5:
        return "yellow"
    else:
        return "red"

# Adiciona marcadores
for p in dados:
    cor = definir_cor(p["qtd_empresas_ocupantes"])
    folium.CircleMarker(
        location=[p["latitude"], p["longitude"]],
        radius=4,  # tamanho do círculo
        color=cor,  # borda
        fill=True,
        fill_color=cor,
        fill_opacity=0.8,
        popup=f"ID: {p['id']}<br>Qtd Ocupantes: {p['qtd_empresas_ocupantes']}"
    ).add_to(m)

# Salva o mapa em HTML
m.save("mapa.html")
