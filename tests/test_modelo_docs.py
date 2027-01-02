"""C4: os modelos citados na documentação são os que o agente de fato usa."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

REPO = helpers.REPO
DOCS = ["README.md", "SETUP.md", "docs/prerequisitos.md", "docs/guia.html"]


def ler(rel):
    return (REPO / rel).read_text(encoding="utf-8")


class ModeloDocsTest(unittest.TestCase):
    def test_codex_usa_modelo_e_esforco_no_aplicativo(self):
        for rel in ("README.md", "docs/prerequisitos.md", "docs/guia.html"):
            with self.subTest(documento=rel):
                self.assertRegex(ler(rel), r"GPT-6-Sol.{0,40}esforço.{0,20}alto")
        for rel in DOCS:
            self.assertNotRegex(ler(rel), r"(?i)-m\s+gpt|model_reasoning_effort", rel)

    def test_modelo_do_agente_confere_com_test_api(self):
        test_api = ler("setup/test_api.py")
        for modelo in ("gpt-5.4-mini", "gemini-2.5-flash", "claude-opus-4-6"):
            self.assertIn(modelo, test_api)
            self.assertIn(modelo, ler("SETUP.md"))
            self.assertIn(modelo, ler("README.md"))
            self.assertIn(modelo, ler("docs/guia.html"))

    def test_chave_aq_do_gemini_nao_contradiz_o_setup(self):
        # SETUP.md diz que a chave AQ. é válida; o guia não pode dizer o contrário
        self.assertIn("AQ.", ler("SETUP.md"))
        self.assertNotRegex(ler("docs/guia.html"), r"AQ\.</code>, que não funciona")

    def test_docs_do_aluno_nao_dizem_seu_mac(self):
        for rel in DOCS + ["docs/nichos-agenda-audio.md"]:
            self.assertIsNone(re.search(r"seu mac\b", ler(rel), re.I), rel)


if __name__ == "__main__":
    unittest.main()
