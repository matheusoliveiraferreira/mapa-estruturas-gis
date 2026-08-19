# Guia de Instalação - Sistema Mapa de Postes

## 📋 Visão Geral

Este guia explica como instalar o Sistema Mapa de Postes em outras máquinas e configurar a funcionalidade de atualização automática de arquivos.

## 🔧 Requisitos do Sistema

### Requisitos Mínimos
- **Sistema Operacional**: Windows 10/11, Linux (Ubuntu 18.04+), macOS 10.15+
- **Python**: Versão 3.8 ou superior
- **RAM**: 4GB mínimo, 8GB recomendado
- **Espaço em Disco**: 2GB livres
- **Conexão com Internet**: Para download de dependências e arquivos

### Verificação de Requisitos
```bash
# Verificar versão do Python
python --version
# ou
python3 --version

# Verificar pip
pip --version
```

## 🚀 Instalação Automática

### Windows

1. **Baixe os arquivos do sistema** para uma pasta local
2. **Execute o instalador**:
   ```cmd
   # Clique duas vezes no arquivo
   install_package.bat
   
   # Ou execute via linha de comando
   install_package.bat
   ```

### Linux/macOS

1. **Baixe os arquivos do sistema** para uma pasta local
2. **Torne o script executável e execute**:
   ```bash
   chmod +x install_package.sh
   ./install_package.sh
   ```

### Instalação Manual

Se preferir instalar manualmente:

```bash
# Execute o instalador Python diretamente
python installer.py --source /caminho/para/arquivos/fonte

# Com diretório de instalação personalizado
python installer.py --source /caminho/fonte --install-dir /caminho/instalacao
```

## 📁 Estrutura de Instalação

Após a instalação, a seguinte estrutura será criada:

```
MapaPostes/
├── app.py                    # Aplicação principal
├── data_processor.py         # Processador de dados
├── file_updater.py          # Sistema de atualização
├── installer.py             # Instalador
├── requirements.txt         # Dependências Python
├── start.bat               # Script de inicialização (Windows)
├── start.sh                # Script de inicialização (Linux/Mac)
├── update_files.py         # Script de atualização manual
├── api_config.json         # Configuração da API
├── download_config.json    # Configuração de downloads
├── ARQUIVOS/               # Dados principais
├── EQUIPAMENTOS/           # Dados de equipamentos
├── data/                   # Dados processados
│   └── json/              # Arquivos JSON por município
├── database/              # Banco de dados
├── templates/             # Templates HTML
├── static/                # Arquivos estáticos
├── exports/               # Arquivos exportados
├── backups/               # Backups automáticos
├── generated_files/       # Arquivos gerados pela API
├── temp/                  # Arquivos temporários
└── logs/                  # Logs do sistema
```

## ⚙️ Configuração Inicial

### 1. Configuração da API

Edite o arquivo `api_config.json`:

```json
{
  "api_config": {
    "host": "127.0.0.1",
    "port": 5045,
    "base_url": "http://127.0.0.1:5045",
    "generated_files_path": "generated_files"
  }
}
```

### 2. Configuração de Downloads Automáticos

Edite o arquivo `download_config.json`:

```json
{
  "download_config": {
    "enabled": true,
    "check_interval_hours": 24,
    "retry_attempts": 3,
    "timeout_seconds": 300,
    "backup_old_files": true,
    "files": {
      "dados_principais": {
        "url": "https://SEU_SERVIDOR.com/dados/dados_unidos.xlsx",
        "local_path": "dados_unidos.xlsx",
        "description": "Arquivo principal com dados dos postes",
        "required": true,
        "check_hash": true
      },
      "equipamentos_fuse": {
        "url": "https://SEU_SERVIDOR.com/equipamentos/fuse.xlsx",
        "local_path": "EQUIPAMENTOS/fuse.xlsx",
        "description": "Dados dos fusíveis",
        "required": true,
        "check_hash": true
      }
    }
  }
}
```

**Parâmetros de Configuração:**

- `enabled`: Habilita/desabilita downloads automáticos
- `check_interval_hours`: Intervalo entre verificações (em horas)
- `retry_attempts`: Número de tentativas em caso de falha
- `timeout_seconds`: Timeout para downloads (em segundos)
- `backup_old_files`: Criar backup antes de substituir arquivos
- `check_hash`: Verificar se arquivo foi modificado antes de baixar

### 3. URLs dos Arquivos

**IMPORTANTE**: Você deve atualizar as URLs no arquivo `download_config.json` para apontar para seu servidor de arquivos.

Exemplo de URLs que você deve configurar:
- `https://seu-servidor.com/dados/dados_unidos.xlsx`
- `https://seu-servidor.com/equipamentos/fuse.xlsx`
- `https://seu-servidor.com/equipamentos/recloser.xlsx`
- `https://seu-servidor.com/equipamentos/switch.xlsx`
- `https://seu-servidor.com/equipamentos/transformer.xlsx`

## 🔄 Sistema de Atualização Automática

### Funcionamento

O sistema de atualização automática:

1. **Verifica periodicamente** se há arquivos novos no servidor
2. **Compara hashes** para detectar mudanças
3. **Cria backups** dos arquivos antigos
4. **Baixa e substitui** arquivos atualizados
5. **Registra logs** de todas as operações

### Atualização Manual

Para forçar atualização de todos os arquivos:

```bash
# Windows
python update_files.py

# Linux/Mac
python3 update_files.py
```

### Verificação de Arquivos

Para verificar se todos os arquivos obrigatórios estão presentes:

```bash
python file_updater.py --check
```

### Logs de Atualização

Os logs são salvos em `file_updater.log`:

```
2024-01-15 10:30:00 - file_updater - INFO - Iniciando atualização de 5 arquivos
2024-01-15 10:30:05 - file_updater - INFO - Arquivo dados_principais atualizado com sucesso
2024-01-15 10:30:10 - file_updater - INFO - Atualização concluída: 5/5 arquivos atualizados
```

## 🚀 Inicialização do Sistema

### Windows
```cmd
# Execute o arquivo batch
start.bat

# Ou via linha de comando
python app.py
```

### Linux/macOS
```bash
# Execute o script shell
./start.sh

# Ou via linha de comando
python3 app.py
```

### Acesso ao Sistema

Após inicializar, acesse:
- **URL**: http://localhost:5045
- **Usuário padrão**: admin
- **Senha padrão**: admin123

**⚠️ IMPORTANTE**: Altere a senha padrão após o primeiro login!

## 🔐 Configuração de Usuários

### Primeiro Acesso

1. Acesse http://localhost:5045
2. Faça login com `admin` / `admin123`
3. Vá para **Administração** → **Usuários**
4. **Altere a senha do admin**
5. **Crie novos usuários** conforme necessário

### Níveis de Acesso

- **Admin**: Acesso completo ao sistema
- **User**: Acesso limitado às funcionalidades básicas

## 📊 Monitoramento e Manutenção

### Logs do Sistema

Os logs são salvos em:
- `file_updater.log` - Logs de atualização de arquivos
- `data_processor.log` - Logs de processamento de dados
- `backup_system.log` - Logs de backup

### Backups Automáticos

O sistema cria backups automáticos em:
- `backups/files/` - Backups de arquivos substituídos
- `backups/database/` - Backups do banco de dados

### Manutenção Periódica

1. **Verifique logs** regularmente
2. **Monitore espaço em disco** (backups podem acumular)
3. **Teste atualizações** em ambiente de desenvolvimento
4. **Mantenha URLs atualizadas** no arquivo de configuração

## 🛠️ Solução de Problemas

### Problemas Comuns

#### Erro: "Python não encontrado"
```bash
# Instale Python 3.8+
# Windows: https://www.python.org/downloads/
# Ubuntu: sudo apt install python3 python3-pip
# CentOS: sudo yum install python3 python3-pip
```

#### Erro: "Módulo não encontrado"
```bash
# Reinstale dependências
pip install -r requirements.txt
```

#### Erro: "Porta 5045 em uso"
```bash
# Altere a porta no api_config.json
# Ou pare o processo que está usando a porta
```

#### Downloads falhando
1. Verifique conectividade com internet
2. Confirme se URLs estão corretas
3. Verifique logs em `file_updater.log`
4. Teste URLs manualmente no navegador

### Logs de Erro

Para debugar problemas:

```bash
# Visualizar logs em tempo real
tail -f file_updater.log

# Verificar últimas linhas
tail -20 file_updater.log
```

## 📞 Suporte

### Verificação de Status

```bash
# Verificar arquivos obrigatórios
python file_updater.py --check

# Forçar atualização
python file_updater.py --force

# Executar com logs detalhados
python file_updater.py --daemon
```

### Informações do Sistema

Para reportar problemas, inclua:
- Versão do Python (`python --version`)
- Sistema operacional
- Logs relevantes
- Configuração atual (`download_config.json`)

## 🔄 Atualizações do Sistema

Para atualizar o próprio sistema:

1. **Baixe a nova versão** dos arquivos
2. **Pare o sistema** atual
3. **Execute o instalador** novamente
4. **Verifique configurações** após atualização

## 📝 Notas Importantes

- ✅ **Sempre teste** em ambiente de desenvolvimento primeiro
- ✅ **Mantenha backups** dos arquivos de configuração
- ✅ **Monitore logs** regularmente
- ✅ **Atualize URLs** quando necessário
- ⚠️ **Não compartilhe** credenciais de acesso
- ⚠️ **Altere senhas padrão** imediatamente

---

## 📋 Checklist de Instalação

- [ ] Requisitos do sistema verificados
- [ ] Python 3.8+ instalado
- [ ] Sistema instalado com sucesso
- [ ] Configuração da API ajustada
- [ ] URLs de download configuradas
- [ ] Sistema iniciado e acessível
- [ ] Senha padrão alterada
- [ ] Usuários criados
- [ ] Primeira atualização de arquivos testada
- [ ] Logs verificados

---

*Última atualização: Janeiro 2024*