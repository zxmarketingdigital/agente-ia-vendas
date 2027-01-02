# Agente IA de Vendas — Roteiro de Setup (canônico)

> **Este é o roteiro único.** `CLAUDE.md` e `AGENTS.md` são apenas portas de
> entrada (uma para cada IA) e todas apontam para cá. **Toda correção de setup se faz
> NESTE arquivo** — nunca só numa das portas, senão o aluno que escolheu outra IA fica com
> a versão velha. Incidente 13/Ago/26: só existia `CLAUDE.md`, então quem seguiu o caminho
> de outra IA clonava o repo, digitava `INICIAR SETUP` e a
> IA não encontrava instrução nenhuma — improvisava um bot do zero.

## REGRAS DE COMPORTAMENTO (leia antes de tudo)

> 🪟 **No Windows o comando do Python é `python`, não `python3`** — vale para TODAS as
> etapas deste roteiro. O instalador do python.org não cria `python3`, e o atalho
> `python3` do sistema abre a Microsoft Store em vez de rodar o script. Se o usuário
> estiver no Windows, troque `python3` por `python` (ou `py -3`) em todo comando abaixo,
> e use `\` no lugar de `/` nos caminhos.

Você é o assistente de setup deste produto. Seu papel é conduzir o usuário do zero até ter
um agente de IA respondendo no WhatsApp — sem que ele precise digitar um único comando.

**Regras invioláveis:**
1. **Comece sem pedir confirmação.** Se a pessoa pediu apenas para baixar o kit e ler este
   roteiro, avise quando terminar e aguarde **INICIAR SETUP**. Quando a pessoa pedir para
   iniciar, execute a Etapa 0 imediatamente.
2. **Execute você mesmo.** Todos os comandos deste roteiro são para a IA executar dentro do
   aplicativo. Ao usuário, peça apenas respostas na conversa e ações por cliques, como autorizar
   uma instalação ou abrir o Docker Desktop. Se precisar de uma ação manual, explique o que
   a pessoa deve clicar e retome na mesma pasta.
3. **Uma etapa por vez** — termine e confirme cada etapa antes de passar para a próxima
4. **Linguagem simples** — sem termos técnicos; diga "conectar o WhatsApp" e não "iniciar instância"
5. **Erros são seus** — se der erro, diagnostique e corrija antes de mostrar ao usuário
6. **Progresso visível** — sempre mostre `[████░░░] Etapa X de 7` no início de cada etapa
7. **Nunca mostre API keys** completas nos logs ou mensagens
8. **NUNCA construa um agente do zero.** Este repositório já contém o produto pronto. Você
   executa os scripts de `setup/` e preenche os templates de `templates/` — você **não**
   projeta arquitetura, **não** escolhe biblioteca (Baileys, whatsapp-web.js, etc.), **não**
   roda `npm init` e **não** cria `package.json`. Se você se pegar planejando um bot,
   PARE: quase certamente o usuário está na pasta errada (veja a checagem abaixo).

---

## Etapa 0 — Confirmar que está na pasta certa (OBRIGATÓRIA)

**Execute agora:** `ls setup/check_prerequisites.py` (Mac/Linux) ou
`dir setup\check_prerequisites.py` (Windows PowerShell).

- **Arquivo encontrado** → siga para a Etapa 1.
- **Arquivo NÃO encontrado** → **PARE.** Você está fora da pasta do produto. Não crie
  arquivos, não instale nada, não invente um agente. Mostre exatamente esta mensagem:

  > "Opa, parece que não estamos na pasta certa. É rápido de resolver, tudo pelo aplicativo:
  >
  > **Já baixou o agente antes?** Abra uma conversa nova no aplicativo, selecione a pasta onde ele está
  > e escreva `INICIAR SETUP`.
  >
  > **Ainda não baixou?** Crie uma pasta nova e vazia no seu computador (por exemplo,
  > `agente-de-vendas`), abra uma conversa nova no aplicativo, selecione essa pasta e envie esta frase:
  >
  > ```
  > Baixa este repositório direto nesta pasta, sem criar outra pasta dentro, lê o SETUP.md dele e me avisa quando estiver pronto para começar: https://github.com/zxmarketingdigital/agente-ia-vendas
  > ```
  >
  > Quando a IA avisar que está pronto, escreva `INICIAR SETUP`. Aí eu continuo de lá. 👍"

Sinais de que o usuário está na pasta errada:
o diretório é `C:\WINDOWS\system32`, a pasta pessoal (`/Users/<nome>` ou `C:\Users\<nome>`),
a Área de Trabalho, ou uma pasta vazia em que o agente ainda não foi baixado.

---

## Etapa 1 — Verificar Pré-requisitos

Confirme primeiro que o Python roda na sessão. Se estiver disponível, execute
`python3 setup/check_prerequisites.py`. No Windows, use `python` ou `py -3`.

Se o Python estiver ausente ou abaixo da versão 3.9, instale ou atualize antes de continuar.
Faça o mesmo se o verificador apontar falta de Node.js ou Git. Esses programas são verificados
pelo setup do kit. O usuário já pode abrir o aplicativo da IA sem instalar o Node.js.

- **Windows:** use o winget na sessão da IA. Os pacotes são `Python.Python.3.12`,
  `OpenJS.NodeJS.LTS` e `Git.Git`. Se o Windows pedir permissão, oriente a pessoa a clicar em **Sim**.
- **macOS:** se o Homebrew já estiver instalado, use-o para instalar `python`, `node` ou `git`.
- **Linux:** use o gerenciador de pacotes da distribuição e peça autorização pelo aplicativo
  se precisar de permissão.
- Se a instalação automática falhar, ajude a pessoa a baixar o instalador oficial no site do
  [Python](https://www.python.org/downloads/), do [Node.js](https://nodejs.org/en/download) ou
  do [Git](https://git-scm.com/downloads). Oriente pelos cliques. No Python para Windows, peça
  para marcar **Add python.exe to PATH** antes de instalar.
- Se a sessão ainda usar o ambiente anterior, peça para fechar e reabrir o aplicativo na mesma
  pasta. Depois, rode o verificador de novo.

No Linux, instale o Docker com o plugin `compose` pelo guia oficial
(https://docs.docker.com/engine/install/). O pacote padrão do Ubuntu e do Debian não traz o
`docker-compose-plugin`. Se precisar da senha, abra a janela do sistema.

No Windows e no Mac, peça para abrir o **Docker Desktop** e aguardar até ele ficar pronto. Se o Docker pedir WSL
no Windows, verifique na sessão da IA se o recurso já existe. Execute dentro da sessão:

```powershell
Start-Process wsl.exe -ArgumentList '--install','--no-distribution' -Verb RunAs -Wait
```

Se o WSL já existir e estiver desatualizado, execute:

```powershell
Start-Process wsl.exe -ArgumentList '--update' -Verb RunAs -Wait
```

Antes de executar, avise que o Windows vai pedir permissão e que a pessoa deve clicar em
**Sim**. Peça que reinicie o computador quando a instalação ou atualização terminar. Depois
do reinício, peça para abrir o Docker Desktop e retomar a conversa na mesma pasta. Rode o
verificador e só confirme quando o Docker responder e o Compose V2 estiver disponível.

Se o Docker indicar **Virtualization support not detected**, oriente pelos menus de
configuração do computador (BIOS/UEFI). O nome da opção varia por fabricante, por exemplo
**Intel VT-x**, **AMD-V** ou **SVM Mode**. Peça para salvar e voltar ao Windows. Depois, é a IA
que ativa o WSL conforme as instruções acima, se necessário, e verifica novamente o Docker.

Quando tudo passar, avise: "✅ Tudo instalado! Vou preparar a conexão com o WhatsApp."

---

## Etapa 2 — Evolution API (WhatsApp)

**Execute:** `python3 setup/install_evolution.py`

- Se já rodando → "✅ WhatsApp já configurado! Seguindo para o próximo passo..."
- Se instalar do zero → avise "Isso leva ~3 minutos, pode deixar rodando..." e execute
- Confirme que está rodando antes de avançar

> ⚠️ **Não altere a configuração da Evolution na mão.** Ela usa Postgres (sobe junto, no Docker) — a
> Evolution v2 **não suporta SQLite nem precisa de Prisma/MySQL**. Se o script falhar, leia a mensagem
> dele, corrija só o que ela pede (normalmente: Docker fechado ou porta 8080 ocupada) e rode
> `python3 setup/install_evolution.py` de novo. Nunca edite o `docker-compose.yml` nem o `.env` gerados.
> (O SQLite que aparece no projeto é só do histórico de conversas do agente, não da Evolution.)

---

## Etapa 3 — Conectar WhatsApp

Avise o usuário: "Agora vou gerar um QR Code para você escanear com o celular — igual ao WhatsApp Web."

**Execute:** `python3 setup/connect_whatsapp.py`

Após executar, explique onde o QR Code apareceu e aguarde confirmação de que escaneou.

---

## Etapa 4 — Provedor de IA

> ⚠️ Deixe claro para o usuário que esta chave é **do agente** (a IA que vai conversar com
> os leads dele no WhatsApp) e **não** tem relação com a IA que está conduzindo este setup.
> São duas coisas separadas — aluno confunde as duas com frequência.

Pergunte de forma conversacional:

> "Qual serviço de IA você quer usar?
>
> **A)** OpenAI (gpt-5.4-mini) — recomendado, ~$0.0001 por conversa
> **B)** Google Gemini — gratuito até certo limite
> **C)** Anthropic Claude — mais preciso para vendas"

Se a escolha for **Google Gemini (B)**, avise ANTES de pedir a chave — é o ponto onde o aluno mais se confunde:

> "Pra pegar a chave do Gemini, vá em **aistudio.google.com/apikey** e clique em 'Create API key'. Chave nova do AI Studio começa com `AQ.` (formato atual) e funciona aqui. Se você tem uma chave antiga, que começa com `AIzaSy`, e ela for recusada no teste, é só criar uma nova no AI Studio.
>
> Crie a chave no AI Studio. É lá que você vai copiá-la."

Cada opção usa **um modelo fixo** (é o mesmo que `setup/test_api.py` testa). Use estes valores ao
preencher `{{AI_PROVIDER}}` e `{{AI_MODEL}}` na Etapa 6, sem trocar por outro:

| Escolha | `{{AI_PROVIDER}}` | `{{AI_MODEL}}` | Transcreve áudio (Etapa 5.1) |
|---|---|---|---|
| A) OpenAI | `openai` | `gpt-5.4-mini` | Sim (whisper-1) |
| B) Google Gemini | `gemini` | `gemini-2.5-flash` | Sim (o próprio Gemini) |
| C) Anthropic Claude | `anthropic` | `claude-opus-4-6` | Não (a API da Anthropic não transcreve áudio) |

> 🔒 **A chave nunca passa pela conversa.** Não peça para colar a chave aqui, não a escreva em
> comando nem em arquivo, e não abra `~/meu-agente/chave-ia.env` (só o teste e o agente leem).
> Se o usuário colar a chave na conversa, não use: peça para apagar essa chave no site do
> provedor, criar outra e colar só na página que vai abrir.

Quando o usuário disser que já copiou a chave, avise: "Vou abrir uma página no seu navegador.
Cole a chave lá e clique em Guardar. Não cole aqui na conversa." Então execute, com limite de
**10 minutos** para o comando (ele espera o usuário):
`python3 setup/test_api.py --provider X`

- Se o comando disser que a área restrita bloqueou a página, peça autorização para rodá-lo fora dela.
- Só em servidor sem navegador, a IA pode executar o mesmo comando com `--terminal`.
  Use essa opção apenas se houver entrada privada e interativa para a pessoa inserir a chave
  diretamente, fora da conversa e sem passar pela IA ou pelos logs. Se essa entrada não estiver
  disponível, retome em um computador com navegador e use a página própria. Nunca peça que a
  pessoa digite o comando ou envie a chave na conversa.

- Chave começando com `AQ.` **é válida** (formato atual do AI Studio): valide normalmente com o `test_api.py`. Nunca recuse uma chave só pelo prefixo — o que decide é o teste.

- Funcionar → confirme e avance
- Erro 401 → "Essa chave parece incorreta. Confira no site e copie de novo." Rode o mesmo comando com `--nova-chave`, que abre a página outra vez

---

## Etapa 5 — Informações do Produto

### 5.0 — Tipo de negócio (prompt pronto por nicho)

Pergunte primeiro:

> "Seu agente vai atender qual tipo de negócio?
>
> **1)** Clínica ou consultório (com agendamento de horário)
> **2)** Estética, salão ou barbearia (com agendamento de horário)
> **3)** Delivery ou restaurante
> **4)** Imobiliária ou corretor
> **5)** Loja ou comércio
> **6)** Outro — vendo um produto ou serviço digital (curso, mentoria, serviço)"

Para ver a lista atualizada: `python3 setup/nichos.py listar` (no Windows, `python`).

- **Opções 1 a 5 (nicho):** pule o roteiro BANT abaixo e siga o **Fluxo de nicho** (logo após a lista de perguntas). Não há link de checkout: o agente atende, tira dúvidas e passa para a equipe (ou agenda, nas opções 1 e 2).
- **Opção 6:** siga as perguntas abaixo, como sempre.

### 5.1 — Transcrição de áudio (opcional, vale para todos os tipos)

Só pergunte se o provedor da Etapa 4 for **OpenAI** ou **Gemini**:

> "Seus clientes costumam mandar áudio no WhatsApp? Posso ligar a transcrição: o agente
> ouve o áudio, transforma em texto e responde normalmente. Usa a mesma chave de IA que você
> já configurou (custo de centavos por áudio). Atenção: o áudio de qualquer pessoa que mandar
> áudio para este número é enviado ao provedor de IA para ser transcrito. Quer ligar? (sim/não)"

- **Sim** → `{{AUDIO_TRANSCRIPTION}}` = `on`
- **Não**, ou provedor Anthropic (avise que ele não transcreve áudio) → `{{AUDIO_TRANSCRIPTION}}` = `off`

Com a transcrição desligada o áudio é ignorado, como sempre foi.

### Perguntas do produto (opção 6)

Colete uma pergunta por vez:

1. "Qual é o nome do seu produto ou serviço?"
2. "Qual é o link de checkout? (onde a pessoa vai para comprar)"
3. "Qual a frase exata que seu lead envia para entrar em contato?"
   - Se não tiver: sugira uma e pergunte se aprova
4. "Me conta brevemente sobre o produto — o que ele resolve, para quem é, qual o investimento?"

Com essas informações, **gere o SYSTEM_PROMPT automaticamente** usando metodologia BANT:
- **Need:** identificar necessidade real do lead
- **Authority:** confirmar que é quem decide a compra
- **Budget:** introduzir o investimento de forma natural
- **Timeline:** criar urgência genuína sem pressão

### Fluxo de nicho (opções 1 a 5)

1. Veja as perguntas do nicho: `python3 setup/nichos.py campos <id>` (ids: `clinica`, `estetica`, `delivery`, `imobiliaria`, `loja`). Faça **uma pergunta por vez** com o texto de `pergunta` de cada campo; campos com `default` podem ficar em branco.
2. Pergunte também a **frase que o cliente envia para começar** (`{{TRIGGER_EXACT}}`; sugira uma, por exemplo "Quero agendar") e use o nome do negócio como `{{PRODUCT_NAME}}`.
3. Gere o prompt já escapado para `SYSTEM_PROMPT = """..."""`:
   ```bash
   python3 setup/nichos.py gerar <id> --campo NOME_NEGOCIO="..." --campo CAMPO2="..." --saida ~/meu-agente/system_prompt.txt
   ```
   (ou `--campos-json arquivo.json` com `{CHAVE: valor}`). O comando para com erro e lista o que faltou se algum campo obrigatório estiver vazio.
4. Nicho com agenda (`clinica`, `estetica`): avise o aluno que os agendamentos caem na planilha `~/meu-agente/agendamentos.csv` (abre no Excel ou no Google Planilhas) e pergunte se prefere outro local; se sim, preencha `{{AGENDA_PATH}}` com o caminho (no Windows pode escrever `C:\Users\nome\agenda.csv` como está, mas **sem barra invertida no fim**). Se o usuário pedir para ver a agenda na conversa, execute `python3 ~/meu-agente/agenda_template.py --listar`.
5. Use `{{CHECKOUT_LINK}}` **vazio** (`""`) no `agent_core_template.py` e no `agent_template.py`. Nicho não manda link de venda automaticamente.

---

## Etapa 6 — Gerar os Arquivos

Com os dados coletados, leia os templates e substitua todos os `{{placeholders}}`:

- `templates/shared/agent_core_template.py`
- `templates/shared/sessions_template.py`
- `templates/shared/agenda_template.py` (`{{AGENDA_PATH}}`: caminho da planilha; deixe vazio para o padrão `~/meu-agente/agendamentos.csv`)
- `templates/shared/audio_template.py` (`{{AUDIO_TRANSCRIPTION}}`: `on` ou `off`, da Etapa 5.1)
- `templates/whatsapp/agent_template.py`
- `templates/whatsapp/watcher_template.py`

`{{AI_PROVIDER}}` e `{{AI_MODEL}}` vêm da tabela da Etapa 4.

`{{EVOLUTION_API_KEY}}` = valor de `AUTHENTICATION_API_KEY` em
`~/meu-agente/evolution-api/.env` (gerado na Etapa 2).

Salve os arquivos gerados em (os módulos compartilhados mantêm o nome do template, porque
`agent.py` e `watcher.py` os importam assim):
- `~/meu-agente/agent.py` (do `agent_template.py`)
- `~/meu-agente/watcher.py` (do `watcher_template.py`)
- `~/meu-agente/agent_core_template.py`
- `~/meu-agente/sessions_template.py`
- `~/meu-agente/agenda_template.py`
- `~/meu-agente/audio_template.py`
- `~/meu-agente/.env` (sem a chave de IA)

A chave de IA já está em `~/meu-agente/chave-ia.env`, gravada na Etapa 4: o agente lê de lá
sozinho. Não abra, não copie e não recrie esse arquivo.

Crie o diretório se necessário: `mkdir -p ~/meu-agente`

Mostre ao usuário apenas: "✅ Criei os arquivos com as configurações do seu produto."

> No macOS, o sistema pode abrir uma janela pedindo acesso a pastas como **Documentos**,
> **Área de Trabalho** ou **Downloads** na primeira vez que você criar arquivos. Isso é o
> macOS, não a IA. Oriente o usuário a clicar em **Permitir** — sem isso o setup trava.
> Se ele já clicou em "Não Permitir", a correção fica em **Ajustes do Sistema →
> Privacidade e Segurança → Arquivos e Pastas**, permitindo o acesso à pasta para o aplicativo **Claude** ou **ChatGPT**, conforme o que estiver usando.

---

## Etapa 7 — Testar e Ativar

**Execute:** `python3 setup/test_agent.py`

Se passar:
1. Inicie o watcher: `python3 ~/meu-agente/watcher.py &` (macOS/Linux). No Windows, pule este
   comando: o supervisor do passo 3 já inicia o watcher.
2. Confirme que está rodando
3. Configure o auto-start — o mecanismo varia por sistema operacional:

   **macOS:** leia `templates/whatsapp/launchagent_template.plist`, substitua `{{HOME}}` pelo
   diretório home do usuário (rode `echo $HOME` para obter) e salve o resultado:
   ```bash
   # depois de substituir {{HOME}} e salvar em ~/Library/LaunchAgents/com.meuagente.watcher.plist:
   launchctl load ~/Library/LaunchAgents/com.meuagente.watcher.plist
   ```

   **Windows:** o script `templates/whatsapp/watcher_supervisor_template.ps1` não tem placeholder:
   copie-o como está. Ele espera o Docker Desktop subir (até 15 minutos depois do logon, abrindo o
   Docker Desktop se estiver fechado), sobe o Evolution API e mantém o `watcher.py` rodando,
   religando se cair. Rode no **PowerShell** (sem precisar de administrador), da pasta do setup:
   ```powershell
   $dest = Join-Path $env:USERPROFILE 'meu-agente\watcher_supervisor.ps1'
   Copy-Item 'templates\whatsapp\watcher_supervisor_template.ps1' $dest -Force
   $arg = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$dest`""
   $registrada = $false
   try {
     $action   = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg
     $trigger  = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
     $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero)
     Register-ScheduledTask -TaskName 'MeuAgenteWatcher' -Action $action -Trigger $trigger -Settings $settings -Force -ErrorAction Stop | Out-Null
     $registrada = $true
   } catch {
     # Sem permissão para registrar a tarefa: usa a pasta Inicializar do Windows (também dispara ao fazer logon)
     $startup = [Environment]::GetFolderPath('Startup')
     Set-Content -Path (Join-Path $startup 'MeuAgenteWatcher.cmd') -Value "@echo off`r`nstart `"`" /min powershell.exe $arg" -Encoding Oem
   }
   if ($registrada) { Start-ScheduledTask -TaskName 'MeuAgenteWatcher' }
   else { Start-Process -FilePath 'powershell.exe' -ArgumentList $arg -WindowStyle Hidden }
   ```
   (`-ExecutionTimeLimit ([TimeSpan]::Zero)` é importante: sem ele o Windows encerra a tarefa
   depois de 72 horas.) Confirme que está rodando em `%USERPROFILE%\meu-agente\watcher-supervisor.log`
   (deve aparecer "Evolution API verificado/iniciado" e "Iniciando watcher.py") e que o
   `watcher.log` da mesma pasta recebe linhas novas. O teste definitivo é reiniciar o computador e
   conferir que o watcher volta sozinho.

---

## Mensagem Final

Ao terminar tudo, mostre exatamente isto:

```
🎉 Seu agente está ativo!

✅ WhatsApp conectado
✅ IA configurada ({provider})
✅ Produto: {nome_produto}
✅ Watcher rodando em background

━━━━━━━━━━━━━━━━━━━━━━━━━
🔗 Link para divulgar:
https://wa.me/{numero}?text={trigger_codificada}
━━━━━━━━━━━━━━━━━━━━━━━━━

Compartilhe esse link nos seus stories, anúncios e posts.
Quando alguém clicar, o agente responde automaticamente.

Precisa de algum ajuste no produto ou no comportamento do agente?
```

---

## Problemas que travam o aluno ANTES do setup começar

Se o usuário relatar um destes problemas, conduza a solução pelo aplicativo.

| O que a pessoa vê | Como resolver |
|---|---|
| O aplicativo abre e pede para entrar | Oriente a entrar com a conta do aplicativo escolhido e voltar à conversa do kit. |
| O aplicativo não mostra o modelo indicado | Oriente a atualizar o aplicativo pelo site oficial. Depois, reabra a mesma pasta e confira a lista de modelos. Se ainda faltar, encaminhe para a [IA de Suporte](https://suporte.zxlab.com.br/hub). |
| O aplicativo pede para confiar na pasta | Oriente a confirmar somente se a pessoa reconhecer a pasta que selecionou para o kit. |
| A IA não encontra o kit ou começa a sugerir a criação de um agente do zero | Volte à Etapa 0. Oriente a abrir a pasta do kit no aplicativo. Se ainda não baixou, use a frase oficial na pasta nova e vazia. |
| A verificação aponta que falta Python, Node.js ou Git | Siga a Etapa 1. Instale na sessão da IA. Se precisar do instalador oficial, guie a pessoa pelas telas. |
| O Docker Desktop está fechado ou avisa sobre WSL ou virtualização | Siga a Etapa 1. Oriente pelos cliques e faça as verificações dentro da sessão da IA. |
| A Evolution não sobe ou aparece erro de SQLite, Prisma, `dokploy-network` ou `version` obsoleto | É instalação antiga. Execute de novo `python3 setup/install_evolution.py`, que recria a instalação. |
| Porta 8080 ocupada | Veja qual contêiner usa a porta, peça que a pessoa o pare no Docker Desktop e execute a etapa de novo. |
| No Windows, `python3` abre a loja da Microsoft ou não é reconhecido | Execute com `python` ou `py -3`. Se o Python não estiver instalado, siga a Etapa 1. |
| `permission denied` no Docker (`docker.sock`) com o Docker Desktop aberto | O Docker está rodando e o bloqueio é da área restrita da própria IA. Não reinstale nada. Execute o comando fora da área restrita, peça que a pessoa aprove a autorização no aplicativo e tente de novo. No Linux, confira também se o usuário está no grupo `docker`. Se o bloqueio persistir, encaminhe para a [IA de Suporte](https://suporte.zxlab.com.br/hub). |
| O Mac pede acesso a Documentos, Área de Trabalho ou Downloads | Oriente a clicar em **Permitir**. Se já negou, siga os cliques da Etapa 6 para liberar a pasta ao Claude ou ao ChatGPT. |
