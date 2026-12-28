"""Etapa 4: a chave é guardada em arquivo local, e o agente lê de lá. Rede sempre simulada."""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: E402

sys.path.insert(0, str(helpers.SETUP))
import test_api as api  # noqa: E402

CHAVE = "AQ.chave-de-teste-1234567890"
ERRADA = "AQ.chave-errada-0987654321"


class ChaveIATest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name) / "meu-agente"
        p = mock.patch.object(api, "ARQUIVO", self.pasta / "chave-ia.env")
        p.start()
        self.addCleanup(p.stop)

    def rodar(self, *args, chave=CHAVE, resultado=(True, "IA funcionando!")):
        saida, codigo = io.StringIO(), 0
        with mock.patch.object(sys, "argv", ["test_api.py", *args]), \
                mock.patch.object(api.chave_segura, "pedir_chave", return_value=chave) as pedir, \
                mock.patch.object(api, "test_gemini", return_value=resultado) as testar, \
                mock.patch.object(api, "test_openai", return_value=resultado), \
                mock.patch.object(api, "test_anthropic", return_value=resultado), \
                contextlib.redirect_stdout(saida):
            try:
                api.main()
            except SystemExit as e:
                codigo = e.code
        return codigo, saida.getvalue(), pedir, testar

    def test_guarda_uma_vez_e_reaproveita(self):
        codigo, saida, pedir, testar = self.rodar("--provider", "gemini")
        self.assertEqual(codigo, 0)
        testar.assert_called_once_with(CHAVE)
        self.assertNotIn(CHAVE, saida)
        if os.name == "posix":
            self.assertEqual(api.ARQUIVO.stat().st_mode & 0o777, 0o600)
        _, _, pedir, testar = self.rodar("--provider", "gemini")
        pedir.assert_not_called()
        testar.assert_called_once_with(CHAVE)

    def test_nova_chave_e_troca_de_provedor_pedem_de_novo(self):
        self.rodar("--provider", "gemini")
        self.assertTrue(self.rodar("--provider", "gemini", "--nova-chave")[2].called)
        self.assertTrue(self.rodar("--provider", "openai")[2].called)
        self.assertIsNone(api.ler_chave("gemini"))

    def test_cancelar_nao_apaga_a_chave_guardada(self):
        self.rodar("--provider", "gemini")
        self.assertEqual(self.rodar("--provider", "gemini", "--nova-chave", chave=None)[0], 2)
        self.assertEqual(api.ler_chave("gemini"), CHAVE)

    def test_nova_chave_errada_mantem_a_que_funcionava(self):
        self.rodar("--provider", "gemini")
        antes = api.ARQUIVO.read_bytes()
        codigo, saida, _, testar = self.rodar("--provider", "gemini", "--nova-chave", chave=ERRADA,
                                              resultado=(False, f"url?key={ERRADA} 401"))
        self.assertEqual(codigo, 1)
        testar.assert_called_once_with(ERRADA)
        self.assertEqual(api.ARQUIVO.read_bytes(), antes)
        self.assertIn("A do Google Gemini, que já estava neste computador, continua valendo", saida)
        self.assertNotIn("Chave guardada", saida)
        self.assertNotIn(ERRADA, saida)

    def test_outro_provedor_que_falha_mantem_o_que_funcionava(self):
        self.rodar("--provider", "gemini")
        antes = api.ARQUIVO.read_bytes()
        for outro in ("openai", "anthropic"):
            codigo, saida, _, _ = self.rodar("--provider", outro, chave=ERRADA, resultado=(False, "401"))
            self.assertEqual(codigo, 1)
            self.assertEqual(api.ARQUIVO.read_bytes(), antes)
            self.assertIn("A do Google Gemini, que já estava neste computador, continua valendo", saida)
        self.assertEqual(api.ler_chave("gemini"), CHAVE)

    def test_nova_chave_certa_troca_so_depois_do_teste(self):
        self.rodar("--provider", "gemini", chave=ERRADA)
        guardada = []
        with mock.patch.object(api, "gravar_chave", side_effect=lambda *a: guardada.append(a)):
            _, _, _, testar = self.rodar("--provider", "gemini", "--nova-chave")
            testar.assert_called_once_with(CHAVE)
        self.assertEqual(guardada, [("gemini", CHAVE)])
        self.rodar("--provider", "gemini", "--nova-chave")
        self.assertEqual(api.ler_chave("gemini"), CHAVE)

    def test_primeira_chave_errada_nao_fica_guardada(self):
        codigo, saida, _, _ = self.rodar("--provider", "gemini", chave=ERRADA, resultado=(False, "401"))
        self.assertEqual(codigo, 1)
        self.assertFalse(api.ARQUIVO.exists())
        self.assertIn("não foi guardada", saida)
        self.assertNotIn("continua valendo", saida)

    def test_erro_do_provedor_nao_mostra_a_chave(self):
        codigo, saida, _, _ = self.rodar("--provider", "gemini", resultado=(False, f"url?key={CHAVE} 401"))
        self.assertEqual(codigo, 1)
        self.assertNotIn(CHAVE, saida)
        self.assertIn("--nova-chave", saida)

    def test_nao_aceita_chave_por_argumento(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.rodar("--provider", "gemini", "--key", CHAVE)[0], 2)
        self.assertNotIn("--key", (helpers.REPO / "SETUP.md").read_text(encoding="utf-8"))

    def test_agente_le_do_arquivo(self):
        helpers.instalar_layout(self.pasta)
        api.gravar_chave("gemini", CHAVE)
        alvo = self.pasta / "agent_core_template.py"
        self.assertNotIn(CHAVE, alvo.read_text(encoding="utf-8"))

        def carregar():
            spec = importlib.util.spec_from_file_location("core_instalado", alvo)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m.AI_API_KEY
        self.assertEqual(carregar(), CHAVE)
        api.ARQUIVO.unlink()
        self.assertEqual(carregar(), "")


if __name__ == "__main__":
    unittest.main()
