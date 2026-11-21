"""
Fluxo ponta a ponta: o watcher e o agente instalados como o setup instala
(tudo em ~/meu-agente, placeholders preenchidos), rodando em subprocesso com
HOME temporário. Evolution API, IA e transcrição são substituídas por stubs:
nenhuma chamada real de rede.
"""
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

DRIVER = textwrap.dedent('''
    import base64, json, os, sys, urllib.error
    sys.path.insert(0, os.getcwd())
    cen = json.loads(os.environ["CENARIO"])
    import watcher, agent, audio_template

    enviados, chamadas_evolution = [], []

    def msg(i, **conteudo):
        return {"key": {"id": i, "remoteJid": "5585999990000@s.whatsapp.net", "fromMe": False},
                "pushName": "Maria", "message": conteudo}

    mensagens = []
    for item in cen["mensagens"]:
        if item["tipo"] == "texto":
            mensagens.append(msg(item["id"], conversation=item["texto"]))
        else:
            mensagens.append(msg(item["id"], audioMessage={"mimetype": "audio/ogg; codecs=opus"}))

    lote = {"i": 0}
    def fetch(count=20):
        i = lote["i"]
        if cen.get("lote_unico"):  # tudo no mesmo ciclo do watcher
            lote["i"] = len(mensagens)
            return mensagens if i == 0 else None
        lote["i"] += 1
        return mensagens[i:i + 1] if i < len(mensagens) else None

    def evolution(endpoint, method="GET", data=None):
        chamadas_evolution.append(endpoint)
        return {"base64": base64.b64encode(b"fake-ogg").decode(), "mimetype": "audio/ogg"}

    def http_post(url, headers, body, timeout):
        if cen.get("transcricao_falha"):
            raise urllib.error.URLError("sem rede")
        return {"text": cen["transcricao"]}

    respostas = iter(cen["respostas_ia"])
    prompts = []
    def call_ai(messages, max_tokens=512):
        prompts.append(messages[-1]["content"])
        return next(respostas)

    class Fim(Exception):
        pass
    def dorme(_):
        if lote["i"] >= len(mensagens):
            raise KeyboardInterrupt

    watcher.fetch_messages = lambda count=20: fetch(count) or []
    watcher.evolution_request = evolution
    watcher.send_whatsapp = lambda phone, texto: enviados.append(texto) or True
    watcher.time.sleep = dorme
    audio_template._http_post = http_post
    agent.call_ai = call_ai
    watcher.watch()
    print("RESULTADO=" + json.dumps({"enviados": enviados, "evolution": chamadas_evolution, "prompts": prompts}))
''')

MARCADOR = "[[AGENDAR: Maria Souza | Limpeza de pele | 25/11/2026 | 14:30]]"


class FluxoWatcherTest(unittest.TestCase):
    def rodar(self, cenario, audio="on", provider="openai"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        agenda = home / "agenda.csv"
        pasta = helpers.instalar_layout(
            home / "meu-agente",
            {"AUDIO_TRANSCRIPTION": audio, "AI_PROVIDER": provider,
             "SYSTEM_PROMPT": "Fluxo teste. " + "[[AGENDAR: ...]]"},
        )
        import os
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home),
               "AGENDA_PATH": str(agenda), "CENARIO": json.dumps(cenario)}
        proc = subprocess.run([sys.executable, "-c", DRIVER], cwd=pasta, env=env,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        linha = [l for l in proc.stdout.splitlines() if l.startswith("RESULTADO=")]
        self.assertTrue(linha, proc.stdout + proc.stderr)
        return json.loads(linha[0][len("RESULTADO="):]), agenda

    def test_audio_ligado_vira_texto_e_agendamento_e_registrado(self):
        res, agenda = self.rodar({
            "mensagens": [{"tipo": "audio", "id": "A1"}],
            "transcricao": "Olá clínica, quero marcar limpeza de pele",
            "respostas_ia": [f"Agendado, Maria! Te espero.\n{MARCADOR}"],
        })
        self.assertEqual(res["prompts"], ["Olá clínica, quero marcar limpeza de pele"])
        self.assertEqual(res["enviados"], ["Agendado, Maria! Te espero."])  # marcador não vaza
        self.assertTrue(any("getBase64FromMediaMessage" in e for e in res["evolution"]))
        conteudo = agenda.read_text(encoding="utf-8-sig")
        self.assertIn("Maria Souza", conteudo)
        self.assertIn("25/11/2026", conteudo)
        self.assertIn("5585999990000", conteudo)

    def test_limite_de_audios_por_ciclo_adia_o_excedente(self):
        res, _ = self.rodar({
            "lote_unico": True,
            "mensagens": [{"tipo": "audio", "id": f"A{i}"} for i in range(5)],
            "transcricao": "Olá clínica, oi", "respostas_ia": ["r1", "r2"],
        })
        self.assertEqual(len(res["evolution"]), 2)  # padrão: 2 por ciclo; o resto espera o próximo
        self.assertEqual(len(res["enviados"]), 2)

    def test_audio_desligado_e_ignorado_como_antes(self):
        res, agenda = self.rodar({
            "mensagens": [{"tipo": "audio", "id": "A1"}],
            "transcricao": "Olá clínica", "respostas_ia": [],
        }, audio="off")
        self.assertEqual(res["enviados"], [])
        self.assertEqual(res["evolution"], [])  # nem tentou baixar o áudio
        self.assertFalse(agenda.exists())

    def test_anthropic_nao_transcreve_mesmo_ligado(self):
        res, _ = self.rodar({
            "mensagens": [{"tipo": "audio", "id": "A1"}],
            "transcricao": "Olá clínica", "respostas_ia": [],
        }, provider="anthropic")
        self.assertEqual(res["enviados"], [])
        self.assertEqual(res["evolution"], [])

    def test_audio_que_falha_no_meio_da_conversa_pede_texto(self):
        res, _ = self.rodar({
            "mensagens": [{"tipo": "texto", "id": "T1", "texto": "Olá clínica"},
                          {"tipo": "audio", "id": "A1"}],
            "transcricao_falha": True,
            "respostas_ia": ["Oi! Como posso ajudar?"],
        })
        self.assertEqual(len(res["enviados"]), 2)
        self.assertIn("Pode me mandar por escrito", res["enviados"][1])

    def test_audio_que_falha_sem_conversa_nao_responde(self):
        res, _ = self.rodar({
            "mensagens": [{"tipo": "audio", "id": "A1"}],
            "transcricao_falha": True, "respostas_ia": [],
        })
        self.assertEqual(res["enviados"], [])

    def test_conversa_continua_sem_repetir_a_frase_de_entrada(self):
        res, agenda = self.rodar({
            "mensagens": [
                {"tipo": "texto", "id": "T1", "texto": "Olá clínica"},
                {"tipo": "texto", "id": "T2", "texto": "Maria Souza, limpeza de pele, dia 25 às 14:30"},
                {"tipo": "texto", "id": "T3", "texto": "sim, pode confirmar"},
            ],
            "respostas_ia": ["Qual seu nome?", "Posso confirmar?", f"Confirmado!\n{MARCADOR}"],
        })
        self.assertEqual(res["enviados"], ["Qual seu nome?", "Posso confirmar?", "Confirmado!"])
        self.assertEqual(len(agenda.read_text(encoding="utf-8-sig").strip().splitlines()), 2)  # cabeçalho + 1

    def test_mensagem_sem_gatilho_e_sem_conversa_continua_ignorada(self):
        res, _ = self.rodar({
            "mensagens": [{"tipo": "texto", "id": "T1", "texto": "bom dia, vocês vendem pneu?"}],
            "respostas_ia": [],
        })
        self.assertEqual(res["enviados"], [])


if __name__ == "__main__":
    unittest.main()
