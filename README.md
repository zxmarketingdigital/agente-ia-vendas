# Agente IA de Vendas 🤖

Um **agente de vendas IA que responde no WhatsApp** sem código complicado. Setup em 15 minutos.

## ⚡ Como começar pelo aplicativo

1. **Instale um aplicativo.** Escolha o [Claude](https://claude.com/download), com a aba **Code**, ou o [ChatGPT](https://chatgpt.com/download), com o **Codex**. Os dois têm versão para Mac e Windows. No Linux, o Claude está em teste no Ubuntu e no Debian. O ChatGPT com Codex está em teste no Ubuntu, Debian, Fedora e Arch. Para outro Linux, fale com a [IA de Suporte](https://suporte.zxlab.com.br/hub). Você pode abrir o aplicativo sem instalar o Node.js.
2. **Prepare o Docker.** No Mac e no Windows, instale e abra o [Docker Desktop](https://www.docker.com/products/docker-desktop). Se ele mostrar um aviso de WSL ou de virtualização no Windows, siga os [avisos do Docker Desktop no Windows](docs/prerequisitos.md#avisos-do-docker-desktop-no-windows). No Linux, não precisa instalar o Docker Desktop: a IA prepara o Docker durante a configuração.
3. **Crie uma pasta nova e vazia** no computador e abra essa pasta no aplicativo. No Claude, abra a aba **Code**, selecione o ambiente **Local** e clique em **Open folder…**. Escolha **Opus** com esforço **alto**. No ChatGPT, abra o **Codex**, selecione a pasta e escolha **GPT-6-Sol** com esforço **alto**.
4. **Envie esta frase na conversa.**

   > Baixa este repositório direto nesta pasta, sem criar outra pasta dentro, lê o SETUP.md dele e me avisa quando estiver pronto para começar: https://github.com/zxmarketingdigital/agente-ia-vendas

5. Quando a IA avisar que terminou de baixar os arquivos, escreva **INICIAR SETUP** na mesma conversa.

Se você já baixou o kit, abra a pasta onde está o arquivo `SETUP.md` e escreva **INICIAR SETUP**.

## 📋 O que você vai ter

- ✅ Agente respondendo em tempo real no WhatsApp
- ✅ IA configurada com as informações do seu negócio
- ✅ **Instruções prontas por tipo de negócio:** clínica, estética, delivery, imobiliária e loja
- ✅ **Agenda para clínica e estética:** a IA pega nome, procedimento, dia e hora e registra o agendamento
- ✅ **Áudio vira texto** (opcional, ligado no setup): o cliente manda áudio e o agente responde
- ✅ Histórico de conversas salvo localmente
- ✅ O interessado recebe o link de compra quando está pronto (produtos digitais)
- ✅ Sem servidor para contratar: o agente e a Evolution API rodam no seu computador (as respostas vêm do provedor de IA que você escolher)

## 🏗️ Como o agente funciona

- A **Evolution API** conecta o agente ao WhatsApp. Ela roda no Docker e usa um banco de dados próprio.
- O agente usa **Python 3.9 ou superior**. O histórico fica em um banco SQLite no seu computador.
- Você escolhe o serviço que gera as respostas: OpenAI (`gpt-5.4-mini`), Google Gemini (`gemini-2.5-flash`) ou Anthropic (`claude-opus-4-6`).

Uma mensagem com a frase de entrada inicia a conversa. O agente responde, registra o histórico e, no caso de um produto digital, envia o link de compra quando identifica interesse.

O [SETUP.md](SETUP.md) é o roteiro que a IA segue. O aplicativo do Claude lê o `CLAUDE.md`. O Codex no aplicativo do ChatGPT lê o `AGENTS.md`. Os dois apontam para o mesmo roteiro.

## 📁 Onde estão os arquivos do kit

- `setup/` reúne as verificações, a instalação, a conexão com o WhatsApp e os testes da IA.
- `templates/` contém os modelos de arquivos do agente e as perguntas por tipo de negócio.
- `tests/` reúne os testes do kit.
- `docs/` contém os guias para quem vai instalar e usar o agente.

## 🎯 Exemplo de Uso

Um interessado envia:
> "Olá! Tenho uma dúvida sobre o Plano IA 2026."

Agente responde (2-3 segundos depois):
> "Oi! 👋 Que legal! O Plano IA 2026 foi feito pra quem quer construir negócio de IA do zero. Qual é sua dúvida específica? Estou aqui pra ajudar."

Depois de entender o que a pessoa precisa:
> "Ótimo! Passei todas as suas infos aqui. Deixa eu enviar o link de compra pra você dar uma olhada:
> [LINK_DE_COMPRA]"

Tudo automático, integrado com WhatsApp. ✨

## 🧩 Nichos, agenda e áudio

No setup o agente pergunta o tipo do seu negócio e prepara as instruções do agente:

| Nicho | O que o agente faz |
|---|---|
| Clínica ou consultório | Atende, tira dúvidas e **agenda** (nome, procedimento, dia e hora) |
| Estética, salão, barbearia | Atende e **agenda** o serviço |
| Delivery ou restaurante | Monta o pedido (itens, endereço, pagamento) e passa o resumo para a equipe finalizar |
| Imobiliária ou corretor | Qualifica o interessado (compra ou aluguel, região, valor, prazo) e entrega o perfil pronto ao corretor |
| Loja ou comércio | Ajuda a escolher o produto, trata objeções e passa o pedido fechado para a equipe |

Para explorar as opções, envie na conversa: **Quais tipos de negócio posso escolher? Mostre as perguntas da opção clínica.** Para consultar a agenda, peça: **Mostre meus agendamentos.**

Nos nichos com agenda, cada confirmação vira uma linha em `~/meu-agente/agendamentos.csv`
(abre no Excel e no Google Planilhas; dá para trocar o local no setup). A transcrição de
áudio é opcional, usa a mesma chave de IA do agente (OpenAI ou Gemini) e o áudio entra na
conversa como texto. Detalhes em [docs/nichos-agenda-audio.md](docs/nichos-agenda-audio.md).

## 🔐 Segurança

- **O que fica no seu computador:** o histórico das conversas (SQLite) e o banco da Evolution API (Postgres no Docker)
- **O que sai do seu computador:** para a IA responder, o texto das conversas é enviado ao provedor que você escolheu (OpenAI, Google Gemini ou Anthropic). Com a transcrição de áudio ligada, o áudio também vai para a OpenAI ou o Google
- **Chave de IA:** cole só na página própria que a IA abrir no navegador. Ela fica guardada no seu computador.
- **Sessões:** a conversa em andamento expira após 30 min de inatividade
- **Código aberto:** os arquivos do produto estão disponíveis neste repositório

## 🚀 Início automático

Durante o setup, a IA configura o agente para voltar a rodar ao entrar na sua conta do computador no Mac e no Windows. No Windows, o agente espera o Docker Desktop iniciar.

## 📊 Versões Futuras

- **v1.1**. Janela de conversa no seu site.
- **v1.2**. Painel com métricas dos contatos.

## 📚 Documentação

- [Nichos, agenda e áudio](docs/nichos-agenda-audio.md)
- [Pré-requisitos por sistema](docs/prerequisitos.md)
- [Guia visual do setup](docs/guia.html)

## 💬 Suporte

Descreva o que apareceu na conversa com a IA. Em caso de erro de pasta, abra a pasta onde está o `SETUP.md` e escreva **INICIAR SETUP**.

Se precisar de ajuda, fale com a [IA de Suporte](https://suporte.zxlab.com.br/hub).

## 📄 Licença

MIT. Use livremente em produção.

---

**Feito por [ZX LAB](https://zxlab.com.br)**
Março 2026 | v1.0
