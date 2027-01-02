"""Regressões do fluxo de instalação pelo aplicativo."""
from contextlib import redirect_stdout
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path
import re
import sys
import unicodedata
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "setup"))
import check_prerequisites as prerequisitos


FRASE_OFICIAL = (
    "Baixa este repositório direto nesta pasta, sem criar outra pasta dentro, "
    "lê o SETUP.md dele e me avisa quando estiver pronto para começar: "
    "https://github.com/zxmarketingdigital/agente-ia-vendas"
)
TERMOS_PROIBIDOS = re.compile(
    r"\b(?:terminais|terminal|powershell|cmd|git\s+bash|linhas?\s+de\s+comando|"
    r"cli|npm|curl|mkdir|brew|winget)\b|\bcd\s+|\bgit\s+(?:clone|pull)\b",
    re.IGNORECASE,
)


class TextoVisivel(HTMLParser):
    SEM_TEXTO = {"head", "script", "style", "template"}
    SEPARADORES = {"br", "div", "h1", "h2", "h3", "li", "p", "td", "th", "tr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes = []
        self.ignorar = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SEM_TEXTO:
            self.ignorar += 1
        if not self.ignorar and tag in self.SEPARADORES:
            self.partes.append(" ")

    def handle_endtag(self, tag):
        if tag in self.SEM_TEXTO:
            self.ignorar -= 1
        if not self.ignorar and tag in self.SEPARADORES:
            self.partes.append(" ")

    def handle_data(self, data):
        if not self.ignorar:
            self.partes.append(data)


def ler(caminho):
    return (REPO / caminho).read_text(encoding="utf-8")


def sem_avisos_do_windows(texto):
    """Os avisos de WSL e virtualização são a única parte fora do aplicativo."""
    inicio = texto.index("### Avisos do Docker Desktop no Windows")
    return texto[:inicio] + texto[texto.index("\n## ", inicio):]


def texto_do_guia():
    parser = TextoVisivel()
    parser.feed(ler("docs/guia.html"))
    parser.close()
    return " ".join("".join(parser.partes).split())


class SoPeloAplicativoTest(unittest.TestCase):
    def test_documentacao_do_comprador_sem_instrucoes_de_terminal(self):
        documentos = {
            "README.md": ler("README.md"),
            "docs/prerequisitos.md": sem_avisos_do_windows(ler("docs/prerequisitos.md")),
            "docs/guia.html": texto_do_guia(),
            "docs/nichos-agenda-audio.md": ler("docs/nichos-agenda-audio.md"),
        }
        for caminho, conteudo in documentos.items():
            with self.subTest(documento=caminho):
                self.assertNotRegex(conteudo, TERMOS_PROIBIDOS)

    def test_frase_oficial_identica(self):
        # no script ela sai sem acento, por causa do console do Windows
        sem_acento = unicodedata.normalize("NFD", FRASE_OFICIAL).encode("ascii", "ignore").decode()
        self.assertEqual(prerequisitos.frase_para_baixar(), sem_acento)
        for conteudo in (ler("README.md"), ler("docs/prerequisitos.md"), texto_do_guia()):
            self.assertIn(FRASE_OFICIAL, conteudo)

    def test_guia_orienta_a_colar_a_chave_somente_no_navegador(self):
        guia = texto_do_guia()
        self.assertIn("Cole a chave lá e clique em Guardar.", guia)
        self.assertIn("A chave nunca passa pela conversa.", guia)
        self.assertNotIn("sk-proj-", guia)

    def test_avisos_de_wsl_e_virtualizacao_no_windows(self):
        casos = {
            "WSL is not installed": "2) Rode: wsl --install",
            "There was a problem with WSL": "2) Rode: wsl --install",
            "Virtualization support not detected": "'Intel VT-x' / 'AMD-V' / 'SVM Mode'",
            "Docker daemon is not running": "rode 'wsl --install' no",
        }
        for erro, instrucao in casos.items():
            with self.subTest(erro=erro):
                saida = StringIO()
                with patch.object(prerequisitos, "checar_pasta", return_value=[]), \
                        patch.object(prerequisitos, "estamos_dentro_da_pasta", return_value=True), \
                        patch.object(prerequisitos, "checar_programa", return_value=("ok", "")), \
                        patch.object(prerequisitos, "docker_esta_rodando", return_value=(False, erro)), \
                        redirect_stdout(saida), self.assertRaises(SystemExit) as encerramento:
                    prerequisitos.main()
                self.assertEqual(encerramento.exception.code, 1)
                self.assertIn(instrucao, saida.getvalue())

    def test_linux_nao_precisa_do_docker_desktop(self):
        for conteudo in (ler("README.md"), ler("docs/prerequisitos.md"), texto_do_guia()):
            self.assertRegex(conteudo, r"(?i)não precisa instalar o Docker Desktop")


if __name__ == "__main__":
    unittest.main()
