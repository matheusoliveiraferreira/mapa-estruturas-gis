@app.route('/visualizar_mapa', methods=['POST'])
@login_required
def visualizar_mapa():
    """
    Gera o mapa com base nos filtros selecionados e retorna o HTML diretamente.
    """
    municipio = request.form.get('municipio', '')
    empresa = request.form.get('empresa', '')
    
    conn = get_db_connection()
    query = 'SELECT new_id, original_id, latitude, longitude, status, municipio, empresa FROM id_mapping WHERE 1=1'
    params = []
    
    if municipio:
        query += ' AND municipio = ?'
        params.append(municipio)
    
    if empresa:
        query += ' AND empresa = ?'
        params.append(empresa)
    
    pontos = conn.execute(query, params).fetchall()
    conn.close()
    
    # Cria o mapa
    if pontos:
        # Verifica se as coordenadas do primeiro ponto são válidas
        try:
            lat = float(pontos[0]['latitude'])
            lng = float(pontos[0]['longitude'])
            if lat != 0 and lng != 0:
                coords = [lat, lng]
            else:
                # Coordenadas padrão para Sorocaba se as coordenadas forem zero
                coords = [-23.5015, -47.4526]
        except (ValueError, TypeError):
            # Coordenadas padrão para Sorocaba em caso de erro
            coords = [-23.5015, -47.4526]
            print("Erro ao converter coordenadas do primeiro ponto. Usando coordenadas padrão.")
    else:
        # Coordenadas padrão se não houver pontos
        coords = [-23.5015, -47.4526]
        print("Nenhum ponto encontrado. Usando coordenadas padrão.")
    
    mapa = folium.Map(location=coords, zoom_start=18, tiles=None)
    folium.TileLayer('OpenStreetMap', name='Padrão OSM').add_to(mapa)
    
    # Adiciona os pontos ao mapa
    pontos_adicionados = 0
    for ponto in pontos:
        try:
            # Verifica se as coordenadas são válidas
            try:
                lat = float(ponto['latitude'])
                lng = float(ponto['longitude'])
                
                if lat == 0 and lng == 0:
                    continue  # Pula pontos com coordenadas inválidas
            except (ValueError, TypeError):
                print(f"Erro nas coordenadas do ponto {ponto['new_id']}: {ponto['latitude']}, {ponto['longitude']}")
                continue
            
            # Cria o popup com link para detalhes
            popup_html = f"""
            <div style="min-width: 180px;">
                <h6 style="margin-bottom: 5px;">ID: {ponto['new_id']}</h6>
                <p style="margin-bottom: 5px;">Status: <span style="color: {STATUS_COLORS.get(ponto['status'], 'gray')}; font-weight: bold;">
                    {ponto['status'].upper()}
                </span></p>
                <div class="d-flex justify-content-between mb-2">
                    <button 
                        onclick="parent.mostrarDetalhes({ponto['new_id']})" 
                        style="background-color: #E66C37; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; width: 48%;">
                        Ver Detalhes
                    </button>
                    <button 
                        id="select-btn-{ponto['new_id']}" 
                        onclick="selectPointById({ponto['new_id']})" 
                        style="background-color: #007bff; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; width: 48%;">
                        Selecionar
                    </button>
                </div>
            </div>
            """
            
            # Adiciona o ponto ao mapa com ID para referência no JavaScript
            circle = folium.CircleMarker(
                location=[lat, lng],
                radius=6,  # Raio maior para facilitar o clique
                color=STATUS_COLORS.get(ponto['status'], 'gray'),
                fill=True,
                fill_color=STATUS_COLORS.get(ponto['status'], 'gray'),
                fill_opacity=0.8,
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"ID: {ponto['new_id']}",
                name=f"ponto_{ponto['new_id']}"
            )
            
            # Adiciona o círculo ao mapa
            circle.add_to(mapa)
            pontos_adicionados += 1
        except Exception as e:
            print(f"Erro ao adicionar ponto {ponto.get('new_id', 'desconhecido')} ao mapa: {e}")
            continue
    
    print(f"Total de {pontos_adicionados} pontos adicionados ao mapa de {len(pontos)} registros.")
    
    # Se nenhum ponto foi adicionado, adiciona um marcador padrão
    if pontos_adicionados == 0:
        folium.Marker(
            location=coords,
            popup="Nenhum ponto válido encontrado com os filtros atuais."
        ).add_to(mapa)
    
    # Prepara os dados dos pontos para o JavaScript
    pontos_js = []
    for p in pontos:
        try:
            pontos_js.append({
                'id': p['new_id'],
                'lat': float(p['latitude']),
                'lng': float(p['longitude'])
            })
        except:
            pass
    
    # Adiciona script para definir os atributos data-lat e data-lng no círculo
    circle_attr_script = f"""
    <script>
        document.addEventListener('DOMContentLoaded', function() {{
            setTimeout(function() {{
                var circles = document.querySelectorAll('.leaflet-interactive');
                var pontos = {json.dumps(pontos_js)};
                
                circles.forEach(function(circle) {{
                    // Tenta encontrar o ponto correspondente pelo nome
                    var name = circle.getAttribute('name');
                    if (name && name.startsWith('ponto_')) {{
                        var id = name.replace('ponto_', '');
                        
                        // Encontra o ponto com esse ID
                        for (var i = 0; i < pontos.length; i++) {{
                            if (pontos[i].id == id) {{
                                circle.setAttribute('data-ponto-id', pontos[i].id);
                                circle.setAttribute('data-lat', pontos[i].lat);
                                circle.setAttribute('data-lng', pontos[i].lng);
                                break;
                            }}
                        }}
                    }}
                }});
                
                console.log('Atributos definidos para ' + circles.length + ' círculos');
            }}, 500);
        }});
    </script>
    """
    mapa.get_root().html.add_child(folium.Element(circle_attr_script))
    
    # Adiciona JavaScript para gerenciar a seleção de pontos e seleção por polígono
    selection_js = """
    <script>
        // Objeto global para armazenar os pontos selecionados
        window.selectedPoints = {};
        
        // Variáveis para seleção por polígono
        var polygonMode = false;
        var polygonPoints = [];
        var polygonLayer = null;
        var tempPolygonLayer = null;
        
        // Função para selecionar um ponto
        window.selectPoint = function(id, lat, lng, buttonElement) {
            console.log('Selecionando ponto:', id, lat, lng);
            
            // Converte para números se forem strings
            id = parseInt(id);
            lat = parseFloat(lat);
            lng = parseFloat(lng);
            
            // Verifica se o ponto já está selecionado
            var isSelected = window.selectedPoints[id] ? true : false;
            
            // Encontrar o círculo correspondente ao ponto
            var circles = document.querySelectorAll('.leaflet-interactive');
            var targetCircle = null;
            
            circles.forEach(function(circle) {
                if (circle.getAttribute('data-ponto-id') == id) {
                    targetCircle = circle;
                }
            });
            
            if (!targetCircle) {
                console.error('Círculo não encontrado para o ponto:', id);
                return;
            }
            
            if (isSelected) {
                // Desmarca o ponto
                delete window.selectedPoints[id];
                
                // Restaura a cor original
                var originalColor = targetCircle.getAttribute('data-original-color') || '';
                targetCircle.setAttribute('fill', originalColor);
                targetCircle.setAttribute('stroke', originalColor);
                
                // Atualiza o texto do botão
                if (buttonElement) {
                    buttonElement.textContent = 'Selecionar';
                    buttonElement.style.backgroundColor = '#007bff';
                }
                
                console.log('Ponto desmarcado:', id);
            } else {
                // Marca o ponto
                window.selectedPoints[id] = { id: id, lat: lat, lng: lng };
                
                // Salvar a cor original se ainda não estiver salva
                if (!targetCircle.getAttribute('data-original-color')) {
                    targetCircle.setAttribute('data-original-color', targetCircle.getAttribute('fill') || 'gray');
                }
                
                // Mudar para laranja
                targetCircle.setAttribute('fill', 'orange');
                targetCircle.setAttribute('stroke', 'orange');
                
                // Atualiza o texto do botão
                if (buttonElement) {
                    buttonElement.textContent = 'Desmarcar';
                    buttonElement.style.backgroundColor = '#fd7e14';
                }
                
                console.log('Ponto marcado:', id);
            }
            
            // Notificar a janela pai sobre a mudança na seleção
            try {
                parent.postMessage({
                    action: 'updateSelection',
                    selectedPoints: Object.keys(window.selectedPoints).map(function(key) {
                        return window.selectedPoints[key];
                    })
                }, '*');
                
                // Tentar chamar a função toggleSelecao do pai diretamente
                if (parent.toggleSelecao) {
                    parent.toggleSelecao(id, lat, lng, !isSelected);
                }
            } catch (e) {
                console.error('Erro ao comunicar com a janela pai:', e);
            }
        }
        
        // Função para selecionar um ponto pelo ID
        window.selectPointById = function(id) {
            console.log('selectPointById chamado para ID:', id);
            
            // Encontra o círculo correspondente ao ponto
            var circles = document.querySelectorAll('.leaflet-interactive');
            var targetCircle = null;
            var lat = null;
            var lng = null;
            
            circles.forEach(function(circle) {
                if (circle.getAttribute('data-ponto-id') == id) {
                    targetCircle = circle;
                    lat = parseFloat(circle.getAttribute('data-lat'));
                    lng = parseFloat(circle.getAttribute('data-lng'));
                }
            });
            
            if (!targetCircle || lat === null || lng === null) {
                console.error('Círculo não encontrado ou coordenadas inválidas para o ponto:', id);
                return;
            }
            
            // Encontra o botão de seleção
            var buttonElement = document.getElementById('select-btn-' + id);
            
            // Chama a função de seleção com os parâmetros encontrados
            window.selectPoint(id, lat, lng, buttonElement);
        }
        
        // Função para iniciar o modo de seleção por polígono
        function startPolygonSelection() {
            if (!map) {
                alert('Mapa não inicializado. Tente novamente em alguns segundos.');
                return;
            }
            
            if (polygonMode) {
                // Já está no modo polígono, então cancela
                cancelPolygonSelection();
                return;
            }
            
            console.log('Iniciando modo de seleção por polígono');
            polygonMode = true;
            polygonPoints = [];
            
            // Mudar o cursor para indicar o modo de desenho
            document.body.style.cursor = 'crosshair';
            
            // Mudar o texto do botão
            var polygonButton = document.querySelector('.polygon-button');
            if (polygonButton) {
                polygonButton.textContent = 'Cancelar Seleção';
                polygonButton.style.backgroundColor = '#dc3545';
            }
            
            // Adicionar evento de clique no mapa
            map.on('click', addPolygonPoint);
            
            // Mostrar instruções
            var instructionDiv = document.createElement('div');
            instructionDiv.id = 'polygon-instructions';
            instructionDiv.style.position = 'absolute';
            instructionDiv.style.top = '10px';
            instructionDiv.style.left = '50%';
            instructionDiv.style.transform = 'translateX(-50%)';
            instructionDiv.style.backgroundColor = 'rgba(0, 0, 0, 0.7)';
            instructionDiv.style.color = 'white';
            instructionDiv.style.padding = '10px';
            instructionDiv.style.borderRadius = '5px';
            instructionDiv.style.zIndex = '1000';
            instructionDiv.innerHTML = 'Clique no mapa para adicionar pontos ao polígono. Adicione pelo menos 3 pontos.';
            document.body.appendChild(instructionDiv);
        }
        
        // Função para adicionar um ponto ao polígono
        function addPolygonPoint(e) {
            var latlng = e.latlng;
            console.log('Adicionando ponto ao polígono:', latlng.lat, latlng.lng);
            polygonPoints.push([latlng.lat, latlng.lng]);
            
            // Remover polígono anterior se existir
            if (polygonLayer) {
                map.removeLayer(polygonLayer);
            }
            
            // Desenhar o polígono atual
            if (polygonPoints.length >= 2) {
                var polygonLatLngs = [...polygonPoints];
                if (polygonPoints.length >= 3) {
                    // Fechar o polígono
                    polygonLatLngs.push(polygonPoints[0]);
                }
                polygonLayer = L.polyline(polygonLatLngs, {color: 'red', weight: 2}).addTo(map);
            }
            
            // Se tiver pelo menos 3 pontos, mostrar botão para concluir
            if (polygonPoints.length >= 3 && !document.getElementById('finish-polygon-button')) {
                var finishButton = document.createElement('button');
                finishButton.id = 'finish-polygon-button';
                finishButton.innerHTML = 'Concluir seleção';
                finishButton.style.position = 'absolute';
                finishButton.style.bottom = '150px';
                finishButton.style.left = '10px';
                finishButton.style.zIndex = '999';
                finishButton.style.backgroundColor = '#28a745';
                finishButton.style.color = 'white';
                finishButton.style.border = '2px solid rgba(0,0,0,0.2)';
                finishButton.style.borderRadius = '4px';
                finishButton.style.padding = '10px 20px';
                finishButton.style.fontSize = '16px';
                finishButton.style.fontWeight = 'bold';
                finishButton.style.cursor = 'pointer';
                finishButton.style.boxShadow = '0 1px 5px rgba(0,0,0,0.65)';
                finishButton.onclick = finishPolygonSelection;
                document.body.appendChild(finishButton);
                
                // Atualizar instruções
                var instructionDiv = document.getElementById('polygon-instructions');
                if (instructionDiv) {
                    instructionDiv.innerHTML = 'Clique em "Concluir seleção" para selecionar todos os pontos dentro do polígono.';
                }
            }
        }
        
        // Função para concluir a seleção por polígono
        function finishPolygonSelection() {
            if (polygonPoints.length < 3) {
                alert('Adicione pelo menos 3 pontos para formar um polígono.');
                return;
            }
            
            console.log('Concluindo seleção por polígono');
            
            // Criar um polígono para verificar quais pontos estão dentro
            var polygon = L.polygon(polygonPoints);
            
            // Verificar todos os círculos e selecionar os que estão dentro do polígono
            var circles = document.querySelectorAll('.leaflet-interactive');
            var pointsInPolygon = [];
            
            circles.forEach(function(circle) {
                var lat = parseFloat(circle.getAttribute('data-lat'));
                var lng = parseFloat(circle.getAttribute('data-lng'));
                var id = circle.getAttribute('data-ponto-id');
                
                if (lat && lng && id) {
                    var latlng = L.latLng(lat, lng);
                    
                    // Verificar se o ponto está dentro do polígono
                    if (polygon.getBounds().contains(latlng) && isPointInPolygon(latlng, polygonPoints)) {
                        pointsInPolygon.push(parseInt(id));
                    }
                }
            });
            
            console.log('Pontos dentro do polígono:', pointsInPolygon);
            
            // Selecionar todos os pontos encontrados
            pointsInPolygon.forEach(function(id) {
                if (!window.selectedPoints[id]) {
                    selectPointById(id);
                }
            });
            
            // Limpar o modo de seleção por polígono
            cancelPolygonSelection();
        }
        
        // Função para cancelar a seleção por polígono
        function cancelPolygonSelection() {
            console.log('Cancelando seleção por polígono');
            polygonMode = false;
            polygonPoints = [];
            
            // Remover polígono se existir
            if (polygonLayer) {
                map.removeLayer(polygonLayer);
                polygonLayer = null;
            }
            
            // Restaurar cursor
            document.body.style.cursor = 'auto';
            
            // Restaurar botão de polígono
            var polygonButton = document.querySelector('.polygon-button');
            if (polygonButton) {
                polygonButton.textContent = 'Selecionar Área';
                polygonButton.style.backgroundColor = '#007bff';
            }
            
            // Remover botão de concluir
            var finishButton = document.getElementById('finish-polygon-button');
            if (finishButton) {
                finishButton.remove();
            }
            
            // Remover instruções
            var instructionDiv = document.getElementById('polygon-instructions');
            if (instructionDiv) {
                instructionDiv.remove();
            }
            
            // Remover evento de clique
            map.off('click', addPolygonPoint);
        }
        
        // Função para verificar se um ponto está dentro de um polígono
        function isPointInPolygon(point, polygon) {
            var x = point.lng, y = point.lat;
            var inside = false;
            
            for (var i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
                var xi = polygon[i][1], yi = polygon[i][0];
                var xj = polygon[j][1], yj = polygon[j][0];
                
                var intersect = ((yi > y) != (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi);
                if (intersect) inside = !inside;
            }
            
            return inside;
        }
    </script>
    """
    mapa.get_root().html.add_child(folium.Element(selection_js))
    
    # Adiciona controles e legenda
    criar_legenda(mapa)
    mapa.add_child(MeasureControl())
    
    # Adiciona botão para seleção por polígono
    polygon_button_js = """
    <script>
        document.addEventListener('DOMContentLoaded', function() {
            // Adiciona o botão de seleção por polígono
            var polygonButton = document.createElement('button');
            polygonButton.className = 'polygon-button';
            polygonButton.innerHTML = 'Selecionar Área';
            polygonButton.style.position = 'absolute';
            polygonButton.style.bottom = '100px';
            polygonButton.style.left = '10px';
            polygonButton.style.zIndex = '999';
            polygonButton.style.backgroundColor = '#007bff';
            polygonButton.style.color = 'white';
            polygonButton.style.border = '2px solid rgba(0,0,0,0.2)';
            polygonButton.style.borderRadius = '4px';
            polygonButton.style.padding = '10px 20px';
            polygonButton.style.fontSize = '16px';
            polygonButton.style.fontWeight = 'bold';
            polygonButton.style.cursor = 'pointer';
            polygonButton.style.boxShadow = '0 1px 5px rgba(0,0,0,0.65)';
            polygonButton.onclick = startPolygonSelection;
            document.body.appendChild(polygonButton);
            
            // Expõe o mapa globalmente para uso nas funções de seleção por polígono
            window.map = document.querySelector('.leaflet-container')._leaflet_map;
        });
    </script>
    """
    mapa.get_root().html.add_child(folium.Element(polygon_button_js))
    
    # Renderiza o mapa para HTML
    mapa_html = mapa._repr_html_()
    
    # Retorna o HTML diretamente
    return mapa_html
