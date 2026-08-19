# Guia do Usuário - Sistema Mapa de Postes

## 🚀 Início Rápido

### 1. Primeiro Acesso
1. Abra seu navegador e acesse: `http://localhost:5000`
2. Faça login com suas credenciais
3. Você será direcionado ao dashboard principal

### 2. Navegação Principal
- **Dashboard**: Visualização do mapa e dados
- **Painel de Atividades**: Histórico de ações (apenas admin)
- **Gerenciar Usuários**: Administração de usuários (apenas admin)
- **Upload de Dados**: Gerenciamento de arquivos (apenas admin)

## 📊 Usando o Dashboard

### Visualização do Mapa
1. **Filtros Disponíveis**:
   - **Município**: Selecione um município específico
   - **Empresa**: Filtre por empresa responsável
   - **Status**: Filtre por status do poste

2. **Controles do Mapa**:
   - **Zoom**: Use a roda do mouse ou botões +/-
   - **Navegação**: Clique e arraste para mover
   - **Marcadores**: Clique nos pontos para ver detalhes

3. **Exportar Dados**:
   - Aplique os filtros desejados
   - Clique em "Exportar Dados Filtrados"
   - O arquivo Excel será baixado automaticamente

### Interpretação dos Marcadores
- 🟢 **Verde**: Disponível
- 🟡 **Amarelo**: Possivelmente disponível
- 🔴 **Vermelho**: Indisponível
- 🟣 **Roxo**: Particular

## 👨‍💼 Funções de Administrador

### Gerenciamento de Usuários

#### Adicionar Novo Usuário
1. Acesse **Gerenciar Usuários**
2. Clique em **Adicionar Usuário**
3. Preencha os dados:
   - **Nome de usuário**: Login único
   - **Senha**: Mínimo 6 caracteres
   - **Tipo**: Usuário ou Administrador
4. Clique em **Adicionar Usuário**

#### Editar/Remover Usuários
1. Na lista de usuários, clique em **Editar** ou **Remover**
2. Confirme a ação quando solicitado

### Upload de Dados

#### Preparar Arquivo Excel
Seu arquivo deve conter as colunas obrigatórias:
- **Latitude**: Coordenada de latitude (-90 a 90)
- **Longitude**: Coordenada de longitude (-180 a 180)
- **Municipio**: Nome do município
- **Status**: Status do poste (disponivel, indisponivel, etc.)

#### Processo de Upload
1. Acesse **Upload de Dados**
2. Clique em **Escolher Arquivo**
3. Selecione seu arquivo Excel (.xlsx)
4. Clique em **Upload e Validar**
5. Aguarde a validação automática
6. Se válido, confirme o upload
7. O sistema criará um backup automaticamente

### Gerenciamento de Backups

#### Visualizar Backups
1. Acesse **Gerenciamento de Dados**
2. Na seção **Backups**, veja:
   - Lista de backups disponíveis
   - Data e hora de criação
   - Tamanho do arquivo

#### Criar Backup Manual
1. Na seção **Backup Manual**
2. Clique em **Criar Backup Agora**
3. Aguarde a confirmação

#### Restaurar Backup
1. Na lista de backups, clique em **Restaurar**
2. Confirme a ação
3. O sistema validará os dados antes da restauração
4. Aguarde a confirmação de sucesso

### Validação de Dados

#### Validar Dados Atuais
1. Acesse **Gerenciamento de Dados**
2. Na seção **Validação**, clique em **Validar Dados**
3. Veja o relatório de validação:
   - Total de registros
   - Coordenadas válidas/inválidas
   - Municípios únicos
   - Registros com campos vazios

## 🔧 Solução de Problemas

### Problemas de Login
- **Esqueci minha senha**: Contate o administrador
- **Usuário não encontrado**: Verifique se foi digitado corretamente
- **Acesso negado**: Verifique se tem permissões necessárias

### Problemas com Upload
- **Arquivo não aceito**: Use apenas arquivos .xlsx
- **Colunas obrigatórias ausentes**: Verifique se o arquivo tem todas as colunas necessárias
- **Coordenadas inválidas**: Verifique se as coordenadas estão no formato correto

### Problemas com o Mapa
- **Mapa não carrega**: Verifique sua conexão com a internet
- **Marcadores não aparecem**: Tente aplicar filtros ou recarregar a página
- **Exportação falha**: Verifique se há dados para exportar

### Problemas de Performance
- **Sistema lento**: 
  - Tente aplicar filtros para reduzir dados
  - Recarregue a página
  - Verifique se há muitos usuários simultâneos

## 📱 Dicas de Uso

### Melhores Práticas
1. **Sempre faça backup** antes de fazer upload de novos dados
2. **Valide os dados** regularmente para garantir integridade
3. **Use filtros** para melhorar a performance do mapa
4. **Monitore os logs** de atividade (administradores)

### Atalhos Úteis
- **Ctrl + F5**: Recarregar página completamente
- **F11**: Modo tela cheia
- **Ctrl + Scroll**: Zoom no mapa

### Otimização
- **Para grandes volumes de dados**: Use filtros por município
- **Para exportação**: Aplique filtros antes de exportar
- **Para navegação**: Use os controles de zoom do mapa

## 📞 Suporte

### Quando Contatar o Administrador
- Problemas de acesso/login
- Necessidade de novos usuários
- Dados corrompidos ou perdidos
- Erros persistentes no sistema

### Informações para Suporte
Ao reportar problemas, inclua:
- Seu nome de usuário
- Ação que estava tentando realizar
- Mensagem de erro (se houver)
- Navegador utilizado
- Horário do problema

### Auto-diagnóstico
Antes de contatar suporte:
1. Tente recarregar a página
2. Verifique sua conexão com internet
3. Tente usar outro navegador
4. Verifique se outros usuários têm o mesmo problema

---

## 📋 Checklist de Uso Diário

### Para Usuários
- [ ] Verificar se há novos dados no mapa
- [ ] Aplicar filtros necessários para sua análise
- [ ] Exportar dados se necessário

### Para Administradores
- [ ] Verificar logs de atividade
- [ ] Monitorar status dos backups
- [ ] Validar integridade dos dados
- [ ] Verificar se há solicitações de novos usuários

---

**Versão do Guia**: 1.0  
**Última atualização**: Janeiro 2024