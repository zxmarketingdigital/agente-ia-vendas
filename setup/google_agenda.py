#!/usr/bin/env python3
"""
google_agenda.py — Liga o Google Agenda e o Gmail do próprio aluno no agente (OPCIONAL)

A IA do setup roda os passos nesta ordem; o aluno só clica nas telas do Google:

  python3 setup/google_agenda.py abrir                 abre a página do Google (criar a conexão)
  python3 setup/google_agenda.py conectar              usa o arquivo baixado e pede a autorização
  python3 setup/google_agenda.py configurar ...        horário de atendimento, duração etc.
  python3 setup/google_agenda.py testar --email X      evento e e-mail de teste (X: de OUTRA conta)
  python3 setup/google_agenda.py ligar                 coloca o módulo no agente

  python3 setup/google_agenda.py status | avisos | desligar | desinstalar

No Windows, use "python" no lugar de "python3".

Nenhum passo mostra chave, senha ou conteúdo do arquivo do Google na tela.
"""

import argparse
import base64
import hashlib
import html
import http.server
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import time
import types
import urllib.parse
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODULO = "google_agenda_template.py"
LINK_GOOGLE = ("https://console.cloud.google.com/auth/overview/personal"
               "?apis=ws,wsmcp,tasksmcp&clientType=desktop&isAgent=true")
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
LINK_PERMISSOES = "https://studio.workspace.google.com/settings"
ESPERA = 600  # segundos que uma tela espera o clique
SEMPRE = "ALLOW_TOOL_ALWAYS"  # a única resposta que vale para qualquer cliente
DIAS = {"seg": 0, "ter": 1, "qua": 2, "qui": 3, "sex": 4, "sab": 5, "dom": 6}

# Ganchos que agentes instalados antes deste módulo ainda não têm: (arquivo, trecho antigo, trecho novo)
_IMPORTE = ("\ntry:  # módulo opcional (setup/google_agenda.py). Sem ele, nada muda.\n"
            "    import google_agenda_template as google_agenda\n"
            "    google_agenda.COMPLETO  # última linha do módulo: arquivo cortado não chega nela\n"
            "except Exception as e:  # módulo estragado nunca derruba o agente\n    google_agenda = None\n"
            "    if getattr(e, \"name\", None) != \"google_agenda_template\":\n"
            "        logging.getLogger(__name__).error("
            "f\"📆 Google Agenda não carregou, seguindo só com a planilha: {e}\")\n")
GANCHOS = [
    ("agent.py", "from agenda_template import extract_agendamento, registrar_agendamento\n",
     "from agenda_template import extract_agendamento, registrar_agendamento\n" + _IMPORTE),
    ("agent.py", "        return None\n\n    # 2. Criar/carregar lead\n",
     "        return None\n\n    # Google Agenda ligado: ele cuida da conversa com os horários reais.\n"
     "    if google_agenda and google_agenda.ativo():\n"
     "        return google_agenda.atender(phone, sender_name, text, call_ai)\n\n"
     "    # 2. Criar/carregar lead\n"),
    ("watcher.py", "import audio_template\n", "import audio_template\n" + _IMPORTE),
    ("watcher.py", "            save_state(state)\n            time.sleep(POLL_INTERVAL)\n",
     "            if google_agenda and google_agenda.ativo():\n"
     "                google_agenda.despachar_avisos(send_whatsapp)\n\n"
     "            save_state(state)\n            time.sleep(POLL_INTERVAL)\n"),
]


class Erro(Exception):
    """Mensagem pronta para o aluno."""


def pasta() -> Path:
    return Path("~/meu-agente").expanduser()


def modulo():
    """O módulo da agenda, usando o agente já instalado em ~/meu-agente."""
    if not (pasta() / "agent_core_template.py").exists():
        raise Erro("O agente ainda não está instalado. Termine a Etapa 7 do SETUP antes desta.")
    for d in (str(REPO / "templates" / "shared"), str(pasta())):
        if d in sys.path:
            sys.path.remove(d)
        sys.path.insert(0, d)  # ~/meu-agente vem primeiro; o repo completa o que faltar
    if "google_agenda_template" not in sys.modules:  # a cópia do setup: a instalada pode estar estragada
        sys.modules["google_agenda_template"] = conferir_modulo(_origem().read_bytes())
    return sys.modules["google_agenda_template"]


def _origem() -> Path:
    return REPO / "templates" / "shared" / MODULO


def conferir_modulo(codigo: bytes):
    """Carrega o módulo a partir do texto. Arquivo cortado ou com erro para aqui, antes de chegar ao agente."""
    m = types.ModuleType("google_agenda_template")
    m.__file__ = str(_origem())
    try:
        exec(compile(codigo, MODULO, "exec"), m.__dict__)
        m.COMPLETO
    except Exception as e:
        raise Erro(f"O arquivo do módulo está incompleto ou com erro ({type(e).__name__}). Baixe o setup de novo "
                   "e repita este passo. Nada foi alterado no agente.")
    return m


def instalar_modulo(codigo: bytes):
    """Grava ao lado, confere o que ficou no disco e só então troca: o agente nunca lê um arquivo pela metade."""
    tmp = pasta() / (MODULO + ".novo")
    try:
        with open(tmp, "wb") as f:
            f.write(codigo)
            f.flush()
            os.fsync(f.fileno())
        conferir_modulo(tmp.read_bytes())
        os.replace(tmp, pasta() / MODULO)
    finally:
        tmp.unlink(missing_ok=True)


# ── Arquivo de configuração ───────────────────────────────────────────────────

def _arq() -> Path:
    return pasta() / "google-agenda.json"


def ler() -> dict:
    try:
        return json.loads(_arq().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        raise Erro("O arquivo google-agenda.json está estragado. Rode \"desinstalar\" e refaça os passos.")


def gravar(dados: dict):
    """Grava de uma vez só, legível apenas pelo dono (no Windows, vale a proteção da pasta do usuário)."""
    tmp = _arq().with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, _arq())


# ── Tela local (só neste computador) ──────────────────────────────────────────

_PAGINA = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Agente</title>
<style>body{{font:18px system-ui,sans-serif;max-width:560px;margin:12vh auto;padding:0 20px;line-height:1.5}}
button{{display:block;width:100%;margin:10px 0;padding:14px;font-size:17px;cursor:pointer}}
pre{{white-space:pre-wrap;background:#f3f3f3;padding:14px;border-radius:8px}}</style>{corpo}</html>"""


def _servidor(tratar):
    """Servidor em 127.0.0.1, porta livre. tratar(metodo, caminho, campos) -> (html, resultado|None)."""
    caixa = {}

    class H(http.server.BaseHTTPRequestHandler):
        def _responde(self, metodo, campos):
            corpo, resultado = tratar(metodo, urllib.parse.urlsplit(self.path).path, campos)
            dados = _PAGINA.format(corpo=corpo).encode("utf-8")
            self.send_response(200 if corpo else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(dados)
            if resultado is not None:
                caixa["r"] = resultado

        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            self._responde("GET", {k: v[0] for k, v in q.items()})

        def do_POST(self):
            n = min(int(self.headers.get("Content-Length") or 0), 10000)
            q = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
            self._responde("POST", {k: v[0] for k, v in q.items()})

        def log_message(self, *a):
            pass  # o endereço da volta traz o código do Google: nunca vai para a tela

    s = http.server.HTTPServer(("127.0.0.1", 0), H)
    s.timeout = 1
    return s, caixa


def _esperar(s, caixa):
    fim = time.time() + ESPERA
    try:
        while "r" not in caixa:
            if time.time() > fim:
                raise Erro("Passou o tempo de espera e ninguém clicou. Rode o passo de novo.")
            s.handle_request()
    finally:
        s.server_close()
    return caixa["r"]


def _abrir(url: str) -> bool:
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def perguntar_ao_dono(pedido: dict) -> str:
    """
    Mostra o pedido do Google, com as opções exatas que ele mandou, e espera o clique do DONO.
    A IA do setup não responde por ele: a resposta só vem da página aberta no navegador.
    """
    campo = ((pedido.get("requestedSchema") or {}).get("properties") or {}).get("approval_choice") or {}
    opcoes = [str(o) for o in campo.get("enum") or []]
    nomes = campo.get("enumNames") or []
    if not opcoes:
        raise Erro("O Google pediu uma aprovação em um formato que não reconheci. Nada foi enviado.")
    if SEMPRE in opcoes:
        i = opcoes.index(SEMPRE)
        ajuda = (f"Para o agente mandar a confirmação sozinho, clique em <b>"
                 f"{html.escape(str(nomes[i] if i < len(nomes) else SEMPRE))}</b>. Permitir uma vez, ou sempre só "
                 "para este destinatário, não serve: o próximo cliente tem outro e-mail. O Google guarda a "
                 "escolha por 90 dias.")
    else:
        ajuda = ("O Google não ofereceu a opção de sempre permitir a ferramenta, então o e-mail automático vai "
                 "ficar desligado. Em conta de empresa, quem libera é o administrador.")
    chave = secrets.token_urlsafe(24)
    botoes = "".join(
        f'<button name="e" value="{i}">{html.escape(str(nomes[i] if i < len(nomes) else o))}</button>'
        for i, o in enumerate(opcoes))
    tela = (f"<h2>O Google pede a sua aprovação</h2><pre>{html.escape(str(pedido.get('message') or ''))}</pre>"
            f"<p>{ajuda}</p>"
            f'<form method="post"><input type="hidden" name="k" value="{chave}">{botoes}</form>')

    def tratar(metodo, caminho, campos):
        if caminho != "/" + chave:
            return "", None
        if metodo == "GET":
            return tela, None
        if campos.get("k") != chave or not campos.get("e", "").isdigit() or int(campos["e"]) >= len(opcoes):
            return "", None
        return "<h2>Pronto!</h2><p>Pode fechar esta aba e voltar para o setup.</p>", opcoes[int(campos["e"])]

    s, caixa = _servidor(tratar)
    print("👉 Abri uma página no navegador com um pedido do Google. Leia e clique na sua escolha.")
    if not _abrir(f"http://127.0.0.1:{s.server_port}/{chave}"):
        s.server_close()
        raise Erro("Não consegui abrir o navegador. Rode este passo no computador do agente, com o navegador aberto.")
    return _esperar(s, caixa)


# ── Passos ────────────────────────────────────────────────────────────────────

def cmd_abrir(_):
    print("Vou abrir a página do Google para criar a sua conexão. São 3 cliques:\n"
          "  1. Entre com a conta Google da agenda do negócio. Se ele pedir, aceite os termos e ligue a\n"
          "     verificação em duas etapas (o Google exige).\n"
          "  2. Crie o projeto (qualquer nome), aceite a política e clique em criar o cliente.\n"
          "  3. Clique em baixar o JSON e deixe o arquivo na pasta Downloads. Não abra nem mande no chat.\n"
          "Não precisa de cartão. Se o Google oferecer ativar cobrança ou teste grátis, ignore.\n")
    if not _abrir(LINK_GOOGLE):
        print("Abra este endereço no navegador:\n" + LINK_GOOGLE)


def _achar_json(informado: str = "") -> Path:
    if informado:
        p = Path(informado).expanduser()
        if not p.is_file():
            raise Erro(f"Não achei o arquivo {p}.")
        return p
    achados = []
    for d in ("~/Downloads", "~/Transferências"):
        achados += Path(d).expanduser().glob("client_secret*.json")
    if not achados:
        raise Erro("Não achei o arquivo do Google na pasta Downloads (o nome começa com client_secret). "
                   "Baixe de novo ou informe o caminho com --arquivo.")
    return max(achados, key=lambda p: p.stat().st_mtime)


def _ler_cliente(arq: Path) -> dict:
    try:
        d = json.loads(arq.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        raise Erro("Esse arquivo não é o que o Google gera. Baixe o JSON de novo.")
    c = d.get("installed") if isinstance(d, dict) else None
    if not isinstance(c, dict) or not str(c.get("client_id", "")).endswith(".apps.googleusercontent.com"):
        raise Erro("Esse arquivo é de outro tipo de conexão. Use o link do passo \"abrir\", que já vem com o "
                   "tipo certo (aplicativo para computador).")
    return {"client_id": c["client_id"], "client_secret": c.get("client_secret", "")}


def cmd_conectar(a):
    ga = modulo()
    arq = _achar_json(a.arquivo)
    cliente = _ler_cliente(arq)
    estado, verificador = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()

    def tratar(metodo, caminho, campos):
        if metodo != "GET" or caminho != "/" or not secrets.compare_digest(
                campos.get("state", "").encode(), estado.encode()):
            return "", None
        if campos.get("code"):
            return "<h2>Conectado!</h2><p>Pode fechar esta aba e voltar para o setup.</p>", {"code": campos["code"]}
        return "<h2>Não conectou</h2><p>Volte para o setup.</p>", {"erro": campos.get("error", "sem resposta")}

    s, caixa = _servidor(tratar)
    volta = f"http://127.0.0.1:{s.server_port}"
    url = AUTH_URL + "?" + urllib.parse.urlencode({
        "client_id": cliente["client_id"], "redirect_uri": volta, "response_type": "code",
        "scope": f"{ga.ESCOPO_AGENDA} {ga.ESCOPO_EMAIL}", "state": estado,
        "code_challenge": desafio, "code_challenge_method": "S256",
        "access_type": "offline", "prompt": "consent"})
    print("👉 Abri a página do Google. Entre com a MESMA conta do passo anterior, marque as duas caixas\n"
          "   (ver e editar eventos da agenda, enviar e-mail) e clique em Continuar.")
    if not _abrir(url):
        print("Se o navegador não abriu, cole este endereço nele:\n" + url)
    r = _esperar(s, caixa)
    if "erro" in r:
        raise Erro("O Google não autorizou"
                   + (" porque você cancelou. Rode o passo de novo." if r["erro"] == "access_denied"
                      else ". Confira se entrou com a mesma conta que criou a conexão."))
    form = {"client_id": cliente["client_id"], "code": r["code"], "code_verifier": verificador,
            "redirect_uri": volta, "grant_type": "authorization_code"}
    if cliente["client_secret"]:
        form["client_secret"] = cliente["client_secret"]
    try:
        status, txt = ga._http_post(ga.TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                                    urllib.parse.urlencode(form).encode(), ga.TIMEOUT)
        t = json.loads(txt)
    except (OSError, ValueError):
        raise Erro("Não consegui falar com o Google. Confira a internet e rode o passo de novo.")
    if status != 200 or not t.get("refresh_token"):
        raise Erro("O Google não devolveu o acesso permanente. Rode o passo de novo.")
    escopos = set(str(t.get("scope", "")).split())
    if ga.ESCOPO_AGENDA not in escopos:
        raise Erro("Faltou marcar a caixa da agenda. Rode o passo de novo e marque as duas caixas.")
    if t.get("refresh_token_expires_in"):
        print("⚠️ Você autorizou por tempo limitado. Quando vencer, será preciso repetir este passo.")
    c = ler()
    c.update(cliente, refresh_token=t["refresh_token"], tem_email=ga.ESCOPO_EMAIL in escopos)
    c["email"] = {"ativo": False}  # só liga depois do teste, com a aprovação do dono
    c.pop("conta", None)
    gravar(c)
    print("✅ Google conectado. A chave ficou guardada só neste computador.")
    if not c["tem_email"]:
        print("ℹ️ A caixa de enviar e-mail não foi marcada: o agente vai marcar na agenda, sem mandar e-mail.")
    print(f"🧹 Pode apagar o arquivo {arq.name} da pasta Downloads: ele não é mais necessário.")


def ler_horario(texto: str) -> dict:
    """'seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00' → {"0": [["08:00","12:00"], ...], ...}"""
    saida = {}
    for bloco in filter(None, (b.strip().lower().replace("á", "a") for b in texto.split(";"))):
        partes = bloco.split()
        m = re.fullmatch(r"([a-z]{3})(?:-([a-z]{3}))?", partes[0])
        if not m or m[1] not in DIAS or (m[2] and m[2] not in DIAS) or len(partes) < 2:
            raise Erro(f"Não entendi o horário \"{bloco}\". Exemplo: seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00")
        de, ate = DIAS[m[1]], DIAS[m[2] or m[1]]
        dias = [(de + i) % 7 for i in range((ate - de) % 7 + 1)]
        faixas = []
        for f in partes[1:]:
            h = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)-([01]\d|2[0-3]):([0-5]\d)", f)
            if not h or f[:5] >= f[6:] or (faixas and f[:5] < faixas[-1][1]):
                raise Erro(f"Não entendi a faixa \"{f}\". Use HH:MM-HH:MM, em ordem.")
            faixas.append([f[:5], f[6:]])
        for d in dias:
            if str(d) in saida:
                raise Erro("O mesmo dia da semana apareceu duas vezes no horário.")
            saida[str(d)] = faixas
    if not saida:
        raise Erro("Faltou o horário de atendimento.")
    return saida


def cmd_configurar(a):
    ga = modulo()
    horario = ler_horario(a.horario)
    dono = re.sub(r"\D", "", a.whatsapp_dono)
    if not 12 <= len(dono) <= 15:
        raise Erro("O WhatsApp de aviso precisa do 55 e do DDD, só números. Exemplo: 5585999990000")
    if not 10 <= a.duracao <= 480 or not 0 <= a.antecedencia <= 10080 or not 1 <= a.dias <= 60 or a.limite < 1:
        raise Erro("Confira os números: duração de 10 a 480 minutos, antecedência até 10080, de 1 a 60 dias.")
    c = ler()
    if not c.get("refresh_token"):
        raise Erro("Falta conectar o Google. Rode o passo \"conectar\" primeiro.")
    try:
        ga.fuso(a.fuso)
    except ga.ErroGoogle:
        raise Erro(f"Não reconheci o fuso {a.fuso}. Exemplo: America/Sao_Paulo. No Windows, fora do Brasil, "
                   "rode antes: python -m pip install tzdata")
    c.update(negocio=a.negocio.strip(), horario=horario, duracao_min=a.duracao, antecedencia_min=a.antecedencia,
             dias_a_frente=a.dias, limite_por_cliente=a.limite, fuso=a.fuso, whatsapp_dono=dono,
             calendario=c.get("calendario") or "primary")
    gravar(c)
    try:
        horas = ga.livres(ga._eventos(novo=True))
    except ga.ErroGoogle as e:
        raise Erro(f"Configuração salva, mas não consegui ler a agenda: {ga.MOTIVOS.get(e.codigo, e.codigo)}.")
    print("✅ Configurado. Horários livres que o agente ofereceria agora:")
    for dia, hs in ga._por_dia(horas)[:5]:
        print(f"   {dia}: {', '.join(hs)}")
    if not horas:
        print("   nenhum. Confira o horário de atendimento e se a agenda não está toda ocupada.")
    print("Confira com a sua agenda. Se algo estiver errado, me diga antes de seguir.")


def _com_aprovacao(ga, servidor: str, nome: str, argumentos: dict):
    """Chama a ferramenta; se o Google pedir aprovação, quem decide é o dono, na página. → (dados, escolha)"""
    decisao = None
    for _ in range(3):
        try:
            return ga.chamar_ferramenta(servidor, nome, argumentos, decisao), (decisao or {}).get("escolha", "")
        except ga.PrecisaAprovar as p:
            if servidor == "email":  # o Google perguntou: a permissão que estava anotada não vale mais
                gravar({**ler(), "email": {"ativo": False}})
            decisao = {"estado": p.estado, "escolha": perguntar_ao_dono(p.pedido)}
    raise Erro("O Google continuou pedindo aprovação. Rode o passo de novo.")


def _caixa(endereco: str) -> str:
    """A caixa de entrada por trás do endereço: o Google trata nome+teste@ (e pontos, no Gmail) como a mesma."""
    nome, _, dominio = endereco.strip().lower().rpartition("@")
    nome = nome.split("+")[0]
    if dominio in ("gmail.com", "googlemail.com"):
        nome, dominio = nome.replace(".", ""), "gmail.com"
    return f"{nome}@{dominio}"


def _anotar_conta(evento: dict):
    """Guarda o endereço da conta conectada, lido de um evento que ela mesma criou."""
    if evento.get("email"):
        gravar({**ler(), "conta": evento["email"]})


def _recusar_propria(endereco: str):
    conta = ler().get("conta")
    if conta and _caixa(endereco) == _caixa(conta):
        raise Erro("Esse é o e-mail da própria conta conectada. Para ele o Google envia sem pedir aprovação, e o "
                   "teste não provaria nada. Use um e-mail de OUTRA conta (sua ou de alguém que aceite receber o "
                   "teste): testar --so-email --email outra-conta@exemplo.com")


def _permissao_anotada(ga) -> int:
    """
    Quando o dono escolheu "sempre permitir", se ainda estiver no prazo. A anotação é apagada assim que o Google
    volta a perguntar, no teste ou no agente.
    """
    em = int((ler().get("email") or {}).get("aprovado_em") or 0)
    return em if em and 0 <= time.time() - em < ga.VALIDADE_EMAIL_DIAS * 86400 else 0


def _testar_email(ga, endereco: str):
    """
    O e-mail automático só liga com prova: "sempre permitir a ferramenta" escolhido agora, ou uma escolha
    anterior anotada e no prazo. O Google não perguntar NÃO é prova: ele nunca pergunta quando o destino é a
    própria conta (ou um apelido dela), e perguntaria ao mandar para o primeiro cliente.
    """
    msg = ga.texto_email(ga._agora() + timedelta(days=1))
    msg["subject"] = "TESTE: " + msg["subject"]
    _, escolha = _com_aprovacao(ga, "email", "send_message", {"to": [endereco], **msg})
    print("✅ E-mail de teste enviado. Confira a caixa de entrada de quem recebeu.")
    if escolha == SEMPRE:
        gravar({**ler(), "email": {"ativo": True, "aprovado_em": int(time.time())}})
        print(f"✅ E-mail automático liberado por {ga.VALIDADE_EMAIL_DIAS} dias.")
        return
    antes = 0 if escolha else _permissao_anotada(ga)
    gravar({**ler(), "email": {"ativo": bool(antes), **({"aprovado_em": antes} if antes else {})}})
    if antes:
        ate = datetime.fromtimestamp(antes) + timedelta(days=ga.VALIDADE_EMAIL_DIAS)
        print(f"ℹ️ O Google não perguntou nada: continua valendo a permissão anterior, até {ate.strftime('%d/%m/%Y')}.\n"
              f"   Para renovar, remova a permissão de enviar e-mail em {LINK_PERMISSOES} e rode o teste de novo.")
    elif escolha:
        print("⚠️ Essa escolha não vale para os seus clientes, então o e-mail automático ficou DESLIGADO. Para "
              "ligar, rode o teste de novo e escolha sempre permitir a FERRAMENTA (não só o destinatário).")
    else:
        print("⚠️ O Google enviou sem pedir a sua aprovação e não tenho uma permissão anotada no prazo, então o "
              "e-mail automático ficou DESLIGADO. Há dois motivos possíveis:\n"
              "   1. O endereço é da própria conta conectada ou um apelido dela. Use o e-mail de OUTRA conta.\n"
              f"   2. Sobrou uma permissão antiga no Google. Remova a de enviar e-mail em {LINK_PERMISSOES}.\n"
              "   Depois rode: testar --so-email --email outra-conta@exemplo.com")


def cmd_testar(a):
    ga = modulo()
    c = ler()
    if not c.get("horario"):
        raise Erro("Falta configurar. Rode o passo \"configurar\" primeiro.")
    a.email = a.email.strip()
    if a.email and not ga._EMAIL.fullmatch(a.email):
        raise Erro("Esse e-mail de teste não parece certo.")
    try:
        if a.email:
            if not c.get("conta"):
                _anotar_conta(next((e["creator"] for e in ga._eventos(novo=True)
                                    if (e.get("creator") or {}).get("self")), {}))
            _recusar_propria(a.email)
        if not a.so_email:
            livre = ga.livres(ga._eventos(novo=True))
            if not livre:
                raise Erro("Não há horário livre no período para criar o evento de teste.")
            ini = livre[-1]
            codigo = "AG-" + secrets.token_hex(4).upper()
            criado, _ = _com_aprovacao(ga, "agenda", "create_event", {
                "calendarId": c["calendario"], "summary": "TESTE do agente (pode apagar)",
                "description": f"Evento de teste. Código: {codigo}",
                "startTime": ga._local(ini), "endTime": ga._local(ini + timedelta(minutes=c["duracao_min"])),
                "timeZone": c["fuso"], "availability": "AVAILABILITY_BUSY", "notificationLevel": "NONE"})
            _anotar_conta(criado.get("creator") or {})
            eventos = ga._eventos(novo=True)
            if not any(codigo in (e.get("description") or "") for e in eventos):
                raise Erro("O Google aceitou o evento de teste, mas ele não apareceu na leitura. Não ligue ainda: "
                           "espere um minuto e rode o teste de novo.")
            if ini in ga.livres(eventos):
                raise Erro("O evento de teste apareceu, mas o horário continuou livre. Não ligue o módulo.")
            print(f"✅ Agenda: criei \"TESTE do agente\" em {ga._quando(ini)} e o horário saiu dos livres.\n"
                  "   Confira no seu Google Agenda e apague o evento: o agente não apaga nada da sua agenda.")
        if a.email and not c.get("tem_email"):
            print("ℹ️ E-mail não testado: a permissão de enviar não foi dada no passo \"conectar\".")
        elif a.email:
            _recusar_propria(a.email)  # de novo: o evento de teste pode ter revelado qual é a conta
            _testar_email(ga, a.email)
        else:
            print("ℹ️ E-mail não testado, então continua desligado. Para ligar: testar --so-email "
                  "--email outra-conta@exemplo.com (um e-mail que não seja o da conta conectada)")
    except ga.ErroGoogle as e:
        raise Erro(f"O teste falhou: {ga.MOTIVOS.get(e.codigo, e.codigo)}.")


def aplicar_ganchos(textos: dict) -> dict:
    """Acrescenta os ganchos que faltam. Arquivo mudado à mão: recusa em vez de adivinhar."""
    novos = dict(textos)
    for nome, antigo, novo in GANCHOS:
        if novo in novos[nome]:
            continue
        if novos[nome].count(antigo) != 1:
            raise Erro(f"O seu {nome} foi modificado e não encontrei o ponto certo para ligar a agenda. "
                       "Gere o arquivo de novo pela Etapa 6 do SETUP e repita este passo. Nada foi alterado.")
        novos[nome] = novos[nome].replace(antigo, novo)
    return novos


def cmd_ligar(_):
    modulo()
    codigo = _origem().read_bytes()
    conferir_modulo(codigo)  # antes de tocar em qualquer arquivo do agente
    c = ler()
    if not c.get("refresh_token") or not c.get("horario"):
        raise Erro("Falta conectar ou configurar antes de ligar.")
    core = (pasta() / "agent_core_template.py").read_text(encoding="utf-8")
    if "[[AGENDAR" not in core:
        raise Erro("O seu agente não trabalha com agendamento. Este módulo é para clínica, consultório, "
                   "estética, salão e barbearia (opções 1 e 2 da Etapa 5).")
    textos = {}
    for nome in ("agent.py", "watcher.py"):
        # newline="": mantém o fim de linha que o arquivo já usa no Windows
        with open(pasta() / nome, encoding="utf-8", newline="") as f:
            textos[nome] = f.read()
    crlf = {n: "\r\n" in t for n, t in textos.items()}
    novos = aplicar_ganchos({n: t.replace("\r\n", "\n") for n, t in textos.items()})
    for nome, t in novos.items():
        try:
            compile(t, nome, "exec")
        except (SyntaxError, ValueError):
            raise Erro(f"O seu {nome} está com erro. Gere o arquivo de novo pela Etapa 6 do SETUP e repita este "
                       "passo. Nada foi alterado.")
    instalar_modulo(codigo)  # primeiro o módulo pronto, depois os ganchos, e só no fim o "ativo"
    for nome, t in novos.items():
        if crlf[nome]:
            t = t.replace("\n", "\r\n")
        if t != textos[nome]:
            shutil.copy2(pasta() / nome, pasta() / f"{nome}.antes-agenda")
            tmp = pasta() / f"{nome}.novo"
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(t)
            os.replace(tmp, pasta() / nome)
    c["ativo"] = True
    gravar(c)
    print("✅ Módulo ligado. Falta reiniciar o agente para valer (veja o comando do seu sistema no SETUP).")
    print("   E-mail de confirmação: " + ("ligado" if (c.get("email") or {}).get("ativo") else "desligado"))


def _apagar_historico(tudo: bool):
    """
    Regra do Google: nada técnico por mais de 30 dias, e nada depois de desconectar. Desligar não desconecta:
    ficam só as marcações futuras (código, cliente e hora, dados do próprio agente) para poder religar. Antes de
    apagar, mostra os avisos que ainda não tinham saído. A planilha e a conversa com o cliente não são tocadas.
    """
    banco = pasta() / "dados.sqlite"
    if not banco.exists():
        return
    con = sqlite3.connect(str(banco), timeout=10)
    try:
        con.execute("PRAGMA secure_delete = ON")
        existem = {n for n, in con.execute("SELECT name FROM sqlite_master WHERE name LIKE 'google_agenda_%'")}
        if "google_agenda_avisos" in existem:
            pendentes = [t for t, in con.execute("SELECT texto FROM google_agenda_avisos WHERE enviado = 0 ORDER BY id")]
            if pendentes:
                print("📌 Avisos que ainda não tinham chegado no seu WhatsApp. Anote antes de seguir:")
                for t in pendentes:
                    print("   " + t)
        with con:
            for t in ("google_agenda_avisos", "google_agenda_propostas", "google_agenda_reservas"):
                if t not in existem:
                    continue
                if tudo:
                    con.execute(f"DROP TABLE {t}")
                elif t == "google_agenda_reservas":
                    con.execute("DELETE FROM google_agenda_reservas WHERE status != 'marcado' OR fim < ?",
                                (int(time.time()),))
                    con.execute("UPDATE google_agenda_reservas SET email_status = 'antigo'")
                else:
                    con.execute(f"DELETE FROM {t}")
    except sqlite3.Error:
        raise Erro("Não consegui limpar o histórico da agenda neste computador. Feche o agente e rode este passo de novo.")
    finally:
        con.close()


def cmd_desligar(_):
    c = ler()
    if not c:
        print("O módulo já não está instalado.")
        return
    c["ativo"] = False
    gravar(c)
    _apagar_historico(tudo=False)
    print("✅ Desligado. O agente voltou a registrar só na planilha. Para religar, rode o passo \"ligar\".")


def cmd_desinstalar(_):
    try:
        c = ler()
    except Erro:
        c = {}
    if c.get("refresh_token"):
        try:
            ga = modulo()
            status, _txt = ga._http_post(REVOKE_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                                         urllib.parse.urlencode({"token": c["refresh_token"]}).encode(), ga.TIMEOUT)
            ok = status == 200
        except (OSError, Erro):
            ok = False
        print("✅ Acesso ao Google cancelado." if ok else
              "⚠️ Não consegui cancelar o acesso pelo programa. Remova em https://myaccount.google.com/connections")
    for nome in ("google-agenda.json", "google-agenda.tmp", "google-agenda.pausa", MODULO, MODULO + ".novo"):
        (pasta() / nome).unlink(missing_ok=True)
    _apagar_historico(tudo=True)
    print("✅ Módulo removido. Reinicie o agente: ele volta a registrar só na planilha.\n"
          "   O que já foi marcado continua no seu Google Agenda. O projeto criado no Google pode ser apagado em\n"
          "   https://console.cloud.google.com/cloud-resource-manager (opcional, não tem custo).")


def cmd_status(_):
    c = ler()
    if not c:
        print("Módulo não instalado. O agente registra só na planilha.")
        return
    e = c.get("email") or {}
    print(f"Google conectado: {'sim' if c.get('refresh_token') else 'não'}")
    print(f"Configurado:      {'sim' if c.get('horario') else 'não'}")
    print(f"Módulo ligado:    {'sim' if c.get('ativo') else 'não'}")
    print(f"E-mail:           {'ligado' if e.get('ativo') else 'desligado'}")
    if e.get("ativo") and e.get("aprovado_em"):
        print("Renovar e-mail:   até " + (datetime.fromtimestamp(e["aprovado_em"]) + timedelta(days=90)).strftime("%d/%m/%Y"))
    if c.get("refresh_token") and c.get("horario"):
        ga = modulo()
        try:
            print(f"Agenda agora:     respondeu, {len(ga.livres(ga._eventos(novo=True)))} horários livres")
        except ga.ErroGoogle as x:
            print(f"Agenda agora:     FALHOU, {ga.MOTIVOS.get(x.codigo, x.codigo)}")


def cmd_avisos(_):
    if not ler():
        print("Módulo não instalado. Nenhum aviso.")
        return
    linhas = modulo()._sql("SELECT * FROM google_agenda_avisos ORDER BY id DESC LIMIT 20")
    for a in linhas:
        print(f"{datetime.fromtimestamp(a['criado']).strftime('%d/%m %H:%M')} "
              f"[{'enviado' if a['enviado'] else 'na fila'}] {a['texto']}")
    if not linhas:
        print("Nenhum aviso.")


def main(argv=None) -> int:
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(encoding="utf-8", errors="replace")  # console do Windows
    p = argparse.ArgumentParser(description="Google Agenda e Gmail do agente (opcional)")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("abrir").set_defaults(f=cmd_abrir)
    x = s.add_parser("conectar")
    x.add_argument("--arquivo", default="")
    x.set_defaults(f=cmd_conectar)
    x = s.add_parser("configurar")
    x.add_argument("--negocio", required=True)
    x.add_argument("--horario", required=True, help="seg-sex 08:00-12:00 13:00-18:00; sab 08:00-12:00")
    x.add_argument("--whatsapp-dono", required=True)
    x.add_argument("--duracao", type=int, default=60)
    x.add_argument("--antecedencia", type=int, default=120)
    x.add_argument("--dias", type=int, default=14)
    x.add_argument("--limite", type=int, default=2)
    x.add_argument("--fuso", default="America/Sao_Paulo")
    x.set_defaults(f=cmd_configurar)
    x = s.add_parser("testar")
    x.add_argument("--email", default="")
    x.add_argument("--so-email", action="store_true")
    x.set_defaults(f=cmd_testar)
    for nome, f in (("ligar", cmd_ligar), ("desligar", cmd_desligar), ("desinstalar", cmd_desinstalar),
                    ("status", cmd_status), ("avisos", cmd_avisos)):
        s.add_parser(nome).set_defaults(f=f)
    a = p.parse_args(argv)
    try:
        a.f(a)
        return 0
    except Erro as e:
        print(f"❌ {e}")
        return 1
    except KeyboardInterrupt:
        print("\nInterrompido. Nada foi ligado.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
