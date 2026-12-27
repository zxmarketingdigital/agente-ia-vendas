#!/usr/bin/env python3
"""
watcher.py — Monitora WhatsApp via Evolution API e ativa agente de vendas

Poll a cada 3s na Evolution API local buscando mensagens novas.
Filtra grupos, mensagens próprias e formato LID.
Chama agent.handle_message() e envia resposta via Evolution API.
Áudio do lead: se a transcrição estiver ligada (audio_template.py), vira texto
antes de chegar no agente; desligada, o áudio é ignorado.

Execução:
  python3 watcher.py                    ← roda indefinidamente
  launchctl load ~/Library/LaunchAgents/com.meuagente.watcher.plist  ← auto-start macOS
"""

import json
import os
import time
import logging
import sys
import traceback
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path.home() / "meu-agente" / "watcher.log")
    ]
)
logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).parent))
from agent import handle_message, is_trigger, init_db, has_active_session
import audio_template

try:  # módulo opcional (setup/google_agenda.py). Sem ele, nada muda.
    import google_agenda_template as google_agenda
    google_agenda.COMPLETO  # última linha do módulo: arquivo cortado não chega nela
except Exception as e:  # módulo estragado nunca derruba o agente
    google_agenda = None
    if getattr(e, "name", None) != "google_agenda_template":
        logging.getLogger(__name__).error(f"📆 Google Agenda não carregou, seguindo só com a planilha: {e}")

# ── Configuração (preenchida pelo setup) ──────────────────────────────────────
EVOLUTION_URL = "http://localhost:8080"
EVOLUTION_API_KEY = "{{EVOLUTION_API_KEY}}"
INSTANCE_NAME = "meu-agente"
POLL_INTERVAL = 3  # segundos

def _env_int(nome: str, padrao: int) -> int:
    try:
        v = int(os.environ.get(nome, "") or padrao)
    except ValueError:
        return padrao
    return v if v > 0 else padrao


# Áudios transcritos por ciclo: cada transcrição pode levar até o timeout do provedor,
# e o loop é único. O que passar do limite fica para o próximo ciclo (não é descartado).
MAX_AUDIOS_POR_CICLO = _env_int("AGENTE_MAX_AUDIOS_POR_CICLO", 2)

MSG_AUDIO_FALHOU = "Não consegui ouvir seu áudio agora 😕 Pode me mandar por escrito?"

STATE_FILE = Path.home() / "meu-agente" / "watcher_state.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)


# ── Evolution API ─────────────────────────────────────────────────────────────

def evolution_request(endpoint: str, method: str = "GET", data: dict = None) -> dict:
    url = f"{EVOLUTION_URL}{endpoint}"
    headers = {
        "apikey": EVOLUTION_API_KEY,
        "Content-Type": "application/json"
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data else None,
        headers=headers,
        method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except Exception as e:
        logger.error(f"Evolution API erro: {e}")
        return {}


def fetch_messages(count: int = 20) -> list:
    """Busca últimas mensagens da instância."""
    result = evolution_request(
        f"/chat/findMessages/{INSTANCE_NAME}",
        method="POST",
        data={"count": count}
    )
    # Evolution API v2: {"messages": {"records": [...], "total": N}}
    if isinstance(result, list):
        return result
    if isinstance(result, dict) and "messages" in result:
        messages_data = result["messages"]
        if isinstance(messages_data, dict):
            return messages_data.get("records", [])
        if isinstance(messages_data, list):
            return messages_data
    return []


def send_whatsapp(phone: str, message: str) -> bool:
    """Envia mensagem via Evolution API."""
    result = evolution_request(
        f"/message/sendText/{INSTANCE_NAME}",
        method="POST",
        data={"number": phone, "text": message}
    )
    success = bool(result.get("key") or result.get("id"))
    if success:
        logger.info(f"📤 Enviado para {phone}")
    else:
        logger.error(f"❌ Falha ao enviar para {phone}: {result}")
    return success


# ── Extração de mensagens ─────────────────────────────────────────────────────

def extract_message_data(msg) -> dict:
    """Extrai phone, nome e texto de uma mensagem da Evolution API."""
    if not isinstance(msg, dict):
        return {}

    key = msg.get("key", {})
    if not isinstance(key, dict):
        return {}

    # Ignorar mensagens enviadas por nós
    if key.get("fromMe", False):
        return {}

    remote_jid = key.get("remoteJid", "")

    # Ignorar grupos
    if "@g.us" in remote_jid:
        return {}

    # LID format (novo endereçamento WhatsApp): usar remoteJidAlt com número real
    if key.get("addressingMode") == "lid" and key.get("remoteJidAlt"):
        phone = key["remoteJidAlt"].replace("@s.whatsapp.net", "")
    else:
        phone = remote_jid.replace("@s.whatsapp.net", "").replace("@lid", "")

    push_name = msg.get("pushName", "Lead")

    # Extrair texto de diferentes formatos de mensagem
    message_content = msg.get("message", {})
    if not isinstance(message_content, dict):
        return {}

    text = (
        message_content.get("conversation") or
        (message_content.get("extendedTextMessage") or {}).get("text") or
        ""
    )

    audio = message_content.get("audioMessage")

    return {
        "id": key.get("id", ""),
        "phone": phone,
        "name": push_name,
        "text": text.strip(),
        "is_audio": isinstance(audio, dict),
        "audio_mimetype": (audio or {}).get("mimetype", "") if isinstance(audio, dict) else "",
    }


def transcribe_message_audio(msg_data: dict) -> str:
    """Baixa o áudio da Evolution API e transcreve. Retorna "" se falhar."""
    try:
        return audio_template.transcribe_from_evolution(evolution_request, INSTANCE_NAME, msg_data)
    except Exception as e:  # nunca derruba o ciclo nem deixa o lead sem a mensagem de fallback
        logger.warning(f"🎤 Áudio não transcrito ({type(e).__name__}): {e}")
        return ""


# ── State ─────────────────────────────────────────────────────────────────────

def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"seen_ids": [], "last_run": None}


def save_state(state: dict):
    state["last_run"] = datetime.now().isoformat()
    # Manter apenas os últimos 500 IDs para não crescer indefinidamente
    if len(state["seen_ids"]) > 500:
        state["seen_ids"] = state["seen_ids"][-500:]
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    os.replace(tmp, STATE_FILE)  # troca atômica: queda no meio da gravação não corrompe o estado


# ── Loop principal ────────────────────────────────────────────────────────────

def watch():
    logger.info("🔍 Watcher iniciado")
    init_db()  # cria as tabelas do histórico se ainda não existem (idempotente)
    state = load_state()

    while True:
        audios_no_ciclo = 0
        try:
            messages = fetch_messages(count=20)

            for msg in messages:
                msg_data = extract_message_data(msg)
                if not msg_data or not msg_data.get("phone"):
                    continue
                quer_audio = msg_data.get("is_audio") and audio_template.is_enabled()
                if not msg_data.get("text") and not quer_audio:
                    continue

                msg_id = msg_data["id"]
                if msg_id in state["seen_ids"]:
                    continue

                if not msg_data.get("text"):  # áudio: respeita o limite do ciclo, sem marcar como visto
                    if audios_no_ciclo >= MAX_AUDIOS_POR_CICLO:
                        continue
                    audios_no_ciclo += 1

                state["seen_ids"].append(msg_id)
                save_state(state)  # já gravado: um reinício não reprocessa nem duplica a resposta
                phone = msg_data["phone"]
                name = msg_data["name"]
                text = msg_data["text"]

                if not text:  # áudio com transcrição ligada
                    text = transcribe_message_audio(msg_data)
                    if not text:
                        if has_active_session(phone):
                            send_whatsapp(phone, MSG_AUDIO_FALHOU)
                        continue
                    logger.info("🎤 Áudio transcrito")

                logger.info(f"📩 {name} ({phone}): {text[:60]}")

                try:
                    response = handle_message(phone, name, text)
                    if response:
                        send_whatsapp(phone, response)
                    else:
                        logger.debug("⏭️  Não é trigger — ignorado")
                except Exception as e:
                    logger.error(f"Erro ao processar mensagem: {e}\n{traceback.format_exc()}")

            if google_agenda and google_agenda.ativo():
                google_agenda.despachar_avisos(send_whatsapp)

            save_state(state)
            time.sleep(POLL_INTERVAL)

        except KeyboardInterrupt:
            logger.info("⏹️  Watcher encerrado")
            break
        except Exception as e:
            logger.error(f"Erro no loop: {e}\n{traceback.format_exc()}")
            time.sleep(5)


if __name__ == "__main__":
    watch()
