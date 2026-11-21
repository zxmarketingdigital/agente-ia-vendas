import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

helpers.importar_shared()
import agent_core_template as core  # noqa: E402
import sessions_template as sess  # noqa: E402


class SystemPromptTest(unittest.TestCase):
    AGORA = datetime(2026, 11, 21, 16, 30)  # sábado

    def test_prompt_com_agenda_recebe_data_e_dia_da_semana(self):
        with mock.patch.object(core, "SYSTEM_PROMPT", "Agende. [[AGENDAR: a | b | c | d]]"):
            p = core.system_prompt(self.AGORA)
        self.assertIn("21/11/2026 16:30", p)
        self.assertIn("sábado", p)

    def test_prompt_sem_agenda_nao_muda(self):
        with mock.patch.object(core, "SYSTEM_PROMPT", "Prompt BANT."):
            self.assertEqual(core.system_prompt(self.AGORA), "Prompt BANT.")


class CheckoutTest(unittest.TestCase):
    def test_link_vazio_ou_placeholder_desliga_o_checkout_automatico(self):
        for valor, esperado in (("", False), ("  ", False), ("{{CHECKOUT_LINK}}", False),
                                ("https://pay.exemplo.com/x", True)):
            with mock.patch.object(core, "CHECKOUT_LINK", valor):
                self.assertEqual(core.checkout_enabled(), esperado, valor)


class LeadTest(unittest.TestCase):
    def test_create_lead_e_sessao_funcionam_em_banco_novo(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(sess, "DB_PATH", str(Path(d) / "dados.sqlite")):
                sess.init_db()
                lead_id = sess.create_lead("5585999990000", name="Maria")
                self.assertEqual(lead_id, "whatsapp_5585999990000")
                sess.create_lead("5585999990000", name="Maria S.")  # atualiza, não quebra
                sess.save_session(lead_id, [{"role": "user", "content": "oi"}])
                self.assertEqual(sess.load_session(lead_id)[0]["content"], "oi")
                self.assertEqual(sess.get_stats()["total_leads"], 1)


if __name__ == "__main__":
    unittest.main()
