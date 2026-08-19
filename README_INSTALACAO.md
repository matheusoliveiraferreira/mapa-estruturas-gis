# 🗺️ Mapa de Estruturas - Guia de Instalação

## 📋 Sobre o Sistema

O **Mapa de Estruturas** é um sistema web para visualização e gerenciamento de estruturas elétricas em mapas interativos. O sistema permite visualizar postes, transformadores, chaves e outros equipamentos elétricos em um mapa geográfico.

## 🚀 Instalação Rápida

### Método 1: Instalação Automática (Recomendado)

1. **Baixe todos os arquivos** do sistema para uma pasta no seu computador
2. **Execute como Administrador** o arquivo `instalar_mapa_estruturas.bat`
3. **Siga as instruções** na tela
4. **Pronto!** O atalho será criado na área de trabalho

### Método 2: Instalação Manual

Se a instalação automática não funcionar, siga estes passos:

1. **Instale o Python** (versão 3.8 ou superior):
   - Acesse: https://www.python.org/downloads/
   - Baixe e instale a versão mais recente
   - ⚠️ **IMPORTANTE**: Marque a opção "Add Python to PATH" durante a instalação

2. **Abra o Prompt de Comando** na pasta do sistema

3. **Execute os comandos**:
   ```bash
   pip install -r requirements.txt
   pip install pywin32 winshell Pillow
   python installer.py
   ```

## 📋 Pré-requisitos

- **Sistema Operacional**: Windows 10/11
- **Python**: Versão 3.8 ou superior
- **Conexão com Internet**: Para baixar dependências
- **Espaço em Disco**: Aproximadamente 200 MB

## 🎯 Como Usar Após a Instalação

### Iniciando o Sistema

1. **Clique duas vezes** no atalho "Mapa de Estruturas" na área de trabalho
2. **OU** execute o arquivo `Iniciar_Mapa_Estruturas.bat`
3. **Aguarde** o sistema inicializar (pode levar alguns segundos)
4. **O navegador abrirá automaticamente** em `http://localhost:5000`

### Primeiro Acesso

1. **Faça login** com as credenciais padrão ou crie uma conta
2. **Explore o mapa** usando os controles de navegação
3. **Carregue dados** de equipamentos através do painel administrativo

## 🔧 Solução de Problemas

### Erro: "Python não encontrado"
- Instale o Python seguindo as instruções acima
- Certifique-se de marcar "Add Python to PATH"
- Reinicie o computador após a instalação

### Erro: "Falha ao instalar dependências"
- Verifique sua conexão com a internet
- Execute o instalador como Administrador
- Desative temporariamente o antivírus

### Erro: "Porta 5000 já está em uso"
- Feche outros programas que possam estar usando a porta 5000
- Reinicie o computador
- Execute o sistema novamente

### Atalho não foi criado
- Execute o instalador como Administrador
- Verifique se o Windows Defender não bloqueou a criação
- Crie manualmente um atalho para `Iniciar_Mapa_Estruturas.bat`

## 📁 Estrutura de Arquivos

```
mapa_login/
├── 📄 instalar_mapa_estruturas.bat    # Instalador principal
├── 📄 installer.py                    # Script de instalação Python
├── 📄 app.py                         # Aplicação principal
├── 📄 requirements.txt               # Dependências Python
├── 📁 static/                        # Arquivos estáticos
│   ├── 🖼️ logo.png                   # Logo da aplicação
│   └── ...
├── 📁 templates/                     # Templates HTML
├── 📁 database/                      # Banco de dados
└── 📁 data/                         # Dados da aplicação
```

## 🆘 Suporte

Se você encontrar problemas durante a instalação ou uso:

1. **Verifique os pré-requisitos** listados acima
2. **Tente a instalação manual** se a automática falhar
3. **Execute como Administrador** se houver erros de permissão
4. **Verifique os logs** na pasta do sistema para mais detalhes

## 🔄 Atualizações

Para atualizar o sistema:

1. **Baixe a nova versão** dos arquivos
2. **Substitua os arquivos antigos** pelos novos
3. **Execute novamente** o instalador se necessário

## 📝 Notas Importantes

- ⚠️ **Não mova** a pasta do sistema após a instalação
- ⚠️ **Não delete** os arquivos `.bat` - eles são necessários para iniciar o sistema
- 💡 **Adicione** `http://localhost:5000` aos favoritos do seu navegador
- 🔒 **Execute sempre** como usuário com privilégios administrativos para instalação

---

**Versão**: 1.0  
**Última atualização**: Janeiro 2025  
**Compatibilidade**: Windows 10/11, Python 3.8+