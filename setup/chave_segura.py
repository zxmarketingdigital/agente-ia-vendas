#!/usr/bin/env python3
"""
chave_segura.py — Recebe uma chave de acesso SEM passar pela conversa com a IA.

Abre uma página neste próprio computador (127.0.0.1, nada vai para a internet) com um
campo de senha. O aluno cola a chave ali; ela volta só para o script que chamou, que a
grava num arquivo local. A chave nunca é impressa nem vira argumento de comando.

Sem navegador (servidor/VPS): use terminal=True, que pede a chave no terminal sem mostrar.
Só biblioteca padrão. Funciona em macOS, Windows e Linux.
"""
import getpass
import html
import os
import re
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

ESPERA_PADRAO = 540  # segundos: cabe no limite de 10 minutos por comando das IAs
_FORMATO = re.compile(r"[A-Za-z0-9_.~+/=-]{20,}")

_PAGINA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{titulo}</title>
<style>body{{font:17px/1.5 system-ui,sans-serif;max-width:520px;margin:8vh auto;padding:0 20px;color:#1b1b1f;background:#fff}}
input,button{{font:inherit;width:100%;box-sizing:border-box;padding:12px;border-radius:8px;border:1px solid #777}}
button{{margin-top:12px;background:#1b1b1f;color:#fff;cursor:pointer}}.erro{{color:#b00020;font-weight:600}}</style>
</head><body><h1>{titulo}</h1>{corpo}</body></html>"""

_FORM = """{erro}<p><label for="chave">{instrucao}</label></p>
<form method="post" autocomplete="off"><input id="chave" name="chave" type="password" autocomplete="off" autofocus required>
<button type="submit">Guardar neste computador</button></form>
<p>A chave fica só neste computador. Não cole a chave na conversa com a IA.</p>"""

_ERRO = ("Isso não parece uma chave completa. Copie de novo, inteira, "
         "sem espaços nem quebra de linha.")


def formato_ok(chave):
    return bool(_FORMATO.fullmatch(chave or ""))


def _sem_navegador():
    return sys.platform.startswith("linux") and not (
        os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _pedir_no_terminal(titulo):
    print(f"{titulo}\nCole a chave e tecle ENTER. Ela não aparece na tela: é assim mesmo.")
    try:
        chave = getpass.getpass("Chave: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelado.")
        return None
    if not formato_ok(chave):
        print(f"❌ {_ERRO}")
        return None
    return chave


def pedir_chave(titulo, instrucao, terminal=False, espera=ESPERA_PADRAO, abrir=webbrowser.open):
    """Devolve a chave digitada pelo aluno, ou None (cancelou, tempo esgotado, sem navegador)."""
    if terminal:
        return _pedir_no_terminal(titulo)
    if _sem_navegador():
        print("❌ Este computador não tem navegador para abrir a página da chave.")
        print("IA: consulte a Etapa 4 do SETUP.md. Em servidor sem navegador, use")
        print("--terminal somente com entrada privada, fora da conversa e dos logs.")
        return None

    recebida = []
    pronto = threading.Event()
    trava = threading.Lock()
    caminho = "/" + secrets.token_urlsafe(24)

    class Pagina(BaseHTTPRequestHandler):
        timeout = 30

        def log_message(self, *_args):
            pass

        def _responder(self, corpo, status=200):
            dados = _PAGINA.format(titulo=html.escape(titulo), corpo=corpo).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(dados)
            self.wfile.flush()
            self.close_connection = True

        def _valido(self):
            if self.path == caminho and self.headers.get("Host") == endereco:
                return True
            self._responder("<p>Página não encontrada.</p>", 404)
            return False

        def _form(self, erro=""):
            aviso = f'<p class="erro" role="alert">{html.escape(erro)}</p>' if erro else ""
            self._responder(_FORM.format(erro=aviso, instrucao=html.escape(instrucao)))

        def do_GET(self):
            if self._valido():
                self._form()

        def do_POST(self):
            if not self._valido():
                return
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                tamanho = 0
            if not 0 < tamanho <= 20000:
                return self._form(_ERRO)
            campos = parse_qs(self.rfile.read(tamanho).decode("utf-8", "replace"))
            chave = campos.get("chave", [""])[0].strip()
            if not formato_ok(chave):
                return self._form(_ERRO)
            with trava:
                if not recebida:
                    recebida.append(chave)
            try:
                self._responder("<p>Chave recebida. Pode fechar esta página e voltar para a "
                                "conversa com a IA.</p>")
            finally:
                pronto.set()

    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Pagina)
    except OSError:
        print("❌ Não consegui abrir a página neste computador: a área restrita da IA bloqueou.")
        print("IA: peça autorização pelo aplicativo e tente abrir a página novamente.")
        return None
    servidor.daemon_threads = True
    endereco = f"127.0.0.1:{servidor.server_port}"
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        url = f"http://{endereco}{caminho}"
        print("🔒 Abri uma página no navegador deste computador. O aluno cola a chave lá, não aqui.")
        print(f"   Se ela não abriu, o aluno abre este endereço: {url}")
        print(f"   Esperando até {max(1, espera // 60)} min...", flush=True)
        try:
            abrir(url)
        except Exception:
            pass  # o endereço já está na tela
        if not pronto.wait(espera):
            print("❌ O tempo acabou e nenhuma chave chegou. IA: abra a página novamente.")
            return None
    except KeyboardInterrupt:
        print("\nCancelado.")
        return None
    finally:
        servidor.shutdown()
        servidor.server_close()
    return recebida[0]
