"""A chave chega pela página local e não aparece na saída. Nada sai de 127.0.0.1."""
import contextlib
import http.client
import io
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlencode, urlsplit

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "setup"))
import chave_segura as cs  # noqa: E402

CHAVE = "sk-teste_" + "aB3.~+/=-" * 5


def pedir(url, metodo="GET", corpo=None, host=None, caminho=None):
    u = urlsplit(url)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=5)
    h = {"Content-Type": "application/x-www-form-urlencoded"} if corpo else {}
    if host:
        h["Host"] = host
    c.request(metodo, caminho or u.path, corpo, h)
    r = c.getresponse()
    texto = r.read().decode("utf-8")
    c.close()
    return r.status, texto


def rodar(aluno, espera=5):
    """Roda pedir_chave com um 'navegador' de mentira; devolve (chave, saída, erros)."""
    erros, fios = [], []

    def abrir(url):
        def agir():
            try:
                aluno(url)
            except Exception as e:  # noqa: BLE001
                erros.append(e)
        fios.append(threading.Thread(target=agir))
        fios[0].start()

    saida = io.StringIO()
    with mock.patch.object(cs, "_sem_navegador", return_value=False), \
            contextlib.redirect_stdout(saida), contextlib.redirect_stderr(saida):
        chave = cs.pedir_chave("Título <b>", "Cole aqui", espera=espera, abrir=abrir)
    for f in fios:
        f.join(5)
    return chave, saida.getvalue(), erros


class ChaveSeguraTest(unittest.TestCase):
    def test_caminho_feliz_sem_vazar(self):
        def aluno(url):
            self.assertEqual(urlsplit(url).hostname, "127.0.0.1")
            st, pagina = pedir(url)
            self.assertEqual(st, 200)
            self.assertIn('type="password"', pagina)
            self.assertIn("&lt;b&gt;", pagina)
            st, fim = pedir(url, "POST", urlencode({"chave": f"  {CHAVE}\n"}))
            self.assertIn("Chave recebida", fim)
            self.assertNotIn(CHAVE, fim)
        chave, saida, erros = rodar(aluno)
        self.assertEqual(erros, [])
        self.assertEqual(chave, CHAVE)
        self.assertNotIn(CHAVE, saida)

    def test_errada_volta_ao_formulario_e_depois_aceita(self):
        def aluno(url):
            for ruim in ("", "curta", CHAVE + " $(rm)", CHAVE + "\nX=1"):
                _, p = pedir(url, "POST", urlencode({"chave": ruim, "x": "1"}))
                self.assertIn("não parece uma chave completa", p)
            pedir(url, "POST", urlencode({"chave": CHAVE}))
        chave, _, erros = rodar(aluno)
        self.assertEqual((chave, erros), (CHAVE, []))

    def test_outro_endereco_ou_host_nao_grava(self):
        def aluno(url):
            corpo = urlencode({"chave": CHAVE})
            self.assertEqual(pedir(url, "POST", corpo, caminho="/")[0], 404)
            self.assertEqual(pedir(url, "POST", corpo, host="site-ruim.com")[0], 404)
            self.assertEqual(pedir(url, host="site-ruim.com")[0], 404)
        chave, _, erros = rodar(aluno, espera=1)
        self.assertEqual((chave, erros), (None, []))

    def test_formatos_dos_provedores(self):
        for boa in ("sk-proj-" + "a-B_9" * 8, "sk-ant-api03-" + "a-B_9" * 8, "AQ." + "a-B_9" * 8,
                    "AIzaSy" + "a-B_9" * 6, "EAAG" + "aB9" * 20):
            self.assertTrue(cs.formato_ok(boa), boa)

    def test_tempo_esgotado(self):
        chave, saida, _ = rodar(lambda url: None, espera=0.2)
        self.assertIsNone(chave)
        self.assertIn("tempo acabou", saida)

    def test_sem_navegador_orienta_a_ia_sobre_entrada_privada(self):
        saida = io.StringIO()
        with mock.patch.object(cs, "_sem_navegador", return_value=True), contextlib.redirect_stdout(saida):
            self.assertIsNone(cs.pedir_chave("T", "I"))
        mensagem = saida.getvalue()
        self.assertIn("IA: consulte a Etapa 4", mensagem)
        self.assertIn("--terminal somente com entrada privada", mensagem)
        self.assertIn("fora da conversa e dos logs", mensagem)

    def test_area_restrita_bloqueia(self):
        saida = io.StringIO()
        with mock.patch.object(cs, "_sem_navegador", return_value=False), \
                mock.patch.object(cs, "ThreadingHTTPServer", side_effect=PermissionError), \
                contextlib.redirect_stdout(saida):
            self.assertIsNone(cs.pedir_chave("T", "I"))
        self.assertIn("área restrita", saida.getvalue())

    def test_terminal(self):
        saida = io.StringIO()
        with mock.patch("getpass.getpass", side_effect=[CHAVE, "curta", EOFError]), \
                contextlib.redirect_stdout(saida):
            self.assertEqual(cs.pedir_chave("T", "I", terminal=True), CHAVE)
            self.assertIsNone(cs.pedir_chave("T", "I", terminal=True))
            self.assertIsNone(cs.pedir_chave("T", "I", terminal=True))
        self.assertNotIn(CHAVE, saida.getvalue())


if __name__ == "__main__":
    unittest.main()
