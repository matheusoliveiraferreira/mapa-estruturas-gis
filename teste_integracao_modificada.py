#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Teste da integração modificada do mapa_login com a mapa_api
Testa se a função exportar_selecao_excel modificada funciona corretamente
"""

import requests
import json
import time

def fazer_login(session):
    """Faz login no sistema para obter uma sessão válida"""
    login_url = 'http://localhost:5045/login'
    
    # Dados de login (você pode precisar ajustar estes dados)
    login_data = {
        'username': 'admin',  # Ajuste conforme necessário
        'password': 'admin'   # Ajuste conforme necessário
    }
    
    try:
        # Primeiro, pega a página de login para obter possíveis tokens CSRF
        response = session.get(login_url)
        
        # Faz o login
        response = session.post(login_url, data=login_data)
        
        if response.status_code == 200 and 'login' not in response.url:
            print("✅ Login realizado com sucesso")
            return True
        else:
            print(f"❌ Falha no login. Status: {response.status_code}")
            print(f"URL final: {response.url}")
            return False
            
    except Exception as e:
        print(f"❌ Erro no login: {str(e)}")
        return False

def testar_exportacao_modificada():
    """Testa a exportação Excel modificada via API"""
    
    # Cria uma sessão para manter cookies
    session = requests.Session()
    
    print("=== TESTE DA INTEGRAÇÃO MODIFICADA ===")
    
    # Primeiro faz login
    if not fazer_login(session):
        print("❌ Não foi possível fazer login. Teste abortado.")
        return
    
    # URL do endpoint modificado
    url = 'http://localhost:5045/exportar_selecao_excel'
    
    # Dados de teste simulando uma seleção de pontos
    dados_teste = {
        'ids': ['12345', '67890', '11111'],  # IDs de exemplo
        'numero_atividade': 'TESTE_INTEGRACAO_2024',
        'pontos': []  # Vazio pois estamos testando com IDs
    }
    
    print(f"Enviando requisição para: {url}")
    print(f"Dados: {json.dumps(dados_teste, indent=2)}")
    print("\n" + "="*50 + "\n")
    
    try:
        # Faz a requisição usando a sessão autenticada
        response = session.post(
            url,
            json=dados_teste,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Headers: {dict(response.headers)}")
        print(f"Conteúdo da resposta (primeiros 500 chars): {response.text[:500]}")
        
        if response.status_code == 200:
            try:
                resultado = response.json()
                print("\n✅ SUCESSO! Resposta da API:")
                print(json.dumps(resultado, indent=2, ensure_ascii=False))
                
                # Verifica se os campos esperados estão presentes
                campos_esperados = ['success', 'message', 'download_url', 'api_base_url']
                campos_presentes = [campo for campo in campos_esperados if campo in resultado]
                campos_ausentes = [campo for campo in campos_esperados if campo not in resultado]
                
                print(f"\n📋 Campos presentes: {campos_presentes}")
                if campos_ausentes:
                    print(f"⚠️  Campos ausentes: {campos_ausentes}")
                
                if resultado.get('success'):
                    print("\n🎉 Integração funcionando corretamente!")
                    if resultado.get('download_url'):
                        print(f"📁 URL de download: {resultado['download_url']}")
                    if resultado.get('api_base_url'):
                        print(f"🌐 Base URL da API: {resultado['api_base_url']}")
                else:
                    print(f"\n❌ Falha na operação: {resultado.get('message')}")
                    
            except json.JSONDecodeError:
                print("\n⚠️ Resposta não é JSON válido. Conteúdo completo:")
                print(response.text)
                return
                
        else:
            print(f"\n❌ ERRO HTTP {response.status_code}")
            print(f"Resposta: {response.text[:1000]}")
            
    except requests.exceptions.ConnectionError:
        print("\n🔌 ERRO: Não foi possível conectar ao mapa_login")
        print("Verifique se o servidor está rodando em http://localhost:5045")
    except requests.exceptions.Timeout:
        print("\n⏰ ERRO: Timeout na requisição")
    except Exception as e:
        print(f"\n💥 ERRO INESPERADO: {str(e)}")
        import traceback
        print(traceback.format_exc())

def verificar_apis_rodando():
    """Verifica se as APIs necessárias estão rodando"""
    print("\n=== VERIFICAÇÃO DAS APIs ===")
    
    # Verifica mapa_login
    try:
        response = requests.get('http://localhost:5045', timeout=5)
        print("✅ mapa_login está rodando (porta 5045)")
    except:
        print("❌ mapa_login NÃO está rodando (porta 5045)")
    
    # Verifica mapa_api
    try:
        response = requests.get('http://localhost:5046', timeout=5)
        print("✅ mapa_api está rodando (porta 5046)")
    except:
        print("❌ mapa_api NÃO está rodando (porta 5046)")
    
    print("\n" + "="*50 + "\n")

def testar_sem_login():
    """Testa a exportação diretamente, simulando dados completos"""
    print("\n=== TESTE ALTERNATIVO (SEM LOGIN) ===")
    print("Testando diretamente a lógica da API com dados simulados...")
    
    # Simula dados completos de postes
    dados_postes = [
        {
            'id': '12345',
            'latitude': -23.5505,
            'longitude': -46.6333,
            'status': 'disponivel',
            'municipio': 'São Paulo',
            'empresa': 'Empresa Teste',
            'atividade': 'TESTE_2024',
            'qtd_empresas_ocupantes': 1,
            'ocupantes': ['Empresa A'],
            'empresas_ocupantes': ['Empresa A']
        },
        {
            'id': '67890',
            'latitude': -23.5506,
            'longitude': -46.6334,
            'status': 'possivel_disponivel',
            'municipio': 'São Paulo',
            'empresa': 'Empresa Teste 2',
            'atividade': 'TESTE_2024',
            'qtd_empresas_ocupantes': 2,
            'ocupantes': ['Empresa B', 'Empresa C'],
            'empresas_ocupantes': ['Empresa B', 'Empresa C']
        }
    ]
    
    # Testa diretamente a API externa
    api_url = 'http://localhost:5046/process-map-data'
    
    api_payload = {
        'postes': dados_postes,
        'request_id': 'TESTE_2024',
        'metadata': {
            'source': 'teste_integracao',
            'activity_number': 'TESTE_2024',
            'user_id': 'teste',
            'timestamp': time.time()
        }
    }
    
    try:
        print(f"Enviando dados diretamente para: {api_url}")
        response = requests.post(
            api_url,
            json=api_payload,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        if response.status_code == 200:
            resultado = response.json()
            print("\n✅ API externa funcionando! Resposta:")
            print(json.dumps(resultado, indent=2, ensure_ascii=False))
        else:
            print(f"\n❌ Erro na API externa: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"\n❌ Erro ao testar API externa: {str(e)}")

if __name__ == '__main__':
    print("🚀 INICIANDO TESTE DA INTEGRAÇÃO MODIFICADA")
    print(f"⏰ Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    verificar_apis_rodando()
    testar_exportacao_modificada()
    testar_sem_login()
    
    print("\n🏁 TESTE CONCLUÍDO")