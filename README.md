# Agente IA de Vendas 🤖

Um **agente de vendas IA que responde no WhatsApp** sem código complicado. Setup em 15 minutos.

## ⚡ Quick Start

Cole no terminal as três linhas da IA que você escolheu — ela faz o resto:

```bash
# Claude Code (recomendado) — exige assinatura Claude Pro (~US$20/mês)
npm install -g @anthropic-ai/claude-code
git clone https://github.com/zxmarketingdigital/agente-ia-vendas.git
cd agente-ia-vendas
claude --model opus --effort high
```

```bash
# Codex
npm install -g @openai/codex
git clone https://github.com/zxmarketingdigital/agente-ia-vendas.git
cd agente-ia-vendas
codex -c model_reasoning_effort=high
```

> 🧠 **Instale sempre no esforço alto:** **Opus** com esforço **High** no Claude Code, e o
> modelo padrão do Codex com esforço **High**. A última linha de cada bloco já abre a IA
> assim. Esforço baixo erra mais no meio da instalação e deixa bug no agente.

> **A primeira linha instala a IA — não pule.** Ela é o que faz o comando `claude`
> (ou `codex`) existir no seu terminal. Se você já instalou antes, rodar de novo
> não quebra nada: o `npm install -g` apenas atualiza.
>
> **Erro `npm: command not found` ou `'npm' não é reconhecido`?** Falta o Node.js — instale
> a versão **LTS mais recente** em [nodejs.org](https://nodejs.org) e cole as linhas de novo
> (o Claude Code exige Node 22 ou mais novo).
>
> **O Codex abriu com `The '...' model is not supported when using Codex with a ChatGPT account`?**
> Quase sempre é o Codex instalado no seu computador numa versão antiga, que ainda não conhece o
> modelo padrão atual. Atualize com `npm install -g @openai/codex@latest`, **feche e reabra o
> terminal** e cole de novo a partir do `cd`. Se o erro continuar, confira com `codex --version`
> se o número mudou (um Codex antigo instalado por outro caminho, como o Homebrew, pode estar
> na frente). Se o mesmo erro aparecer, digite `/model` dentro do Codex e escolha um dos
> modelos da lista.
>
> **Instalou e o terminal ainda diz `'claude'` (ou `'codex'`) `não é reconhecido`?** É o PATH antigo da
> sessão: **feche e reabra o terminal**, e cole a partir do `cd`. Atalho pra destravar na
> hora: `npx @anthropic-ai/claude-code` (ou `npx @openai/codex`). Detalhes em [pré-requisitos](docs/prerequisitos.md).

> **Funciona no macOS, no Linux e no Windows** (PowerShell, CMD ou Git Bash) — são três
> linhas independentes de propósito, sem `&&` nem `2>/dev/null`, que não existem em todos
> os terminais.
>
> Já rodou isso antes e a pasta `agente-ia-vendas` já existe? Sem problema — cole de novo.
> A primeira linha vai reclamar que a pasta já existe (`destination path already exists`),
> **ignore esse aviso**: as duas linhas seguintes continuam normalmente de onde você parou.

A IA abre automaticamente **dentro da pasta clonada** e conduz o setup por você.

> 🔑 **Primeira vez abrindo a IA? Não aparece lugar para escrever — é o login.** O Codex mostra
> um menu (*"Sign in with ChatGPT"*, *"Provide your own API key"*…): use as **setas do teclado**
> para marcar **Sign in with ChatGPT**, aperte **Enter**, entre com sua conta ChatGPT no navegador
> e **volte para o terminal**. Se perguntar se confia na pasta, escolha **1 (Yes)**. Só então
> aparece a caixa de texto.
>
> 👉 **Assim que ela abrir, digite `INICIAR SETUP` e aperte Enter.** Na maioria das vezes ela
> já começa sozinha — se isso acontecer, ótimo, pode ignorar. Mas se você vir só a tela de
> boas-vindas da IA,
> é ela esperando você: digite `INICIAR SETUP` que o setup começa.

> 🛑 **O `cd agente-ia-vendas` não é opcional.** Se você abrir a IA fora dessa pasta, ela
> não encontra o roteiro do produto e começa a inventar um bot do zero (perguntando qual
> biblioteca usar, rodando `npm init`, etc.). Se isso acontecer, feche com `/exit` e cole o
> comando acima de novo.

## 📋 O que você vai ter

- ✅ Agente respondendo em tempo real no WhatsApp
- ✅ IA treinada com seu conteúdo (BANT methodology)
- ✅ **Prompts prontos por nicho:** clínica, estética, delivery, imobiliária e loja
- ✅ **Agenda para clínica e estética:** a IA pega nome, procedimento, dia e hora e registra o agendamento
- ✅ **Áudio vira texto** (opcional, ligado no setup): o cliente manda áudio e o agente responde
- ✅ Histórico de conversas salvo localmente
- ✅ Lead recebe checkout quando está pronto (produtos digitais)
- ✅ Sem servidor para contratar: o agente e a Evolution API rodam no seu computador (as respostas vêm do provedor de IA que você escolher)

## 🏗️ Arquitetura

### Stack
- **Evolution API** — Conexão com WhatsApp (open-source, gratuito)
- **SQLite** — histórico de conversas do agente (a Evolution API usa Postgres próprio, criado automaticamente no Docker)
- **Python 3.9+** — Lógica do agente
- **Multi-IA** — OpenAI (`gpt-5.4-mini`), Google Gemini (`gemini-2.5-flash`) ou Anthropic (`claude-opus-4-6`)

### Fluxo

```
Usuário envia trigger
    ↓
Watcher detecta via Evolution API (polling a cada 3s)
    ↓
IA responde (BANT consultivo)
    ↓
Resposta enviada via Evolution API
    ↓
Conversa salva em SQLite (30 min TTL)
    ↓
Se purchase intent → envia checkout link
```

## 📁 Estrutura

```
agente-ia-vendas/
├── SETUP.md                           ← ROTEIRO CANÔNICO do setup (corrija aqui)
├── CLAUDE.md                          ← porta de entrada do Claude Code  ─┬→ apontam p/ SETUP.md
├── AGENTS.md                          ← porta de entrada do Codex CLI    ─┘
├── README.md                          ← Documentação técnica
│
├── setup/
│   ├── check_prerequisites.py         ← Verifica dependências
│   ├── install_evolution.py           ← Instala Evolution API
│   ├── connect_whatsapp.py            ← Conecta WhatsApp via QR Code
│   ├── test_api.py                    ← Guarda e testa a chave de IA (fora da conversa)
│   ├── chave_segura.py                ← Página local onde o aluno cola a chave
│   ├── test_agent.py                  ← Simula conversa
│   ├── nichos.py                      ← Lista nichos e gera o prompt do seu negócio
│   └── google_agenda.py               ← Opcional: liga o Google Agenda e o Gmail do dono
│
├── templates/
│   ├── whatsapp/
│   │   ├── agent_template.py          ← Agente WhatsApp ({{placeholders}})
│   │   ├── watcher_template.py        ← Watcher (polling messages.json)
│   │   ├── launchagent_template.plist ← Auto-restart macOS
│   │   └── watcher_supervisor_template.ps1 ← Auto-start e auto-restart Windows
│   │
│   ├── nichos/
│   │   ├── nichos.json                ← Catálogo: nichos e perguntas de cada um
│   │   └── *.md                       ← Prompt de cada nicho (clinica, estetica, delivery, imobiliaria, loja)
│   │
│   └── shared/
│       ├── agent_core_template.py     ← Lógica IA (reutilizável)
│       ├── sessions_template.py       ← SQLite operations
│       ├── agenda_template.py         ← Registro de agendamentos (CSV)
│       ├── google_agenda_template.py  ← Google Agenda e Gmail (opcional, desligado por padrão)
│       └── audio_template.py          ← Transcrição de áudio (opcional)
│
├── tests/                             ← Testes (python3 -m unittest discover -s tests)
│
└── docs/
    ├── nichos-agenda-audio.md         ← Nichos, agenda e áudio
    ├── google-agenda-gmail.md         ← Módulo opcional: Google Agenda e Gmail
    ├── prerequisitos.md               ← Requisitos por SO
    └── guia.html                      ← Guia visual do setup
```

## 🎯 Exemplo de Uso

Seu lead envia:
> "Olá! Tenho uma dúvida sobre o Plano IA 2026."

Agente responde (2-3 segundos depois):
> "Oi! 👋 Que legal! O Plano IA 2026 foi feito pra quem quer construir negócio de IA do zero. Qual é sua dúvida específica? Estou aqui pra ajudar."

Depois de conversa consultiva (BANT):
> "Ótimo! Passei todas as suas infos aqui. Deixa eu enviar nosso checkout pra você dar uma olhada:
> [LINK_DE_COMPRA]"

Tudo automático, integrado com WhatsApp. ✨

## 🧩 Nichos, agenda e áudio

No setup o agente pergunta o tipo do seu negócio e já monta o prompt certo:

| Nicho | O que o agente faz |
|---|---|
| Clínica ou consultório | Atende, tira dúvidas e **agenda** (nome, procedimento, dia e hora) |
| Estética, salão, barbearia | Atende e **agenda** o serviço |
| Delivery ou restaurante | Monta o pedido (itens, endereço, pagamento) e passa o resumo para a equipe finalizar |
| Imobiliária ou corretor | Qualifica o interessado (compra ou aluguel, região, valor, prazo) e entrega o perfil pronto ao corretor |
| Loja ou comércio | Ajuda a escolher o produto, trata objeções e passa o pedido fechado para a equipe |

```bash
python3 setup/nichos.py listar              # nichos disponíveis (no Windows: python)
python3 setup/nichos.py campos clinica      # perguntas que o setup faz
python3 ~/meu-agente/agenda_template.py --listar   # ver os agendamentos
```

Nos nichos com agenda, cada confirmação vira uma linha em `~/meu-agente/agendamentos.csv`
(abre no Excel e no Google Planilhas; dá para trocar o local no setup). A transcrição de
áudio é opcional, usa a mesma chave de IA do agente (OpenAI ou Gemini) e o áudio entra na
conversa como texto. Detalhes em [docs/nichos-agenda-audio.md](docs/nichos-agenda-audio.md).

## 🔐 Segurança

- **O que fica no seu computador:** o histórico das conversas (SQLite) e o banco da Evolution API (Postgres no Docker)
- **O que sai do seu computador:** para a IA responder, o texto das conversas é enviado ao provedor que você escolheu (OpenAI, Google Gemini ou Anthropic). Com a transcrição de áudio ligada, o áudio também vai para a OpenAI ou o Google
- **Sem credenciais no código** — usa `.env`
- **Sessões com TTL** — conversas expiram após 30 min de inatividade
- **Open source** — veja exatamente o que funciona

## 🚀 Deploy (Optional)

Para rodas 24/7:
- **macOS/Linux:** LaunchAgent automático roda na inicialização
- **Windows:** o supervisor (`watcher_supervisor_template.ps1`) sobe o watcher ao fazer logon, esperando o Docker Desktop
- **VPS:** Docker Compose em qualquer servidor
- **Docker:** o `docker-compose.yml` da Evolution é gerado pelo `setup/install_evolution.py`

## 📊 Versões Futuras

- **v1.1** — Widget flutuante para sua landing page
- **v1.2** — Dashboard com métricas dos leads

## 📚 Documentação

- [Nichos, agenda e áudio](docs/nichos-agenda-audio.md)
- [Google Agenda e Gmail (opcional)](docs/google-agenda-gmail.md)
- [Pré-requisitos por SO](docs/prerequisitos.md)
- [Guia visual do setup](docs/guia.html)

## 💬 Suporte

Travou? A tabela **"Problemas que travam o aluno ANTES do setup começar"** no fim do
[SETUP.md](SETUP.md) cobre os erros mais comuns (console do Node, PowerShell bloqueando
scripts no Windows, `EACCES` do npm no Mac, permissões de pasta do macOS).

Se não resolver, cole o erro na [IA de Suporte](https://suporte.zxlab.com.br/hub).

## 📄 Licença

MIT — use livremente em produção.

---

**Feito por [ZX LAB](https://zxlab.com.br)**
Março 2026 | v1.0
