import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import REPO, SETUP

sys.path.insert(0, str(SETUP))
import nichos  # noqa: E402

NICHOS_DIR = REPO / "templates" / "nichos"
VALORES_CLINICA = {
    "NOME_NEGOCIO": "Clínica Sorriso",
    "PROCEDIMENTOS": "Limpeza (R$ 150), Clareamento (R$ 600)",
    "HORARIO_ATENDIMENTO": "Seg a sex, 8h às 18h",
    "ENDERECO": "Rua das Flores, 10",
}


class CatalogoTest(unittest.TestCase):
    def test_pelo_menos_cinco_nichos_com_clinica_e_delivery(self):
        ids = {n["id"] for n in nichos.listar()}
        self.assertTrue({"clinica", "delivery"} <= ids)
        self.assertGreaterEqual(len(ids), 5)
        self.assertLessEqual(len(ids), 6)

    def test_clinica_tem_agenda(self):
        self.assertTrue(nichos.obter("clinica")["agenda"])

    def test_todo_prompt_so_usa_campos_do_catalogo(self):
        blocos = set(nichos.BLOCOS)
        for n in nichos.listar():
            campos = {c["chave"] for c in n["campos"]}
            texto = (NICHOS_DIR / n["arquivo"]).read_text(encoding="utf-8")
            for bloco in blocos:
                if "{{%s}}" % bloco in texto:
                    texto = texto.replace("{{%s}}" % bloco, (NICHOS_DIR / nichos.BLOCOS[bloco]).read_text(encoding="utf-8"))
            usados = set(nichos.PLACEHOLDER.findall(texto))
            self.assertLessEqual(usados, campos, f"{n['id']} usa campo fora do catálogo: {usados - campos}")
            self.assertLessEqual(campos, usados, f"{n['id']} tem campo que o prompt não usa: {campos - usados}")

    def test_agenda_so_nos_nichos_marcados(self):
        for n in nichos.listar():
            texto = nichos.render_prompt(n["id"], {c["chave"]: "x" for c in n["campos"]})
            self.assertEqual("[[AGENDAR:" in texto, bool(n["agenda"]), n["id"])

    def test_texto_ao_lead_nao_exclui_plataforma(self):
        for arq in NICHOS_DIR.glob("*.md"):
            t = arq.read_text(encoding="utf-8").lower()
            self.assertNotIn("seu mac", t)


class RenderTest(unittest.TestCase):
    def test_gera_prompt_clinica_com_fluxo_de_agendamento(self):
        p = nichos.render_prompt("clinica", VALORES_CLINICA)
        self.assertIn("Clínica Sorriso", p)
        self.assertIn("Limpeza (R$ 150)", p)
        self.assertIn("[[AGENDAR: nome | procedimento | DD/MM/AAAA | HH:MM]]", p)
        self.assertNotIn("{{", p)
        # campo opcional cai no padrão honesto
        self.assertIn("confirmar com a equipe", p)

    def test_campo_obrigatorio_faltando(self):
        with self.assertRaises(nichos.NichoErro) as cm:
            nichos.render_prompt("clinica", {"NOME_NEGOCIO": "X"})
        self.assertIn("PROCEDIMENTOS", str(cm.exception))

    def test_campo_desconhecido_e_nicho_inexistente(self):
        with self.assertRaises(nichos.NichoErro):
            nichos.render_prompt("clinica", {**VALORES_CLINICA, "TYPO": "1"})
        with self.assertRaises(nichos.NichoErro):
            nichos.render_prompt("padaria", {})

    def test_valor_com_chaves_nao_e_reexpandido(self):
        p = nichos.render_prompt("clinica", {**VALORES_CLINICA, "ENDERECO": "{{NOME_NEGOCIO}}"})
        self.assertIn("Endereço: {{NOME_NEGOCIO}}", p)

    def test_escape_para_string_python(self):
        s = nichos.escapar_para_python('a\\b """ c')
        ns = {}
        exec('x = """' + s + '"""', ns)
        self.assertEqual(ns["x"], 'a\\b """ c')

    def test_escape_com_aspas_no_fim_e_triplas_no_fim(self):
        for original in ('termina com aspas "', 'termina com triplas """', 'barra e aspas \\"', '"'):
            ns = {}
            exec('x = """' + nichos.escapar_para_python(original) + '"""', ns)
            self.assertEqual(ns["x"], original)

    def test_valor_numerico_no_json_de_campos_nao_quebra(self):
        v = {**VALORES_CLINICA, "NOME_NEGOCIO": 123}
        self.assertIn("123", nichos.render_prompt("clinica", v))

    def test_cli_gerar_grava_arquivo_pronto_para_o_template(self):
        with tempfile.TemporaryDirectory() as d:
            saida = Path(d) / "sub" / "system_prompt.txt"
            args = ["gerar", "clinica", "--saida", str(saida)]
            for k, v in VALORES_CLINICA.items():
                args += ["--campo", f"{k}={v}"]
            self.assertEqual(nichos.main(args), 0)
            ns = {}
            exec('x = """' + saida.read_text(encoding="utf-8") + '"""', ns)
            self.assertIn("Clínica Sorriso", ns["x"])

    def test_cli_erro_devolve_codigo_1(self):
        self.assertEqual(nichos.main(["gerar", "clinica"]), 1)
        self.assertEqual(nichos.main(["campos", "padaria"]), 1)

    def test_cli_listar_e_campos(self):
        self.assertEqual(nichos.main(["listar"]), 0)
        self.assertEqual(nichos.main(["campos", "delivery"]), 0)


if __name__ == "__main__":
    unittest.main()
