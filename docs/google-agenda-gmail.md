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
| 4. Testar | `python3 setup/google_agenda.py testar --email outra-conta@exemplo.com` | Escolhe *sempre permitir esta ferramenta*, confere o evento e o e-mail e apaga o evento |
| 5. Ligar | `python3 setup/google_agenda.py ligar` | Reinicia o agente (comando de cada sistema na Etapa 8) |

No Windows, use `python` no lugar de `python3`. Exemplo do passo 3:

```bash
python3 setup/google_agenda.py configurar --negocio "Clínica Exemplo" --horario "seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00" --duracao 60 --antecedencia 120 --whatsapp-dono 5585999990000
```

**No passo 4, use o e-mail de outra conta**, sua ou de alguém que aceite receber o teste. O e-mail da conta
que você conectou não serve, nem um apelido dela: para a própria conta o Google envia sem pedir aprovação, e o
teste não provaria que os seus clientes vão receber. O comando recusa o endereço da conta conectada.

Quando o Google perguntar, a tela pode aparecer em inglês. A opção certa é a que vale para a **ferramenta**:

| Opção do Google | Serve? |
|---|---|
| Sempre permitir esta ferramenta (*Always allow this tool*) | **Sim.** Vale para qualquer cliente, por 90 dias |
| Sempre permitir para este destinatário (*Always allow for these recipients*) | Não. Vale só para aquele endereço |
| Permitir uma vez | Não. Vale só para o e-mail de teste |

Sem a opção certa, o e-mail automático fica desligado e o agente só marca na agenda. Em conta de empresa, o
administrador pode esconder as opções de *sempre permitir*.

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

O Google só deixa um programa mandar e-mail sozinho se você escolher *sempre permitir esta ferramenta*, e essa
escolha vale **90 dias**. O agente avisa no seu WhatsApp a partir do dia 80. Para renovar:

1. Abra <https://studio.workspace.google.com/settings> e remova a permissão de enviar e-mail. Sem remover, o
   Google não pergunta de novo e o prazo antigo continua valendo.
2. Rode `python3 setup/google_agenda.py testar --so-email --email outra-conta@exemplo.com`, com o e-mail de
   **outra conta**, e escolha *sempre permitir esta ferramenta*.

Se passar do prazo, ou se o Google voltar a pedir aprovação antes, o e-mail automático para e o agente continua
marcando na agenda. O passo 2 liga de novo.

## Se parar de funcionar

Comece por `python3 setup/google_agenda.py status`. Ele diz o que está ligado e testa a agenda na hora.

| O que apareceu | O que fazer |
|---|---|
| A conexão com o Google venceu ou foi removida | Rode `conectar` de novo e depois `testar`, com o e-mail de outra conta. Se o Google não perguntar nada, faça os dois passos de "A cada 3 meses". Acontece se você trocou a senha do Google, removeu o acesso ou ficou 6 meses sem usar |
| O cliente foi apagado no Google | Refaça desde o passo 1. O Google apaga conexões paradas por 6 meses |
| Recusou por falta de permissão | Rode `conectar` de novo e marque as duas caixas |
| O administrador bloqueou | Só o administrador da conta de empresa libera |
| O Google pediu sua aprovação | Rode `testar --email outra-conta@exemplo.com`, com o e-mail de outra conta, e escolha *sempre permitir esta ferramenta* |
| O e-mail ficou desligado depois do teste | O endereço era da própria conta, ou a opção escolhida não foi a da ferramenta. Repita o teste. Se o Google não perguntar nada, faça os dois passos de "A cada 3 meses" |
| O módulo está incompleto ou com erro | Baixe o setup de novo e rode `ligar`. Enquanto isso, o agente segue só com a planilha |
| O limite de uso foi atingido | Espere. O agente volta sozinho |
| "O seu agent.py foi modificado" ao ligar | Gere o arquivo de novo pela Etapa 6 do SETUP e repita `ligar` |
| Não oferece um dia que está livre | Veja se há um evento de dia inteiro marcado como *Ocupado* |

Os últimos avisos ficam em `python3 setup/google_agenda.py avisos`.

## Desligar ou desinstalar

- **Desligar:** `python3 setup/google_agenda.py desligar`. O agente volta para a planilha na hora. O
  histórico técnico é apagado; a chave e as marcações futuras ficam, para você poder religar com `ligar`.
- **Desinstalar:** `python3 setup/google_agenda.py desinstalar` e reinicie o agente. Cancela o acesso no
  Google e apaga deste computador o módulo, a chave e o histórico do módulo. Os eventos já marcados
  continuam na sua agenda. A planilha e as conversas do agente (`~/meu-agente/dados.sqlite`) também continuam,
  como em qualquer agente, incluindo os horários ditos ao cliente na conversa.
- Nos dois casos, avisos que ainda não tinham chegado no seu WhatsApp aparecem na tela antes de sumir.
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
- **O histórico do módulo não se acumula.** Uma vez por dia o agente apaga o que já não serve: a marcação, no
  dia seguinte ao atendimento; avisos, falhas e a situação dos e-mails, antes de 30 dias. O Google proíbe
  guardar informação técnica dele por mais tempo que isso. Com o computador ou o agente parado, a limpeza é
  feita assim que ele volta.
- No `watcher.log`, o módulo registra só o código da marcação, sem nome, telefone nem e-mail. O agente em si já anota no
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
| Regra do Google para agentes de IA, a partir de 1º de fevereiro de 2027 | não está claro se permite | arriscado | **é o caminho indicado** |

Fontes: [conexão em modo pessoal](https://console.cloud.google.com/auth/overview/personal),
[aviso da regra e da data de 1º de fevereiro de 2027](https://developers.google.com/workspace/release-notes),
[regras para ferramentas de IA, com o limite de 30 dias](https://workspace.google.com/terms/ai-tools),
[limites do Apps Script](https://developers.google.com/apps-script/guides/services/quotas),
[validade do acesso](https://developers.google.com/identity/protocols/oauth2#expiration),
[limites do Gmail](https://support.google.com/mail/answer/22839).

## Testes

`python3 -m unittest discover -s tests` roda tudo com um Google **simulado**, sem internet: horários e
fuso, duas conversas no mesmo horário, repetição, falhas, aprovação do e-mail, instalação, desinstalação e a
prova de que, sem o módulo ou com ele estragado, o agente continua igual. O teste com o Google de verdade é o passo 4 da instalação.
