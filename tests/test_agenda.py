import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

helpers.importar_shared()
import agenda_template as ag  # noqa: E402

OK = {"nome": "Maria Souza", "procedimento": "Limpeza de pele", "data": "25/11/2026", "horario": "14:30"}


class ExtrairTest(unittest.TestCase):
    def test_remove_marcador_e_devolve_dados(self):
        texto = "Agendado, Maria! Te espero dia 25.\n[[AGENDAR: Maria Souza | Limpeza de pele | 25/11/2026 | 14:30]]"
        limpo, dados = ag.extract_agendamento(texto)
        self.assertEqual(limpo, "Agendado, Maria! Te espero dia 25.")
        self.assertEqual(dados, OK)

    def test_sem_marcador(self):
        self.assertEqual(ag.extract_agendamento("Oi!"), ("Oi!", None))
        self.assertEqual(ag.extract_agendamento(""), ("", None))

    def test_marcador_incompleto_some_do_texto_e_vai_para_revisao(self):
        limpo, dados = ag.extract_agendamento("Ok [[AGENDAR: Maria | Limpeza | 25/11/2026]]")
        self.assertNotIn("AGENDAR", limpo)
        self.assertEqual(dados["nome"], "Maria")
        self.assertEqual(dados["horario"], ag.FALTOU)
        _, dados = ag.extract_agendamento("Ok [[AGENDAR: Maria | | 25/11/2026 | 14:30]]")
        self.assertEqual(dados["procedimento"], ag.FALTOU)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(ag.registrar_agendamento("5585", dados, Path(d) / "a.csv"), "revisar")

    def test_marcador_com_colchete_so_ou_sem_fechar_nao_vaza_ao_cliente(self):
        limpo, dados = ag.extract_agendamento("Ok [[AGENDAR: Maria | Limpeza | 25/11/2026 | 14:30]")
        self.assertNotIn("AGENDAR", limpo)
        self.assertEqual(dados["horario"], "14:30")
        limpo, dados = ag.extract_agendamento("Ok\n[[AGENDAR: Maria | Limpeza | 25/11/2026 | 14:30")
        self.assertNotIn("AGENDAR", limpo)
        self.assertEqual(limpo, "Ok")

    def test_colchete_no_nome_e_quebra_de_linha_nao_vazam(self):
        limpo, dados = ag.extract_agendamento("Ok [[AGENDAR: Maria [VIP] | Limpeza | 10/12/2026 | 14:00]] até lá")
        self.assertEqual(dados["nome"], "Maria [VIP]")
        self.assertEqual(dados["horario"], "14:00")
        self.assertEqual(limpo, "Ok  até lá")
        limpo, dados = ag.extract_agendamento("Ok [[AGENDAR: Maria | Limpeza |\n10/12/2026 | 14:00]]")
        self.assertNotIn("10/12", limpo)
        self.assertEqual(dados["data"], "10/12/2026")

    def test_marcador_com_colchete_simples_ou_sem_dois_pontos(self):
        for txt in ("Ok [AGENDAR: Ana | Botox | 12/01/2026 | 10:00]",
                    "Ok [[AGENDAR Ana | Botox | 12/01/2026 | 10:00]]",
                    "Ok [AGENDAR Ana | Botox | 12/01/2026 | 10:00]"):
            limpo, dados = ag.extract_agendamento(txt)
            self.assertEqual(limpo, "Ok", txt)
            self.assertEqual(dados["nome"], "Ana", txt)
            self.assertEqual(dados["horario"], "10:00", txt)

    def test_marcador_com_barra_a_mais_junta_o_procedimento(self):
        _, dados = ag.extract_agendamento("[[AGENDAR: Ana | Limpeza | retorno | 25/11/2026 | 14:30]]")
        self.assertEqual(dados["procedimento"], "Limpeza | retorno")
        self.assertEqual(dados["data"], "25/11/2026")

    def test_so_o_primeiro_agendamento_valido_vale(self):
        t = "[[AGENDAR: A | x | 01/01/2027 | 10:00]] [[AGENDAR: B | y | 02/01/2027 | 11:00]]"
        limpo, dados = ag.extract_agendamento(t)
        self.assertEqual(dados["nome"], "A")
        self.assertEqual(limpo, "")


class RegistrarTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "agenda" / "agendamentos.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_cria_arquivo_com_cabecalho_e_linha(self):
        self.assertEqual(ag.registrar_agendamento("5585999990000", OK, self.path), "agendado")
        with open(self.path, newline="", encoding="utf-8-sig") as f:
            linhas = list(csv.DictReader(f))
        self.assertEqual(list(linhas[0].keys()), ag.COLUNAS)
        self.assertEqual(linhas[0]["nome"], "Maria Souza")
        self.assertEqual(linhas[0]["telefone"], "5585999990000")
        self.assertEqual(linhas[0]["status"], "agendado")

    def test_csv_do_excel_com_ponto_e_virgula_e_ansi_continua_funcionando(self):
        self.path.parent.mkdir(parents=True)
        cab = ";".join(ag.COLUNAS) + "\r\n"
        linha = "2026-11-20T10:00:00;5585;José;Limpeza;25/11/2026;14:30;agendado\r\n"
        self.path.write_bytes((cab + linha).encode("cp1252"))  # Excel em português, ANSI
        ze = {"nome": "José", "procedimento": "Limpeza", "data": "25/11/2026", "horario": "14:30"}
        self.assertEqual(ag.registrar_agendamento("5585", ze, self.path), "duplicado")
        self.assertEqual(ag.registrar_agendamento("5599", ze, self.path), "agendado")
        self.assertEqual(len(ag.listar_agendamentos(self.path)), 2)
        ultima = self.path.read_bytes().decode("cp1252").splitlines()[-1]
        self.assertEqual(ultima.count(";"), 6)  # manteve o separador e a codificação do arquivo
        self.assertIn("José", ultima)

    def test_dois_marcadores_malformados_do_mesmo_telefone_sao_gravados(self):
        a = {"nome": "Ana", "procedimento": ag.FALTOU, "data": "25/11/2026", "horario": "14:30"}
        b = {"nome": "Bia", "procedimento": "Peeling", "data": ag.FALTOU, "horario": ag.FALTOU}
        self.assertEqual(ag.registrar_agendamento("5585", a, self.path), "revisar")
        self.assertEqual(ag.registrar_agendamento("5585", b, self.path), "revisar")
        self.assertEqual(len(ag.listar_agendamentos(self.path)), 2)

    def test_versao_completa_entra_mesmo_com_parcial_revisar_do_mesmo_horario(self):
        parcial = {**OK, "procedimento": ag.FALTOU}
        self.assertEqual(ag.registrar_agendamento("5585", parcial, self.path), "revisar")
        self.assertEqual(ag.registrar_agendamento("5585", OK, self.path), "agendado")
        self.assertEqual(ag.registrar_agendamento("5585", OK, self.path), "duplicado")

    def test_segundo_agendamento_nao_repete_cabecalho(self):
        ag.registrar_agendamento("5585999990000", OK, self.path)
        ag.registrar_agendamento("5585999990000", {**OK, "horario": "15:30"}, self.path)
        self.assertEqual(len(ag.listar_agendamentos(self.path)), 2)
        self.assertEqual(self.path.read_text(encoding="utf-8-sig").count("registrado_em"), 1)

    def test_mesmo_telefone_data_horario_nao_duplica(self):
        ag.registrar_agendamento("5585999990000", OK, self.path)
        self.assertEqual(ag.registrar_agendamento("5585999990000", OK, self.path), "duplicado")
        self.assertEqual(len(ag.listar_agendamentos(self.path)), 1)

    def test_data_fora_do_formato_vira_revisar(self):
        st = ag.registrar_agendamento("1", {**OK, "data": "terça que vem"}, self.path)
        self.assertEqual(st, "revisar")
        st = ag.registrar_agendamento("2", {**OK, "data": "31/02/2026"}, self.path)
        self.assertEqual(st, "revisar")

    def test_formula_de_planilha_e_neutralizada(self):
        ag.registrar_agendamento("1", {**OK, "nome": '=HYPERLINK("http://x")'}, self.path)
        self.assertTrue(ag.listar_agendamentos(self.path)[0]["nome"].startswith("'="))

    def test_caminho_configuravel_por_ambiente_e_padrao_na_home(self):
        with mock.patch.dict(os.environ, {"AGENDA_PATH": str(self.path)}):
            ag.registrar_agendamento("1", OK)
            self.assertTrue(self.path.exists())
        with mock.patch.dict(os.environ, {"AGENDA_PATH": "", "HOME": self.tmp.name, "USERPROFILE": self.tmp.name}):
            self.assertEqual(ag.agenda_path(), Path(self.tmp.name) / "meu-agente" / "agendamentos.csv")


if __name__ == "__main__":
    unittest.main()
