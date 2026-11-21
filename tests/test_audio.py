import base64
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

helpers.importar_shared()
import agent_core_template as core  # noqa: E402
import audio_template as au  # noqa: E402

OGG = b"OggS-fake-audio"


class HabilitarTest(unittest.TestCase):
    def test_placeholder_nao_preenchido_e_desligado(self):
        with mock.patch.object(core, "AI_PROVIDER", "openai"):
            self.assertFalse(au.is_enabled())  # "{{AUDIO_TRANSCRIPTION}}"

    def test_ligado_so_com_provedor_que_transcreve(self):
        with mock.patch.object(au, "AUDIO_TRANSCRIPTION", "on"):
            for prov, esperado in (("openai", True), ("gemini", True), ("anthropic", False)):
                with mock.patch.object(core, "AI_PROVIDER", prov):
                    self.assertEqual(au.is_enabled(), esperado, prov)

    def test_anthropic_levanta_erro_claro(self):
        with mock.patch.object(core, "AI_PROVIDER", "anthropic"):
            with self.assertRaises(au.TranscricaoErro) as cm:
                au.transcribe_audio(OGG)
            self.assertIn("OpenAI ou Gemini", str(cm.exception))


class OpenAITest(unittest.TestCase):
    def test_envia_multipart_com_modelo_chave_e_audio(self):
        capturado = {}

        def fake(url, headers, body, timeout):
            capturado.update(url=url, headers=headers, body=body, timeout=timeout)
            return {"text": "  quero marcar uma consulta  "}

        with mock.patch.object(core, "AI_PROVIDER", "openai"), \
             mock.patch.object(core, "AI_API_KEY", "sk-teste"), \
             mock.patch.object(au, "_http_post", fake):
            texto = au.transcribe_audio(OGG, "audio/ogg; codecs=opus")
        self.assertEqual(texto, "quero marcar uma consulta")
        self.assertEqual(capturado["url"], "https://api.openai.com/v1/audio/transcriptions")
        self.assertEqual(capturado["headers"]["Authorization"], "Bearer sk-teste")
        self.assertTrue(capturado["headers"]["Content-Type"].startswith("multipart/form-data; boundary="))
        self.assertIn(b'name="model"\r\n\r\nwhisper-1', capturado["body"])
        self.assertIn(b'filename="audio.ogg"', capturado["body"])
        self.assertIn(OGG, capturado["body"])
        self.assertEqual(capturado["timeout"], au.TRANSCRIBE_TIMEOUT)


class GeminiTest(unittest.TestCase):
    def test_envia_audio_inline_com_o_modelo_do_agente(self):
        capturado = {}

        def fake(url, headers, body, timeout):
            import json
            capturado.update(url=url, headers=headers, body=json.loads(body))
            return {"candidates": [{"content": {"parts": [{"text": "olá, bom dia"}]}}]}

        with mock.patch.object(core, "AI_PROVIDER", "gemini"), \
             mock.patch.object(core, "AI_MODEL", "gemini-2.5-flash"), \
             mock.patch.object(core, "AI_API_KEY", "AQ.chave-teste"), \
             mock.patch.object(au, "_http_post", fake):
            texto = au.transcribe_audio(OGG, "audio/ogg; codecs=opus")
        self.assertEqual(texto, "olá, bom dia")
        self.assertTrue(capturado["url"].endswith("/models/gemini-2.5-flash:generateContent"))
        self.assertNotIn("chave-teste", capturado["url"])  # chave no header, não na URL
        self.assertEqual(capturado["headers"]["x-goog-api-key"], "AQ.chave-teste")
        inline = capturado["body"]["contents"][0]["parts"][1]["inline_data"]
        self.assertEqual(inline["mime_type"], "audio/ogg")
        self.assertEqual(base64.b64decode(inline["data"]), OGG)


class FalhasTest(unittest.TestCase):
    def _openai(self, retorno=None, erro=None):
        def fake(*a, **k):
            if erro:
                raise erro
            return retorno
        return mock.patch.object(au, "_http_post", fake)

    def setUp(self):
        for p in (mock.patch.object(core, "AI_PROVIDER", "openai"),):
            p.start()
            self.addCleanup(p.stop)

    def test_rede_e_http_viram_transcricao_erro(self):
        with self._openai(erro=urllib.error.URLError("sem rede")):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(OGG)
        with self._openai(erro=TimeoutError()):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(OGG)

    def test_http_incompleto_vira_transcricao_erro(self):
        import http.client
        with mock.patch.object(core, "AI_PROVIDER", "openai"), \
             mock.patch.object(au, "_http_post", side_effect=http.client.IncompleteRead(b"x")):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(b"abc", "audio/ogg")

    def test_sem_fala_e_audio_vazio_ou_grande(self):
        with self._openai(retorno={"text": ""}):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(OGG)
        with self._openai(retorno={"text": "[inaudível]"}):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(OGG)
        with self.assertRaises(au.TranscricaoErro):
            au.transcribe_audio(b"")
        with mock.patch.object(au, "MAX_AUDIO_BYTES", 4):
            with self.assertRaises(au.TranscricaoErro):
                au.transcribe_audio(OGG)

    def test_timeout_invalido_cai_no_padrao(self):
        with mock.patch.dict("os.environ", {"X_T": "abc"}):
            self.assertEqual(au._env_int("X_T", 60), 60)
        with mock.patch.dict("os.environ", {"X_T": "0"}):
            self.assertEqual(au._env_int("X_T", 60), 60)
        with mock.patch.dict("os.environ", {"X_T": "90"}):
            self.assertEqual(au._env_int("X_T", 60), 90)


class EvolutionTest(unittest.TestCase):
    def test_baixa_pelo_endpoint_da_evolution_e_transcreve(self):
        chamadas = []

        def request_fn(endpoint, method="GET", data=None):
            chamadas.append((endpoint, method, data))
            return {"base64": "data:audio/ogg;base64," + base64.b64encode(OGG).decode(), "mimetype": "audio/ogg"}

        with mock.patch.object(core, "AI_PROVIDER", "openai"), \
             mock.patch.object(au, "_http_post", lambda *a, **k: {"text": "oi"}):
            texto = au.transcribe_from_evolution(request_fn, "meu-agente", {"id": "ABC123"})
        self.assertEqual(texto, "oi")
        self.assertEqual(chamadas[0][0], "/chat/getBase64FromMediaMessage/meu-agente")
        self.assertEqual(chamadas[0][2]["message"]["key"]["id"], "ABC123")

    def test_resposta_sem_midia_devolve_vazio(self):
        with mock.patch.object(core, "AI_PROVIDER", "openai"):
            self.assertEqual(au.transcribe_from_evolution(lambda *a, **k: {}, "i", {"id": "1"}), "")


    def test_falha_inesperada_da_evolution_devolve_vazio_sem_estourar(self):
        def quebra(*a, **k):
            raise RuntimeError("evolution fora do ar")

        with mock.patch.object(core, "AI_PROVIDER", "openai"):
            self.assertEqual(au.transcribe_from_evolution(quebra, "i", {"id": "1"}), "")


if __name__ == "__main__":
    unittest.main()