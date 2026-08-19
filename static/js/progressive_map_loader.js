/**
 * Sistema de Carregamento Progressivo para Mapas
 * Carrega dados baseado na visão do usuário e pré-carrega áreas adjacentes
 */
class ProgressiveMapLoader {
    constructor(map, options = {}) {
        this.map = map;
        this.options = {
            debounceTime: 300,
            preloadDelay: 1000,
            maxCacheSize: 10,
            zoomThreshold: 12,
            ...options
        };
        
        // Cache de dados carregados
        this.cache = new Map();
        this.loadedAreas = new Set();
        this.preloadedAreas = new Set();
        
        // Controle de requisições
        this.currentRequest = null;
        this.preloadRequest = null;
        
        // Marcadores e camadas
        this.markersLayer = null;
        this.objectsLayers = {
            posto_transformador: null,
            chave_faca: null,
            chave_fusivel: null,
            ra: null
        };
        
        // Filtros atuais
        this.currentFilters = {
            municipio: '',
            empresa: ''
        };
        
        this.init();
    }
    
    init() {
        // Cria camadas para marcadores
        this.createLayers();
        
        // Configura eventos do mapa
        this.setupMapEvents();
        
        // Carregamento inicial
        this.loadInitialData();
    }
    
    createLayers() {
        // Camada principal de marcadores
        this.markersLayer = L.layerGroup().addTo(this.map);
        
        // Camadas para objetos
        this.objectsLayers.posto_transformador = L.layerGroup();
        this.objectsLayers.chave_faca = L.layerGroup();
        this.objectsLayers.chave_fusivel = L.layerGroup();
        this.objectsLayers.ra = L.layerGroup();
        
        // Adiciona controle de camadas se não existir
        if (!this.map.layersControl) {
            const overlays = {
                "Postes": this.markersLayer,
                "Transformadores": this.objectsLayers.posto_transformador,
                "Chaves Faca": this.objectsLayers.chave_faca,
                "Chaves Fusível": this.objectsLayers.chave_fusivel,
                "Religadores (RA)": this.objectsLayers.ra
            };
            
            this.map.layersControl = L.control.layers(null, overlays).addTo(this.map);
        }
    }
    
    setupMapEvents() {
        // Debounce para eventos de movimento
        this.debouncedLoadData = this.debounce(() => {
            this.loadViewportData();
        }, this.options.debounceTime);
        
        // Eventos do mapa
        this.map.on('moveend', this.debouncedLoadData);
        this.map.on('zoomend', this.debouncedLoadData);
        
        // Pré-carregamento com delay
        this.map.on('moveend', () => {
            setTimeout(() => {
                this.preloadAdjacentAreas();
            }, this.options.preloadDelay);
        });
    }
    
    async loadInitialData() {
        const bounds = this.map.getBounds();
        await this.loadViewportData(bounds);
    }
    
    async loadViewportData(customBounds = null) {
        try {
            // Cancela requisição anterior se existir
            if (this.currentRequest) {
                this.currentRequest.abort();
            }
            
            const bounds = customBounds || this.map.getBounds();
            const zoom = this.map.getZoom();
            
            // Gera chave do cache
            const cacheKey = this.generateCacheKey(bounds, zoom);
            
            // Verifica cache
            if (this.cache.has(cacheKey)) {
                const cachedData = this.cache.get(cacheKey);
                this.renderData(cachedData);
                return;
            }
            
            // Mostra indicador de carregamento
            this.showLoadingIndicator();
            
            // Prepara dados da requisição
            const requestData = {
                bounds: {
                    north: bounds.getNorth(),
                    south: bounds.getSouth(),
                    east: bounds.getEast(),
                    west: bounds.getWest()
                },
                zoom: zoom,
                municipio: this.currentFilters.municipio,
                empresa: this.currentFilters.empresa
            };
            
            // Faz requisição
            this.currentRequest = new AbortController();
            const response = await fetch('/map-data/viewport', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData),
                signal: this.currentRequest.signal
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success) {
                // Adiciona ao cache
                this.addToCache(cacheKey, data);
                
                // Renderiza dados
                this.renderData(data);
                
                // Marca área como carregada
                this.loadedAreas.add(cacheKey);
                
                console.log(`Carregados ${data.total_pontos} pontos para o viewport`);
            } else {
                throw new Error(data.error || 'Erro desconhecido');
            }
            
        } catch (error) {
            if (error.name !== 'AbortError') {
                console.error('Erro ao carregar dados do viewport:', error);
                this.showErrorMessage('Erro ao carregar dados do mapa');
            }
        } finally {
            this.hideLoadingIndicator();
            this.currentRequest = null;
        }
    }
    
    /**
     * Pré-carrega dados de áreas adjacentes ao viewport atual
     */
    async preloadAdjacentAreas() {
        if (!this.map || this.isLoading) return;
        
        try {
            const bounds = this.map.getBounds();
            const zoom = this.map.getZoom();
            
            // Só pré-carrega em zooms maiores para evitar sobrecarga
            if (zoom < this.options.zoomThreshold) return;
            
            const requestData = {
                bounds: {
                    north: bounds.getNorth(),
                    south: bounds.getSouth(),
                    east: bounds.getEast(),
                    west: bounds.getWest()
                },
                zoom: zoom,
                municipio: this.currentFilters.municipio || '',
                empresa: this.currentFilters.empresa || ''
            };
            
            const response = await fetch('/map-data/preload', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData)
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            if (data.success && data.pontos) {
                // Armazena dados pré-carregados no cache
                const cacheKey = this.generateCacheKey(data.expanded_bounds, zoom);
                this.cache.set(cacheKey, {
                    data: data,
                    timestamp: Date.now(),
                    preloaded: true
                });
                
                console.log(`Pré-carregados ${data.pontos.length} pontos para áreas adjacentes`);
            }
            
        } catch (error) {
            console.warn('Erro no pré-carregamento:', error);
        }
    }
    
    renderData(data) {
        // Limpa marcadores existentes
        this.markersLayer.clearLayers();
        
        // Limpa camadas de objetos
        Object.values(this.objectsLayers).forEach(layer => {
            layer.clearLayers();
        });
        
        // Renderiza pontos
        if (data.pontos && data.pontos.length > 0) {
            this.renderPoints(data.pontos);
        }
        
        // Renderiza objetos
        if (data.objetos) {
            this.renderObjects(data.objetos);
        }
    }
    
    renderPoints(pontos) {
        const statusColors = {
            'disponivel': '#28a745',
            'possivel_disponivel': '#ffc107',
            'indisponivel': '#dc3545'
        };
        
        pontos.forEach(ponto => {
            const color = statusColors[ponto.status] || '#6c757d';
            
            const marker = L.circleMarker([ponto.lat, ponto.lng], {
                radius: 4,
                fillColor: color,
                color: color,
                weight: 2,
                opacity: 0.8,
                fillOpacity: 0.6
            });
            
            // Popup com informações
            const popupContent = `
                <div style="min-width: 180px;">
                    <h6 style="margin-bottom: 5px;">ID: ${ponto.id}</h6>
                    <p style="margin-bottom: 5px;">Status: <span style="color: ${color}; font-weight: bold;">
                        ${ponto.status.toUpperCase()}
                    </span></p>
                    <p style="margin-bottom: 5px;">Município: ${ponto.municipio || 'N/A'}</p>
                    <p style="margin-bottom: 5px;">Empresa: ${ponto.empresa || 'N/A'}</p>
                    <div class="d-flex justify-content-between mt-2">
                        <button 
                            onclick="mostrarDetalhes('${ponto.id}')" 
                            style="background-color: #E66C37; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">
                            Ver Detalhes
                        </button>
                        <button 
                            onclick="toggleSelecao('${ponto.id}', '${ponto.lat}', '${ponto.lng}'); return false;" 
                            style="background-color: #007bff; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer;">
                            Selecionar
                        </button>
                    </div>
                </div>
            `;
            
            marker.bindPopup(popupContent);
            marker.bindTooltip(`ID: ${ponto.id}`);
            
            this.markersLayer.addLayer(marker);
        });
    }
    
    renderObjects(objetos) {
        const objectColors = {
            'posto_transformador': '#FF6B35',
            'chave_faca': '#4ECDC4',
            'chave_fusivel': '#45B7D1',
            'ra': '#96CEB4'
        };
        
        Object.entries(objetos).forEach(([tipo, lista]) => {
            const layer = this.objectsLayers[tipo];
            if (!layer) return;
            
            lista.forEach(objeto => {
                const color = objectColors[tipo] || '#6c757d';
                
                if (tipo === 'posto_transformador') {
                    // Transformadores são pontos únicos
                    const marker = L.marker([objeto.latitude, objeto.longitude], {
                        icon: L.divIcon({
                            className: 'custom-div-icon',
                            html: `<div style="background-color: ${color}; width: 12px; height: 12px; border-radius: 50%; border: 2px solid white;"></div>`,
                            iconSize: [16, 16],
                            iconAnchor: [8, 8]
                        })
                    });
                    
                    const popupContent = `
                        <div>
                            <h6>${objeto.nome || 'Posto Transformador'}</h6>
                            <p>Tipo: Posto Transformador</p>
                            <p>Município: ${objeto.municipio || 'N/A'}</p>
                        </div>
                    `;
                    
                    marker.bindPopup(popupContent);
                    layer.addLayer(marker);
                } else {
                    // Outros objetos têm coordenadas de início e fim
                    if (objeto.latitude_inicio && objeto.longitude_inicio && 
                        objeto.latitude_fim && objeto.longitude_fim) {
                        
                        const polyline = L.polyline([
                            [objeto.latitude_inicio, objeto.longitude_inicio],
                            [objeto.latitude_fim, objeto.longitude_fim]
                        ], {
                            color: color,
                            weight: 3,
                            opacity: 0.8
                        });
                        
                        const popupContent = `
                            <div>
                                <h6>${objeto.nome || tipo.replace('_', ' ').toUpperCase()}</h6>
                                <p>Tipo: ${tipo.replace('_', ' ').toUpperCase()}</p>
                                <p>Município: ${objeto.municipio || 'N/A'}</p>
                            </div>
                        `;
                        
                        polyline.bindPopup(popupContent);
                        layer.addLayer(polyline);
                    }
                }
            });
        });
    }
    
    // Métodos de filtro
    setFilters(filters) {
        this.currentFilters = { ...this.currentFilters, ...filters };
        this.clearCache();
        this.loadViewportData();
    }
    
    // Gerenciamento de cache
    generateCacheKey(bounds, zoom) {
        if (bounds.north !== undefined) {
            return `${bounds.north}_${bounds.south}_${bounds.east}_${bounds.west}_${zoom}_${this.currentFilters.municipio}_${this.currentFilters.empresa}`;
        } else {
            return `${bounds.getNorth()}_${bounds.getSouth()}_${bounds.getEast()}_${bounds.getWest()}_${zoom}_${this.currentFilters.municipio}_${this.currentFilters.empresa}`;
        }
    }
    
    addToCache(key, data) {
        // Remove itens antigos se o cache estiver cheio
        if (this.cache.size >= this.options.maxCacheSize) {
            const firstKey = this.cache.keys().next().value;
            this.cache.delete(firstKey);
        }
        
        this.cache.set(key, {
            ...data,
            timestamp: Date.now()
        });
    }
    
    clearCache() {
        this.cache.clear();
        this.loadedAreas.clear();
        this.preloadedAreas.clear();
    }
    
    // Utilitários
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
    
    showLoadingIndicator() {
        if (!this.loadingIndicator) {
            this.loadingIndicator = L.control({ position: 'topright' });
            this.loadingIndicator.onAdd = function() {
                const div = L.DomUtil.create('div', 'loading-indicator');
                div.innerHTML = '<div class="spinner-border spinner-border-sm" role="status"><span class="sr-only">Carregando...</span></div>';
                div.style.cssText = 'background: white; padding: 5px; border-radius: 3px; box-shadow: 0 1px 3px rgba(0,0,0,0.3);';
                return div;
            };
        }
        this.loadingIndicator.addTo(this.map);
    }
    
    hideLoadingIndicator() {
        if (this.loadingIndicator) {
            this.map.removeControl(this.loadingIndicator);
        }
    }
    
    showErrorMessage(message) {
        console.error(message);
        // Aqui você pode adicionar uma notificação visual para o usuário
    }
    
    // Método para refresh manual
    refresh() {
        this.clearCache();
        this.loadViewportData();
    }
    
    // Cleanup
    destroy() {
        if (this.currentRequest) {
            this.currentRequest.abort();
        }
        if (this.preloadRequest) {
            this.preloadRequest.abort();
        }
        
        this.map.off('moveend', this.debouncedLoadData);
        this.map.off('zoomend', this.debouncedLoadData);
        
        this.clearCache();
    }
}

// Torna a classe disponível globalmente
window.ProgressiveMapLoader = ProgressiveMapLoader;