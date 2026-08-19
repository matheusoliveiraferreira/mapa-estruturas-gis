import requests
import time
import json

# Dados de teste
dados_postes = [
    {
        'id': 1,
        'numero': 'P001',
        'latitude': -23.550520,
        'longitude': -46.633308,
        'altura': 10,
        'tipo': 'Concreto',
        'atividade': '123456',
        'qtd_empresas_ocupantes': 2,
        'ocupantes': ['Empresa A', 'Empresa B'],
        'empresas_ocupantes': ['Empresa A', 'Empresa B']
    },
    {
        'id': 2,
        'numero': 'P002',
        'latitude': -23.551520,
        'longitude': -46.634308,
        'altura': 12,
        'tipo': 'Madeira',
        'atividade': '123456',
        'qtd_empresas_ocupantes': 1,
        'ocupantes': ['Empresa C'],
        'empresas_ocupantes': ['Empresa C']
    }
]

# URL da API
api_url = 'http://localhost:5046/process-map-data'

# Payload com request_id específico
api_payload = {
    'postes': dados_postes,
    'request_id': '123456',  # Usando o número da atividade como request_id
    'metadata': {
        'source': 'teste_api',
        'activity_number': '123456',
        'user_id': 'teste',
        'timestamp': time.time()
    }
}

print("Enviando requisição para a API...")
print(f"Request ID: {api_payload['request_id']}")

try:
    # Enviar requisição para a API
    response = requests.post(
        api_url,
        json=api_payload,
        headers={'Content-Type': 'application/json'},
        timeout=30
    )
    
    # Verificar resposta
    if response.status_code == 200:
        result = response.json()
        print("\nResposta da API:")
        print(json.dumps(result, indent=2))
        
        # Verificar se o request_id foi mantido
        if result.get('request_id') == api_payload['request_id']:
            print("\n✅ Sucesso! O request_id foi mantido corretamente.")
        else:
            print(f"\n❌ Erro! O request_id foi alterado: {result.get('request_id')}")
            
        # Verificar os arquivos gerados
        print("\nArquivos gerados:")
        for file in result.get('generated_files', []):
            print(f"- {file['filename']}")
            # Verificar se o nome do arquivo contém apenas o request_id (sem timestamp)
            expected_filename = f"postes_{api_payload['request_id']}.xlsx"
            if file['filename'] == expected_filename:
                print(f"  ✅ O arquivo tem o formato correto: {file['filename']}")
            else:
                print(f"  ❌ O arquivo tem formato incorreto. Esperado: {expected_filename}, Atual: {file['filename']}")
    else:
        print(f"\n❌ Erro na requisição: {response.status_code}")
        print(response.text)
        
except Exception as e:
    print(f"\n❌ Erro ao enviar requisição: {str(e)}")