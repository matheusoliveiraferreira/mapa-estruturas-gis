# Sistema de Gerenciamento de Dados - Mapa de Postes

## Visão Geral

Este sistema oferece uma solução completa para gerenciamento de dados de postes elétricos, incluindo visualização em mapa interativo, sistema de backup automático, validação de dados e interface web para administração.

## Funcionalidades Principais

### 🗺️ Visualização de Dados
- Mapa interativo com dados de postes por município
- Filtros por empresa e status
- Visualização de equipamentos (fusíveis, religadores, chaves)
- Exportação de dados filtrados

### 📊 Gerenciamento de Dados
- Upload de arquivos Excel com validação automática
- Sistema de backup automático e manual
- Validação de integridade dos dados
- Restauração de backups

### 👥 Sistema de Usuários
- Autenticação segura
- Níveis de acesso (usuário/administrador)
- Log de atividades
- Gerenciamento de usuários

### 🔄 Backup Automático
- Backups agendados diariamente
- Validação automática a cada hora
- Limpeza automática de backups antigos
- Sistema de restauração com validação

## Instalação

### Pré-requisitos
- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)

### Instalação Automática

#### Windows
```bash
# Execute o instalador
install.bat
```

#### Linux/Mac
```bash
# Torne o script executável
chmod +x install.sh

# Execute o instalador
./install.sh
```

### Instalação Manual

1. **Clone ou baixe o projeto**
```bash
git clone [url-do-repositorio]
cd mapa_login
```

2. **Instale as dependências**
```bash
pip install -r requirements.txt
```

3. **Configure o banco de dados**
```bash
python database/init_db.py
```

4. **Execute a aplicação**
```bash
python app.py
```

## Configuração

### Estrutura de Diretórios
```
mapa_login/
├── ARQUIVOS/                 # Arquivos de dados Excel
├── backups/                  # Backups automáticos
├── database/                 # Banco de dados SQLite
├── templates/                # Templates HTML
├── static/                   # Arquivos estáticos (CSS, JS, imagens)
├── data/json/               # Dados processados em JSON
├── app.py                   # Aplicação principal
├── backup_scheduler.py      # Sistema de backup
└── requirements.txt         # Dependências
```

### Configuração do Banco de Dados
O sistema usa SQLite por padrão. O banco é criado automaticamente na primeira execução.

### Arquivo de Dados
- Coloque o arquivo Excel principal em `ARQUIVOS/postes_totais.xlsx`
- Colunas obrigatórias: `Latitude`, `Longitude`, `Municipio`, `Status`

## Uso do Sistema

### Acesso Inicial
1. Acesse `http://localhost:5000`
2. Faça login com as credenciais de administrador
3. Crie usuários adicionais se necessário

### Upload de Dados
1. Acesse **Admin > Upload de Dados**
2. Selecione o arquivo Excel
3. O sistema validará automaticamente os dados
4. Confirme o upload após a validação

### Gerenciamento de Backups
1. Acesse **Admin > Gerenciamento de Dados**
2. Visualize estatísticas de backup
3. Crie backups manuais
4. Restaure backups anteriores

### Sistema de Backup Automático

#### Iniciar Serviço de Backup
```bash
# Verificar dependências
python start_backup_service.py --check

# Iniciar serviço
python start_backup_service.py
```

#### Configurações de Backup
- **Backup diário**: 02:00
- **Validação**: A cada hora
- **Limpeza**: Domingos às 01:00
- **Retenção**: 30 backups

## API e Rotas

### Rotas Principais
- `/` - Página inicial/login
- `/dashboard` - Dashboard principal
- `/admin` - Painel administrativo
- `/admin/users` - Gerenciamento de usuários
- `/admin/data-management` - Gerenciamento de dados

### Rotas de API
- `POST /admin/upload` - Upload de arquivos
- `POST /admin/validate-data` - Validação de dados
- `POST /admin/create-backup` - Criar backup manual
- `GET /admin/backups` - Listar backups
- `POST /admin/restore/<filename>` - Restaurar backup

## Validação de Dados

### Validações Automáticas
- ✅ Existência de colunas obrigatórias
- ✅ Coordenadas válidas (latitude: -90 a 90, longitude: -180 a 180)
- ✅ Integridade dos dados
- ✅ Formato do arquivo Excel

### Relatório de Validação
```json
{
  "success": true,
  "validations": {
    "file_exists": true,
    "is_valid": true,
    "total_records": 15000,
    "unique_municipalities": 45,
    "coordinate_validation": {
      "valid": 14950,
      "invalid": 50
    },
    "empty_records": 10
  }
}
```

## Sistema de Logs

### Tipos de Log
- **Aplicação**: `app.log`
- **Backup**: `backup_system.log`
- **Processamento**: `data_processor.log`
- **Serviço**: `backup_service.log`

### Atividades Registradas
- Login/logout de usuários
- Upload de arquivos
- Criação/restauração de backups
- Validação de dados
- Erros do sistema

## Troubleshooting

### Problemas Comuns

#### Erro de Dependências
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall
```

#### Banco de Dados Corrompido
```bash
# Recriar banco de dados
rm database/mapa_login.db
python database/init_db.py
```

#### Arquivo de Dados Não Encontrado
1. Verifique se o arquivo está em `ARQUIVOS/postes_totais.xlsx`
2. Verifique as permissões de leitura
3. Valide o formato do arquivo Excel

#### Backup Não Funciona
```bash
# Verificar serviço de backup
python start_backup_service.py --check

# Verificar logs
tail -f backup_system.log
```

### Logs de Erro
Verifique os arquivos de log para diagnóstico:
```bash
# Log principal da aplicação
tail -f app.log

# Log do sistema de backup
tail -f backup_system.log

# Log do processamento de dados
tail -f data_processor.log
```

## Segurança

### Medidas Implementadas
- ✅ Hash seguro de senhas (bcrypt)
- ✅ Sessões seguras
- ✅ Validação de entrada
- ✅ Controle de acesso por níveis
- ✅ Log de atividades

### Recomendações
- Altere a chave secreta em produção
- Use HTTPS em produção
- Mantenha backups em local seguro
- Monitore logs regularmente

## Manutenção

### Tarefas Regulares
- **Diário**: Verificar logs de erro
- **Semanal**: Verificar espaço em disco
- **Mensal**: Revisar backups antigos
- **Trimestral**: Atualizar dependências

### Comandos Úteis
```bash
# Verificar status do sistema
python start_backup_service.py --check

# Limpar cache
rm -rf __pycache__/
rm -rf data/json/*.json

# Verificar integridade dos dados
python -c "from backup_scheduler import BackupSystem; bs = BackupSystem('ARQUIVOS/postes_totais.xlsx'); print(bs.validate_data_file())"
```

## Suporte

### Informações do Sistema
- **Versão**: 2.0
- **Python**: 3.8+
- **Flask**: 2.3.3
- **Pandas**: 2.0.3

### Contato
Para suporte técnico, consulte os logs do sistema e a documentação de troubleshooting.

---

**Última atualização**: Janeiro 2024
**Versão da documentação**: 1.0