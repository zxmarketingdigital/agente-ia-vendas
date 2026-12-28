# Nichos, agenda e áudio

Três recursos opcionais do agente de WhatsApp. O setup pergunta tudo conversando: você só responde.

## 1. Prompt pronto por nicho

| Nicho (`id`) | Agenda | O que o agente faz |
|---|---|---|
| `clinica` | sim | Acolhe, tira dúvidas simples e agenda consulta ou procedimento. Não dá diagnóstico; urgência é encaminhada ao SAMU (192) |
| `estetica` | sim | Apresenta os serviços e agenda o horário |
| `delivery` | não | Monta o pedido (itens, endereço, pagamento) e passa o resumo para a equipe finalizar |
| `imobiliaria` | não | Qualifica o interessado (compra ou aluguel, região, valor, prazo) e entrega o perfil pronto ao corretor |
| `loja` | não | Ajuda a escolher o produto, trata objeções e passa o pedido fechado para a equipe |

Quem vende produto ou serviço digital (curso, mentoria) continua no prompt BANT padrão (opção "Outro" do setup).

Nos nichos o agente **não envia link de checkout** automaticamente: quem fecha é a sua equipe.

### Comandos (a IA do setup roda; você pode rodar também)

```bash
python3 setup/nichos.py listar                      # nichos disponíveis
python3 setup/nichos.py campos clinica              # perguntas do nicho
python3 setup/nichos.py gerar clinica \
  --campo NOME_NEGOCIO="Clínica Sorriso" \
  --campo PROCEDIMENTOS="Limpeza, clareamento, avaliação" \
  --campo HORARIO_ATENDIMENTO="Seg a sex, 8h às 18h" \
  --campo ENDERECO="Rua das Flores, 100" \
  --campo CONVENIOS_PAGAMENTO="Particular, PIX e cartão" \
  --saida ~/meu-agente/system_prompt.txt
```

No Windows use `python` no lugar de `python3`. A saída já vem pronta para ser colada em `SYSTEM_PROMPT`.
Para ver o prompt sem o escape de string Python, acrescente `--cru`.

## 2. Agenda (clínica e estética)

A IA coleta **nome, procedimento, dia e horário**, confirma com o cliente e só então registra. O cliente nunca vê o registro: o agente o retira da resposta antes de enviar.

- **Onde fica:** `~/meu-agente/agendamentos.csv`. Abre direto no Excel, no Google Planilhas ou no LibreOffice. Para usar outro lugar, informe o caminho no setup (`AGENDA_PATH`) ou defina a variável de ambiente `AGENDA_PATH`.
- **Colunas:** `registrado_em, telefone, nome, procedimento, data, horario, status`.
- **Status:** `agendado` (data e horário válidos) ou `revisar` (algum campo veio fora do formato: a equipe confere).
- **Sem duplicidade:** o mesmo telefone, data e horário não é gravado duas vezes.
- **Remarcar ou cancelar:** a equipe edita a planilha; o agente só acrescenta linhas novas.
- **Ver a agenda:** `python3 ~/meu-agente/agenda_template.py --listar`.
- **Dia e hora:** nos prompts com agenda o agente recebe a data e a hora de agora, para entender "amanhã" e "sexta".
- **Conversa em andamento:** depois da primeira mensagem o cliente não precisa repetir a frase de entrada para continuar o agendamento.
- Se não for possível gravar o arquivo (planilha aberta no Excel, por exemplo), o agente guarda o agendamento em `~/meu-agente/agendamentos-pendentes.csv` e avisa o cliente que a equipe confirma o horário por mensagem. Copie as linhas dele para a planilha e apague o arquivo.

Por padrão, o registro é só a planilha. Quem quiser que o agente consulte e marque no próprio Google Agenda, com e-mail de confirmação, pode instalar o módulo opcional: [google-agenda-gmail.md](google-agenda-gmail.md).

## 3. Transcrição de áudio (opcional)

Quando ligada, o áudio que o cliente envia é baixado da Evolution API, transcrito e entra na conversa como texto, como se ele tivesse digitado.

| Provedor de IA | Transcrição |
|---|---|
| OpenAI | sim, usa `whisper-1` com a mesma chave do agente |
| Google Gemini | sim, usa o próprio modelo do agente |
| Anthropic | não (a API não transcreve áudio); o áudio segue sendo ignorado |

- **Ligar ou desligar:** pergunta do setup (Etapa 5.1). Desligada, o áudio é ignorado, como sempre foi.
- **Limites:** áudio de até 10 MB, tempo máximo de 60 s por operação de rede (download e envio ao provedor contam separados), no máximo 2 áudios por ciclo de 3 s (`AGENTE_MAX_AUDIOS_POR_CICLO`); o excedente é transcrito no ciclo seguinte. A transcrição é feita em sequência: enquanto um áudio é transcrito, as outras mensagens esperam (segundos no normal; mais se o provedor estiver lento). Por isso mantenha `AGENTE_MAX_AUDIOS_POR_CICLO` baixo. Ajustáveis por variável de ambiente: `AGENTE_MAX_AUDIO_BYTES`, `AGENTE_TRANSCRIBE_TIMEOUT` e `AGENTE_TRANSCRIBE_MODEL` (OpenAI). Valor inválido ou zero volta ao padrão.
- **Se falhar:** o log mostra o motivo e, se o cliente já estava numa conversa, o agente pede que ele mande por escrito.
- **Custo:** centavos por áudio, cobrados na sua conta do provedor de IA.
- **Privacidade:** com a transcrição ligada, o áudio de qualquer pessoa que escreva para o número conectado (não só de clientes em conversa) é enviado ao provedor de IA escolhido (OpenAI ou Google) para ser transcrito. Se o número também é pessoal, deixe desligada.

## Testes

```bash
python3 -m unittest discover -s tests
```

Nenhum teste chama a rede: OpenAI, Gemini e Evolution são simulados.
