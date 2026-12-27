# Google Agenda e Gmail (módulo opcional)

Com este módulo, o agente **consulta os horários livres** no seu Google Agenda, **marca** depois do
sim do cliente e **manda um e-mail de confirmação** pela sua própria conta do Gmail.

É opcional e vem desligado. Quem não instala continua como sempre: o agente anota o pedido na planilha
([nichos, agenda e áudio](nichos-agenda-audio.md)). Serve para os nichos que agendam: clínica,
consultório, estética, salão e barbearia.

## O que o agente faz

1. Lê a sua agenda e oferece só horários livres, dentro do seu horário de atendimento, com a duração
   e a antecedência mínima que você definiu.
2. O cliente escolhe. O agente mostra o resumo e pergunta se pode marcar.
3. O cliente responde **sim**. O agente confere a agenda de novo e só então cria o evento.
4. Se o cliente deu um e-mail e você ligou essa parte, manda uma confirmação, uma única vez.
5. A planilha continua sendo preenchida.

**Se algo falhar** (internet, Google fora do ar, permissão vencida), o agente não inventa horário e não
diz que marcou. Ele avisa o cliente que a equipe vai confirmar, anota o pedido na planilha como
`revisar` e manda um aviso para o seu WhatsApp.

## O que ele não faz

- **Não cancela nem troca horário.** Se o cliente pedir, o agente avisa você, e a mudança é feita por
  você no Google Agenda.
- **Não apaga nada** da sua agenda.
- Trabalha com **um atendimento por vez** e **uma duração só** para todos os serviços.
- **Não conhece feriados.** Crie no Google Agenda um evento de dia inteiro, marcado como *Ocupado*, no
  dia em que não atende.
- Se você criar um evento à mão no mesmo segundo em que o agente marca, os dois podem ficar no mesmo
  horário. O agente percebe, não confirma ao cliente e avisa você para escolher.
- Só funciona com o computador do agente ligado, como o resto do agente. Use **um computador só** por
  agenda: dois agentes ligados na mesma agenda podem disputar o mesmo horário.

## Antes de começar

- O agente já instalado e respondendo no WhatsApp.
- Uma conta Google, de preferência a da agenda do negócio, com verificação em duas etapas (o Google exige).
- O computador do agente, com navegador.
- Conta de empresa (Google Workspace): o administrador pode bloquear esse tipo de acesso.

Custo: zero. Não pede cartão. Se o Google oferecer teste grátis ou ativar cobrança, ignore.

## Instalar

O jeito mais fácil é abrir a IA na pasta do setup e pedir: **"instale o módulo do Google Agenda"**. Ela
segue a Etapa 8 do [SETUP.md](../SETUP.md) e roda os comandos. Você só clica nas telas do Google.

| Passo | Comando | O que você faz |
|---|---|---|
| 1. Criar a conexão | `python3 setup/google_agenda.py abrir` | Entra na conta, cria o projeto, cria o cliente e baixa o JSON |
| 2. Autorizar | `python3 setup/google_agenda.py conectar` | Marca as duas caixas e clica em Continuar |
| 3. Configurar | `python3 setup/google_agenda.py configurar ...` | Responde horário, duração e WhatsApp dos avisos |
| 4. Testar | `python3 setup/google_agenda.py testar --email voce@exemplo.com` | Escolhe *sempre permitir*, confere o evento e o e-mail e apaga o evento |
| 5. Ligar | `python3 setup/google_agenda.py ligar` | Reinicia o agente (comando de cada sistema na Etapa 8) |

No Windows, use `python` no lugar de `python3`. Exemplo do passo 3:

```bash
python3 setup/google_agenda.py configurar --negocio "Clínica Exemplo" --horario "seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00" --duracao 60 --antecedencia 120 --whatsapp-dono 5585999990000
```

| Opção | O que é | Padrão |
|---|---|---|
| `--horario` | Dias e faixas de atendimento | obrigatório |
| `--duracao` | Minutos de cada atendimento | 60 |
| `--antecedencia` | Minutos mínimos entre agora e o horário oferecido | 120 |
| `--dias` | Quantos dias à frente o agente oferece | 14 |
| `--limite` | Horários futuros por cliente | 2 |
| `--fuso` | Fuso do negócio | `America/Sao_Paulo` |
| `--whatsapp-dono` | Número que recebe os avisos, diferente do número do agente | obrigatório |

## A cada 3 meses: renovar o e-mail

O Google só deixa um programa mandar e-mail sozinho se você escolher *sempre permitir*, e essa escolha
vale **90 dias**. O agente avisa no seu WhatsApp a partir do dia 80. Para renovar:

1. Abra <https://studio.workspace.google.com/settings> e remova a permissão de enviar e-mail.
2. Rode `python3 setup/google_agenda.py testar --so-email --email voce@exemplo.com` e escolha
   *sempre permitir* de novo.

Se passar do prazo, o agente continua marcando na agenda. Só o e-mail para, e você é avisado.

## Se parar de funcionar

Comece por `python3 setup/google_agenda.py status`. Ele diz o que está ligado e testa a agenda na hora.

| O que apareceu | O que fazer |
|---|---|
| A conexão com o Google venceu ou foi removida | Rode `conectar` de novo e depois `testar`. Acontece se você trocou a senha do Google, removeu o acesso ou ficou 6 meses sem usar |
| O cliente foi apagado no Google | Refaça desde o passo 1. O Google apaga conexões paradas por 6 meses |
| Recusou por falta de permissão | Rode `conectar` de novo e marque as duas caixas |
| O administrador bloqueou | Só o administrador da conta de empresa libera |
| O Google pediu sua aprovação | Rode `testar --so-email --email voce@exemplo.com` e escolha *sempre permitir* |
| O limite de uso foi atingido | Espere. O agente volta sozinho |
| "O seu agent.py foi modificado" ao ligar | Gere o arquivo de novo pela Etapa 6 do SETUP e repita `ligar` |
| Não oferece um dia que está livre | Veja se há um evento de dia inteiro marcado como *Ocupado* |

Os últimos avisos ficam em `python3 setup/google_agenda.py avisos`.

## Desligar ou desinstalar

- **Desligar:** `python3 setup/google_agenda.py desligar`. O agente volta para a planilha na hora. Para
  religar, `ligar`.
- **Desinstalar:** `python3 setup/google_agenda.py desinstalar` e reinicie o agente. Cancela o acesso no
  Google e apaga o módulo e a chave deste computador. Os eventos já marcados continuam na sua agenda, e o
  histórico de marcações fica no banco local do agente (`~/meu-agente/dados.sqlite`).
- O projeto criado no Google pode ser apagado em
  <https://console.cloud.google.com/cloud-resource-manager>. É opcional: ele não tem custo.

## Segurança e privacidade

- A chave do Google fica só no seu computador, em `~/meu-agente/google-agenda.json`. Não abra esse
  arquivo na conversa com a IA, não mande para ninguém e não coloque em repositório.
- O módulo pede só duas permissões: ver e editar eventos da agenda, e enviar e-mail. Ele **não lê** a
  sua caixa de entrada.
- Nenhum endereço fica aberto na internet. É o seu computador que chama o Google.
- A IA conversa, mas quem marca é o código, e só depois do sim do cliente a um horário conferido.
  Mensagem do cliente não muda a agenda, as regras nem o texto do e-mail.
- O provedor de IA recebe a lista de horários livres e as mensagens da conversa. Os títulos e detalhes
  dos seus outros compromissos não são enviados a ele.
- O módulo registra só o código da marcação, sem nome, telefone nem e-mail. O agente em si já anota no
  `watcher.log`, no seu computador, o nome, o telefone e o começo de cada mensagem recebida.
- O evento leva nome, serviço e telefone do cliente. Se você compartilha a agenda, quem tem acesso vê.

## Por que este caminho

Foram comparados três jeitos de ligar o Google sem mensalidade (documentação oficial lida em dezembro de 2026):

| | Apps Script publicado por você | Aplicativo próprio em modo de teste | **Servidores oficiais do Google para agentes (escolhido)** |
|---|---|---|---|
| Passos na tela | cerca de 7, colando código | cerca de 12 | **cerca de 5, sem código** |
| Aviso "app não verificado" | sim | sim | **não** no modo pessoal |
| Validade | até você remover | **7 dias**, depois refaz | sem prazo fixo; o e-mail renova a cada 90 dias |
| Endereço público | sim, protegido por senha | não | **não** |
| E-mails por dia | 100 | limite do Gmail (500) | limite do Gmail (500) |
| Custo | zero | zero | zero |
| Regra do Google para agentes de IA a partir de fev/2027 | não está claro se permite | arriscado | **é o caminho indicado** |

Fontes: [conexão em modo pessoal](https://console.cloud.google.com/auth/overview/personal),
[regras para ferramentas de IA](https://workspace.google.com/terms/ai-tools),
[limites do Apps Script](https://developers.google.com/apps-script/guides/services/quotas),
[validade do acesso](https://developers.google.com/identity/protocols/oauth2#expiration),
[limites do Gmail](https://support.google.com/mail/answer/22839).

## Testes

`python3 -m unittest discover -s tests` roda tudo com um Google **simulado**, sem internet: horários e
fuso, duas conversas no mesmo horário, repetição, falhas, instalação, desinstalação e a prova de que, sem o
módulo, o agente continua igual. O teste com o Google de verdade é o passo 4 da instalação.
