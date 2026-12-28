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
1. **Comece sem esperar** — não pergunte se pode iniciar, não aguarde o usuário falar primeiro
2. **Execute você mesmo** — nunca peça para o usuário copiar ou colar comandos no terminal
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

  Se o usuário disser que usa a IA pelo terminal (por exemplo, Linux sem o aplicativo), o
  caminho é o mesmo: abrir a IA dentro da pasta certa e enviar a mesma frase.

Sinais de que o usuário está na pasta errada (todos já aconteceram com alunos reais):
o diretório é `C:\WINDOWS\system32`, a pasta pessoal (`/Users/<nome>` ou `C:\Users\<nome>`),
a Área de Trabalho, ou uma pasta vazia em que o agente ainda não foi baixado.

---

## Etapa 1 — Verificar Pré-requisitos

**Execute agora:** `python3 setup/check_prerequisites.py`

- Se tudo OK → "✅ Tudo instalado! Posso continuar para o próximo passo?"
- Se faltar algo → instale automaticamente se possível, ou dê instrução de 1 passo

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
> ⚠️ Não precisa instalar o Gemini CLI nem usar o Google Cloud Console — a chave vem só do AI Studio."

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
- Servidor sem navegador: o próprio usuário roda o mesmo comando com `--terminal`, no terminal dele, fora da conversa.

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
4. Nicho com agenda (`clinica`, `estetica`): avise o aluno que os agendamentos caem na planilha `~/meu-agente/agendamentos.csv` (abre no Excel ou no Google Planilhas) e pergunte se prefere outro local; se sim, preencha `{{AGENDA_PATH}}` com o caminho (no Windows pode escrever `C:\Users\nome\agenda.csv` como está, mas **sem barra invertida no fim**). Para ver a agenda: `python3 ~/meu-agente/agenda_template.py --listar`.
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
> Privacidade e Segurança → Arquivos e Pastas**, marcando o terminal que ele está usando.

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

## Etapa 8 — Google Agenda e Gmail (opcional)

Ofereça **só** se o nicho for `clinica` ou `estetica` e a Etapa 7 já tiver passado. Pergunte:

> "Seu agente já anota os agendamentos na planilha. Quer que ele também consulte e marque no seu
> Google Agenda e mande um e-mail de confirmação? É grátis, leva uns 10 minutos e dá para
> desligar quando quiser."

Disse não, ou ficou em dúvida: pule para a Mensagem Final. Nada muda no agente.

**Regras desta etapa:**
- No lugar da barra de progresso, mostre `Etapa extra (opcional)`.
- Nunca abra, leia ou mostre `~/meu-agente/google-agenda.json` nem o arquivo `client_secret...json`
  baixado do Google. Se o usuário colar o conteúdo na conversa, não use: peça para apagar aquele
  cliente no Google e criar outro.
- Quem clica nas telas do Google é o usuário. Não clique, não aprove e não responda por ele.
- `conectar` e `testar` esperam o usuário: rode com limite de **15 minutos** e fora da área
  restrita (sandbox), porque eles abrem o navegador.
- Só diga que funcionou depois do teste do passo 4 e do reinício do passo 5.
- No Windows, use `python` no lugar de `python3`.

**1. Criar a conexão:** `python3 setup/google_agenda.py abrir`
O usuário entra com a conta Google da agenda do negócio, cria o projeto, cria o cliente e baixa o
JSON (fica em Downloads). Não precisa de cartão nem de ativar cobrança.

**2. Autorizar:** `python3 setup/google_agenda.py conectar`
Mesma conta do passo 1, as duas caixas marcadas, Continuar.

**3. Configurar:** pergunte, uma por vez, nome do negócio, dias e horários de atendimento,
duração de cada atendimento, antecedência mínima e o WhatsApp que recebe os avisos (com 55 e DDD;
tem que ser um número **diferente** do número do agente). Depois:
```bash
python3 setup/google_agenda.py configurar --negocio "Clínica Exemplo" --horario "seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00" --duracao 60 --antecedencia 120 --whatsapp-dono 5585999990000
```
Fora do horário de Brasília, acrescente `--fuso` (ex.: `America/Manaus`). Mostre os horários
livres que apareceram e pergunte se batem com a agenda.

**4. Testar de verdade:** peça um e-mail de **outra conta** para receber o teste, dele ou de alguém que
aceite. Não serve o e-mail da conta conectada nem um apelido dela: para a própria conta o Google envia sem
perguntar, e o teste não provaria nada. Rode
`python3 setup/google_agenda.py testar --email EMAIL_DE_OUTRA_CONTA`
Cria um evento "TESTE do agente" e manda um e-mail. O Google mostra um pedido de aprovação no
navegador: o usuário lê e escolhe **sempre permitir esta ferramenta** (*Always allow this tool*). Permitir uma
vez, ou sempre só para aquele destinatário, não vale para os clientes. Peça para ele conferir o evento e o
e-mail, e apagar o evento de teste. Só diga que o e-mail automático está ligado se o comando mostrou
"E-mail automático liberado". Se mostrou DESLIGADO, siga o que ele orienta e repita.

**5. Ligar:** `python3 setup/google_agenda.py ligar` e reinicie o agente:

- **macOS:** `pkill -f meu-agente/watcher.py` e espere 15 segundos: o Mac abre o agente de novo sozinho.
  Confira com `pgrep -fl meu-agente/watcher.py`.
- **Linux:** `pkill -f meu-agente/watcher.py`, depois `nohup python3 ~/meu-agente/watcher.py >/dev/null 2>&1 &`
- **Windows:** no PowerShell, o comando abaixo fecha o agente e o supervisor abre de novo em alguns
  segundos. Se não voltar, reinicie o computador.
  ```powershell
  Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'py*' -and $_.CommandLine -like '*meu-agente*watcher.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
  ```

Confirme com `python3 setup/google_agenda.py status` (módulo ligado e agenda respondendo).

Avise o usuário, com estas palavras: "O Google guarda a permissão do e-mail por até 3 meses. Quando
estiver perto de vencer, o agente avisa no seu WhatsApp como renovar. Se passar, ele continua
marcando, só para de mandar o e-mail."

Pediu para renovar: primeiro ele remove a permissão de enviar e-mail em
<https://studio.workspace.google.com/settings>, depois você roda
`python3 setup/google_agenda.py testar --so-email --email EMAIL_DE_OUTRA_CONTA`, com a mesma escolha do passo 4.

Deu erro, quer desligar ou desinstalar: [docs/google-agenda-gmail.md](docs/google-agenda-gmail.md).
Se não der para resolver na hora, siga sem o módulo: o agente continua com a planilha.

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

Se o usuário colar qualquer um destes erros, resolva você mesmo e siga — não mande ele
abrir ticket por causa disso.

| O que ele vê | O que é | Como resolver |
|---|---|---|
| `Uncaught SyntaxError: Unexpected identifier` logo depois de `Welcome to Node.js` | Ele digitou `node` sozinho e caiu no console do Node. O prompt virou `>` | Digitar `.exit` (ou `Ctrl+D`) e rodar o comando de novo no terminal normal |
| `claude : O termo 'claude' não é reconhecido como nome de cmdlet` (ou `'claude'`/`'codex' não é reconhecido como um comando interno ou externo`) | O `npm install -g` funcionou, mas a pasta global do npm não está no PATH desta sessão — quase sempre porque o terminal já estava aberto antes da instalação. Não é instalação corrompida | **Fechar e reabrir o terminal** e rodar `claude --version` (ou `codex --version`). Se ainda falhar: `npm list -g --depth=0` (tem que listar `@anthropic-ai/claude-code` ou `@openai/codex`); descobrir a pasta com `npm config get prefix` e conferir que ela está no **Path** das Variáveis de Ambiente do Windows. Atalho pra destravar na hora: `npx @anthropic-ai/claude-code` (ou `npx @openai/codex`) |
| `claude.ps1` / `codex.ps1 não pode ser carregado porque a execução de scripts foi desabilitada` | Windows: PowerShell bloqueia scripts por padrão. Atinge `codex` e `claude` instalados via npm | Abrir o PowerShell **normal** (NÃO precisa ser Administrador — `-Scope CurrentUser` só altera o perfil do próprio usuário) e rodar `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, confirmar com `S`, **fechar e abrir** o terminal |
| `npm error code EACCES ... permission denied, mkdir '/usr/local/lib/node_modules/...'` | macOS/Linux: o usuário não tem permissão de escrita na pasta global do npm | Primeiro tente instalar o Node por um gerenciador do próprio usuário (`brew install node` no macOS, nvm no Linux) e repetir o `npm install -g` — aí não precisa de permissão especial. Só se isso não der, repetir com `sudo` na frente. **Nunca** mandar `sudo chown -R` em `/usr/local/bin`: reescreve o dono de programas sem relação com o npm |
| `python3` abre a Microsoft Store, ou `'python3' não é reconhecido` | Windows: o instalador do python.org cria `python`/`py`, não `python3` — e o sistema tem um atalho `python3` que abre a Store | Usar `python setup\check_prerequisites.py` (ou `py -3 ...`). Se o Python não estiver instalado, baixar em python.org marcando **Add python.exe to PATH** |
| Evolution não sobe / erro de SQLite, Prisma, dokploy-network ou `version` obsoleto | Instalação antiga ou configuração incompatível | Rodar de novo `python3 setup/install_evolution.py` (ele recria a instalação antiga automaticamente) |
| Porta 8080 ocupada | Outro container está usando a porta da Evolution | Parar o outro container no Docker Desktop e rodar de novo |
| `permission denied` ao acessar o Docker (`docker.sock`) **de dentro da sessão da IA**, com o Docker Desktop aberto | O Docker está rodando: quem bloqueia é o modo sandbox da própria IA (Claude Code ou Codex), que impede a sessão de falar com o Docker. Não é instalação quebrada | Peça ao usuário para rodar `docker ps` num terminal comum, fora da IA. **Se funcionar lá**, o bloqueio é do sandbox: no **Claude Code**, rode o comando do Docker fora do sandbox (o Claude Code pede autorização e o usuário aprova) ou ajuste pelo comando `/sandbox`; no **Codex**, sair e abrir de novo na pasta do setup com `codex --sandbox danger-full-access`. **Se falhar também no terminal comum**: abrir o Docker Desktop, esperar o status *running* e reabrir o terminal; no Linux, `sudo usermod -aG docker $USER` e sair/entrar da sessão |
| Janela do Mac pedindo acesso a Documentos / Área de Trabalho / Downloads | Permissão do macOS (TCC), não é a IA | Clicar em **Permitir**. Se já negou: Ajustes do Sistema → Privacidade e Segurança → Arquivos e Pastas |
| `Do you trust the files in this folder?` / `Is this a project you created or one you trust?` | Checagem de segurança da própria IA | Confirmar a opção **1 (Yes, I trust this folder)** — **desde que** a Etapa 0 tenha passado. Se estiver na pasta errada, sair e refazer o clone |
| A IA começa a "planejar a arquitetura" ou perguntar qual biblioteca usar (Baileys, etc.) | **Pasta errada** — ela não achou este roteiro e está improvisando | Voltar à Etapa 0 e refazer o clone |
