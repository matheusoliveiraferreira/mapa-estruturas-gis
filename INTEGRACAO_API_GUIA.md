# 📋 Guia de Integração: mapa_login ↔ mapa_api

## 🎯 Objetivo
Este guia explica como integrar o sistema `mapa_login` com a API `mapa_api` para gerar arquivos Excel com os dados dos postes selecionados.

## 🔍 Problema Identificado
O sistema `mapa_login` atualmente gera arquivos Excel localmente. Para usar a API `mapa_api`, é necessário:
1. Enviar os dados dos postes selecionados para a API
2. Receber as URLs de download dos arquivos gerados
3. Permitir que o usuário baixe os arquivos da API

## 📊 Estrutura dos Dados

### Dados dos Postes (JSON)
Cada poste deve conter todos os campos disponíveis:

```json
{
  "id": "451502",
  "latitude": -23.3860931197271,
  "longitude": -47.568660847696,
  "status": "disponivel",
  "municipio": "SOROCABA",
  "empresa": "",
  "ocupantes": "",
  "empresas_ocupantes": [],
  "qtd_empresas_ocupantes": 0,
  "atividade": "nan"
}
```

### Payload para a API
```json
{
  "postes": [
    // Array com todos os postes selecionados
  ],
  "numero_atividade": "ATIVIDADE_123"
}
```

## 🔧 Implementação no mapa_login

### 1. Modificar a função `exportar_selecao_excel()`

**Localização:** `app.py`, linha ~1571

**Mudanças necessárias:**

```python
@app.route('/exportar_selecao_excel', methods=['POST'])
@login_required
def exportar_selecao_excel():
    """Exporta os pontos selecionados via API externa."""
    try:
        data = request.json
        ids = data.get('ids', [])
        numero_atividade = data.get('numero_atividade', '')
        user_id = session.get('user_id')
        
        if not ids or not numero_atividade:
            return jsonify({
                'success': False,
                'message': 'IDs e número da atividade são obrigatórios.'
            })
        
        # 1. Buscar dados completos dos postes selecionados
        postes_completos = []
        ids_str = [str(id_val) for id_val in ids]
        
        municipios = data_processor.obter_municipios()
        for municipio in municipios:
            dados_municipio = data_processor.obter_dados_municipio(municipio)
            for ponto in dados_municipio:
                if str(ponto.get('id', '')) in ids_str:
                    postes_completos.append(ponto)
        
        if not postes_completos:
            return jsonify({
                'success': False,
                'message': 'Nenhum dado encontrado para os IDs selecionados.'
            })
        
        # 2. Enviar dados para a API externa
        api_response = enviar_para_api_externa(postes_completos, numero_atividade)
        
        if api_response and api_response.get('success'):
            # 3. Registrar atividade
            log_user_activity(
                user_id=user_id,
                activity_type='export',
                description=f'Exportação via API - {len(postes_completos)} pontos - Atividade {numero_atividade}',
                details=json.dumps({
                    'format': 'excel_api',
                    'num_points': len(postes_completos),
                    'numero_atividade': numero_atividade,
                    'api_response': api_response
                }),
                ip_address=request.remote_addr
            )
            
            # 4. Retornar URLs de download da API
            return jsonify({
                'success': True,
                'message': 'Arquivo Excel gerado com sucesso via API!',
                'api_response': api_response,
                'download_urls': [f['download_url'] for f in api_response.get('generated_files', [])]
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Erro ao processar dados na API externa.'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro na exportação: {str(e)}'
        }), 500

def enviar_para_api_externa(postes_data, numero_atividade):
    """Envia dados para a API externa e retorna a resposta."""
    import requests
    
    API_BASE_URL = "http://192.168.1.3:5046"  # Configurar conforme necessário
    API_ENDPOINT = f"{API_BASE_URL}/process-map-data"
    
    payload = {
        "postes": postes_data,
        "numero_atividade": numero_atividade
    }
    
    try:
        response = requests.post(
            API_ENDPOINT,
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Erro na API: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Erro ao conectar com API: {str(e)}")
        return None
```

### 2. Atualizar o Frontend (JavaScript)

**Localização:** `templates/dashboard.html`

**Modificar a função `exportarSelecaoExcel()`:**

```javascript
function exportarSelecaoExcel() {
    const pontosSelecionados = obterPontosSelecionados();
    const numeroAtividade = prompt('Digite o número da atividade:');
    
    if (!numeroAtividade) {
        alert('Número da atividade é obrigatório!');
        return;
    }
    
    if (pontosSelecionados.length === 0) {
        alert('Selecione pelo menos um ponto no mapa.');
        return;
    }
    
    const ids = pontosSelecionados.map(p => p.id);
    
    fetch('/exportar_selecao_excel', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            ids: ids,
            numero_atividade: numeroAtividade
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Mostrar URLs de download
            const downloadUrls = data.download_urls || [];
            if (downloadUrls.length > 0) {
                let message = 'Arquivos gerados com sucesso!\n\nURLs de download:\n';
                downloadUrls.forEach((url, index) => {
                    message += `${index + 1}. ${url}\n`;
                });
                alert(message);
                
                // Abrir primeira URL automaticamente
                window.open(downloadUrls[0], '_blank');
            } else {
                alert('Arquivos gerados, mas URLs não disponíveis.');
            }
        } else {
            alert('Erro ao gerar arquivo Excel: ' + (data.message || 'Erro desconhecido'));
        }
    })
    .catch(error => {
        console.error('Erro:', error);
        alert('Erro ao comunicar com o servidor.');
    });
}
```

## 🌐 Configuração da API

### URLs da API
- **Local:** `http://localhost:5046`
- **Rede:** `http://192.168.1.3:5046`
- **Endpoint:** `/process-map-data`

### Resposta da API
```json
{
  "success": true,
  "message": "Dados processados com sucesso!",
  "api_base_url": "http://192.168.1.3:5046",
  "request_id": "abc123",
  "generated_files": [
    {
      "filename": "postes_20250913_132913_abc123.xlsx",
      "equipment_type": "postes",
      "records_count": 150,
      "download_url": "http://192.168.1.3:5046/download/postes_20250913_132913_abc123.xlsx",
      "filepath": "generated_files\\postes_20250913_132913_abc123.xlsx"
    }
  ],
  "log_file": "processing_log_20250913_132913_abc123.json"
}
```

## ✅ Vantagens da Integração

1. **Centralização:** Todos os arquivos Excel são gerados em um local centralizado
2. **URLs de Download:** Usuários podem baixar arquivos diretamente da API
3. **Rastreabilidade:** Cada geração tem um ID único
4. **Escalabilidade:** API pode processar múltiplas requisições
5. **Consistência:** Formato padronizado dos arquivos Excel

## 🧪 Testes

Use os scripts de teste criados:
- `test_complete_data.py` - Testa envio de dados completos
- `exemplo_integracao_api.py` - Demonstra fluxo completo

## 📝 Próximos Passos

1. ✅ API funcionando e gerando URLs de download
2. 🔄 Implementar mudanças no `mapa_login`
3. 🧪 Testar integração completa
4. 🚀 Deploy em produção

---

**Status:** ✅ API pronta para integração  
**Data:** 13/09/2025  
**Versão:** 1.0