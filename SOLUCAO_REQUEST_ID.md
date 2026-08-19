# Solução para o Problema do Request ID

## Problema Identificado

Foram identificados dois problemas no arquivo `app_v2_clean.py` na API (pasta `mapa_api`):

1. A API estava gerando um novo UUID aleatório para o `request_id` em vez de usar o valor recebido do aplicativo principal (pasta `mapa_login`).

2. Os nomes dos arquivos gerados incluíam um timestamp, resultando em nomes como `postes_20240520_153045_123456.xlsx` em vez de simplesmente `postes_123456.xlsx`.

Trecho problemático no código original:

```python
# Em app_v2_clean.py
@app.route('/process-map-data', methods=['POST'])
def process_map_data():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Nenhum dado JSON fornecido'}), 400

        request_id = str(uuid.uuid4())[:8]  # Gera um novo UUID aleatório
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # ...
        filename = f"{equipment_type}_{timestamp}_{request_id}.xlsx"
```

## Solução Implementada

A solução implementada resolve ambos os problemas:

1. Modificamos o código para usar o `request_id` recebido do payload em vez de gerar um novo UUID.

2. Removemos o timestamp dos nomes dos arquivos, usando apenas o `request_id` para nomear os arquivos.

Trecho corrigido:

```python
# Em app_v2_clean.py (modificado)
@app.route('/process-map-data', methods=['POST'])
def process_map_data():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Nenhum dado JSON fornecido'}), 400

        # Usar o request_id recebido do payload ou gerar um novo se não existir
        request_id = data.get('request_id', str(uuid.uuid4())[:8])
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')  # Mantido para uso interno, não no nome do arquivo
        # ...
        
        # Usar apenas o request_id como nome do arquivo, sem timestamp
        filename = f"postes_{request_id}.xlsx"
```

## Arquivos Criados

1. **`app_v2_clean_modificado.py`**: Versão corrigida do arquivo `app_v2_clean.py` que usa o `request_id` recebido do payload e remove o timestamp dos nomes dos arquivos.

2. **`teste_api_request_id.py`**: Script de teste para verificar se a modificação funciona corretamente, enviando um payload com `request_id` específico e verificando se ele é mantido nos arquivos gerados.

## Como Implementar a Solução

1. Substitua o arquivo `app_v2_clean.py` na pasta `mapa_api` pelo arquivo `app_v2_clean_modificado.py` criado nesta solução.

   ```
   copy "C:\Users\matheus\Desktop\mapa_login\app_v2_clean_modificado.py" "C:\Users\matheus\Desktop\mapa_api\app_v2_clean.py"
   ```

2. Reinicie o servidor da API.

3. Execute o script de teste para verificar se a solução funciona corretamente:

   ```
   python "C:\Users\matheus\Desktop\mapa_login\teste_api_request_id.py"
   ```

## Resultado Esperado

Após a implementação da solução, os arquivos gerados pela API terão nomes como `postes_123456.xlsx`, onde `123456` é o número da atividade enviado como `request_id` pelo aplicativo principal, sem incluir o timestamp no nome do arquivo.