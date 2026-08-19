import folium
import json

# Carrega o GeoJSON
with open("pontos_300k.geojson") as f:
    data = json.load(f)

# Cria o mapa
m = folium.Map(location=[-15, -55], zoom_start=4)

# Adiciona os 300 mil pontos
folium.GeoJson(
    data,
    name="Pontos"
).add_to(m)

# Salva o arquivo HTML
m.save("folium_300k.html")

print("folium_300k.html criado.")
