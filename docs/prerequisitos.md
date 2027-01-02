# O que você precisa para começar

## 1. Instale um aplicativo no computador

Escolha o [Claude](https://claude.com/download), com a aba **Code**, ou o [ChatGPT](https://chatgpt.com/download), com o **Codex**. Os dois têm versão para Mac e Windows.

| Aplicativo no Linux | Versões disponíveis para teste |
|---|---|
| Claude, aba Code | Ubuntu e Debian |
| ChatGPT, com Codex | Ubuntu, Debian, Fedora e Arch |

Se você usa outro Linux, fale com a [IA de Suporte](https://suporte.zxlab.com.br/hub). Você pode abrir o aplicativo sem instalar o Node.js.

## 2. Prepare o Docker

- **Mac e Windows:** baixe o [Docker Desktop](https://www.docker.com/products/docker-desktop). Instale, abra e aguarde até ele ficar pronto.
- **Linux:** não precisa instalar o Docker Desktop. A IA prepara o Docker e o Docker Compose durante a configuração. Autorize quando o sistema pedir.

### Avisos do Docker Desktop no Windows

Na maioria dos computadores com Windows, o instalador do Docker já prepara o WSL. Se um destes avisos aparecer, siga o passo a passo dele.

> ⚠️ **Se aparecer "WSL is not installed" / "There was a problem with WSL" (Windows), NÃO
> é problema de BIOS — é só o recurso WSL nunca ter sido ativado nesse Windows.** É o erro
> mais comum de quem está instalando pela primeira vez. Resolve em 3 passos, sem mexer em
> BIOS/UEFI:
> 1. Abra o **PowerShell como Administrador** (clique direito no ícone → "Executar como
>    Administrador").
> 2. Rode `wsl --install` (se já tiver o WSL mas desatualizado, use `wsl --update`).
> 3. **Reinicie o computador** e abra o Docker Desktop de novo — espere o ícone da baleia
>    ficar estável.
>
> Só volte pro passo de BIOS abaixo se o Docker Desktop mostrar especificamente
> **"Virtualization support not detected"** (mensagem diferente, sem falar de WSL) — aí
> sim é a virtualização do processador que está desligada.

> ⚠️ **Se aparecer "Virtualization support not detected", o Docker está instalado mas não
> consegue iniciar.** Reinstalar não resolve: no Windows, reinicie e entre na BIOS/UEFI
> (F2, F10, DEL ou ESC), ative **Intel VT-x**, **AMD-V** ou **SVM Mode** em Advanced,
> CPU Configuration ou Security, salve e reinicie. Depois, no PowerShell como Administrador,
> rode `wsl --install`, reinicie de novo e abra o Docker Desktop.

No Mac, a virtualização já vem ligada de fábrica. Se esse erro aparecer, desinstale e reinstale o Docker Desktop. No Linux, informe o aviso à IA para ela conferir.

## 3. Abra uma pasta nova e vazia no aplicativo

No Claude, vá para a aba **Code**, selecione o ambiente **Local** e clique em **Open folder…**. Selecione **Opus** com esforço **alto**.

No ChatGPT, abra o **Codex** e selecione a pasta. Escolha **GPT-6-Sol** com esforço **alto**.

## 4. Peça para a IA baixar o kit

Envie na conversa:

> Baixa este repositório direto nesta pasta, sem criar outra pasta dentro, lê o SETUP.md dele e me avisa quando estiver pronto para começar: https://github.com/zxmarketingdigital/agente-ia-vendas

## 5. Comece a configuração

Quando a IA avisar que os arquivos estão prontos, escreva **INICIAR SETUP**.

A IA verifica o Python, o Node.js, o Git e o Docker. Se faltar algo, a IA tenta instalar. Clique para permitir quando o sistema pedir. Se a IA indicar um instalador oficial, siga as telas dele. No instalador do Python para Windows, marque **Add python.exe to PATH**. Se a IA pedir, feche e reabra o aplicativo na mesma pasta.

No Mac, permita que o Claude ou o ChatGPT acesse a pasta do kit se o sistema pedir. Se já negou, vá a **Ajustes do Sistema → Privacidade e Segurança → Arquivos e Pastas** e permita o acesso do aplicativo escolhido.

Veja também o [guia visual](guia.html).
