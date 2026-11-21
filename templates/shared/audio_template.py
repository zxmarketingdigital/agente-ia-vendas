"""
audio_template.py — Transcrição de áudio do WhatsApp (opcional, ativada no setup)

Quando ligada, o áudio que o lead manda é baixado da Evolution API, transcrito
pelo MESMO provedor de IA já configurado no agente e entra na conversa como
texto normal.

  OpenAI  -> /v1/audio/transcriptions (modelo whisper-1)
  Gemini  -> generateContent com o áudio embutido (usa o AI_MODEL do agente)
  Anthropic -> a API não transcreve áudio: o recurso fica indisponível

Ligar/desligar: AUDIO_TRANSCRIPTION = "on" | "off" ({{AUDIO_TRANSCRIPTION}} no setup).
Desligada (padrão), o áudio é ignorado como sempre foi.
"""

import base64
import http.client
import json
import logging
import os
import time
import urllib.error
import urllib.request
import uuid

import agent_core_template as core

logger = logging.getLogger(__name__)

AUDIO_TRANSCRIPTION = "{{AUDIO_TRANSCRIPTION}}"  # "on" | "off"

PROVIDERS_SUPPORTED = ("openai", "gemini")


def _env_int(nome: str, padrao: int) -> int:
    try:
        v = int(os.environ.get(nome, "") or padrao)
    except ValueError:
        return padrao
    return v if v > 0 else padrao


# Timeouts e limites nomeados, com override por variável de ambiente
TRANSCRIBE_TIMEOUT = _env_int("AGENTE_TRANSCRIBE_TIMEOUT", 60)          # segundos
MAX_AUDIO_BYTES = _env_int("AGENTE_MAX_AUDIO_BYTES", 10 * 1024 * 1024)  # 10 MB (limite OpenAI: 25 MB)
OPENAI_TRANSCRIBE_MODEL = os.environ.get("AGENTE_TRANSCRIBE_MODEL", "").strip() or "whisper-1"

SEM_FALA = "[inaudível]"
PROMPT_GEMINI = (
    "Transcreva fielmente, em português, a fala deste áudio. Responda somente com a "
    f"transcrição, sem comentários. Se não houver fala compreensível, responda {SEM_FALA}"
)


class TranscricaoErro(Exception):
    """Falha ao transcrever (provedor sem suporte, rede, áudio grande ou sem fala)."""


def is_enabled() -> bool:
    """Ligada no setup E provedor com suporte. Placeholder não preenchido = desligada."""
    ligado = AUDIO_TRANSCRIPTION.strip().lower() in ("on", "sim", "true", "1")
    return ligado and core.AI_PROVIDER in PROVIDERS_SUPPORTED


def _http_post(url: str, headers: dict, body: bytes, timeout: int) -> dict:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def _extensao(mimetype: str) -> str:
    m = (mimetype or "").lower()
    for chave, ext in (("ogg", "ogg"), ("opus", "ogg"), ("mpeg", "mp3"), ("mp3", "mp3"),
                       ("mp4", "m4a"), ("m4a", "m4a"), ("aac", "m4a"), ("wav", "wav"),
                       ("webm", "webm")):
        if chave in m:
            return ext
    return "ogg"  # áudio de voz do WhatsApp


def _multipart(campos: dict, arquivo: tuple) -> tuple:
    """arquivo = (campo, nome, bytes, mimetype). Retorna (corpo, content_type)."""
    boundary = "----agente" + uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        )
    campo, nome, dados, mime = arquivo
    partes.append(
        (f'--{boundary}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nome}"\r\n'
         f"Content-Type: {mime}\r\n\r\n").encode() + dados + b"\r\n"
    )
    partes.append(f"--{boundary}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={boundary}"


def _transcribe_openai(audio: bytes, mimetype: str) -> str:
    mime = (mimetype or "audio/ogg").split(";")[0].strip() or "audio/ogg"
    corpo, content_type = _multipart(
        {"model": OPENAI_TRANSCRIBE_MODEL, "language": "pt"},
        ("file", f"audio.{_extensao(mimetype)}", audio, mime),
    )
    res = _http_post(
        "https://api.openai.com/v1/audio/transcriptions",
        {"Authorization": f"Bearer {core.AI_API_KEY}", "Content-Type": content_type},
        corpo,
        TRANSCRIBE_TIMEOUT,
    )
    return (res.get("text") or "").strip()


def _transcribe_gemini(audio: bytes, mimetype: str) -> str:
    mime = (mimetype or "audio/ogg").split(";")[0].strip() or "audio/ogg"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{core.AI_MODEL}:generateContent"
    corpo = json.dumps({
        "contents": [{"parts": [
            {"text": PROMPT_GEMINI},
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(audio).decode()}},
        ]}]
    }).encode()
    res = _http_post(
        url,
        {"x-goog-api-key": core.AI_API_KEY, "Content-Type": "application/json"},
        corpo,
        TRANSCRIBE_TIMEOUT,
    )
    try:
        partes = res["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in partes).strip()
    except (KeyError, IndexError, TypeError):
        return ""


def transcribe_audio(audio: bytes, mimetype: str = "audio/ogg") -> str:
    """
    Transcreve o áudio com o provedor configurado.

    Returns: texto da fala.
    Raises: TranscricaoErro — o chamador decide o que dizer ao lead.
    """
    if core.AI_PROVIDER not in PROVIDERS_SUPPORTED:
        raise TranscricaoErro(
            f"O provedor '{core.AI_PROVIDER}' não transcreve áudio. Use OpenAI ou Gemini."
        )
    if not audio:
        raise TranscricaoErro("áudio vazio")
    if len(audio) > MAX_AUDIO_BYTES:
        raise TranscricaoErro(f"áudio grande demais ({len(audio)} bytes; limite {MAX_AUDIO_BYTES})")

    t0 = time.monotonic()
    try:
        if core.AI_PROVIDER == "openai":
            texto = _transcribe_openai(audio, mimetype)
        else:
            texto = _transcribe_gemini(audio, mimetype)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, http.client.HTTPException) as e:
        raise TranscricaoErro(f"falha na chamada ({type(e).__name__}: {e})") from e
    finally:
        print(f"[audio] transcrição levou {time.monotonic() - t0:.1f}s (timeout por operação de rede: {TRANSCRIBE_TIMEOUT}s)")

    if not texto or texto.strip().lower() == SEM_FALA:
        raise TranscricaoErro("sem fala compreensível")
    return texto


def decode_base64_media(resposta: dict) -> tuple:
    """
    Lê a resposta de /chat/getBase64FromMediaMessage da Evolution API.
    Returns (bytes, mimetype); bytes vazio se a resposta não trouxe mídia.
    """
    if not isinstance(resposta, dict):
        return b"", ""
    b64 = resposta.get("base64") or ""
    if "," in b64[:80] and b64.lower().startswith("data:"):
        b64 = b64.split(",", 1)[1]
    try:
        dados = base64.b64decode(b64, validate=False) if b64 else b""
    except Exception:
        dados = b""
    return dados, resposta.get("mimetype") or ""  # vazio: o chamador usa o mimetype da mensagem


def transcribe_from_evolution(request_fn, instance: str, msg_data: dict) -> str:
    """
    Baixa o áudio da mensagem na Evolution API e transcreve.

    Args:
        request_fn: função evolution_request(endpoint, method, data) do watcher
        instance: nome da instância da Evolution
        msg_data: dict do watcher (id da mensagem, audio_mimetype)

    Returns: texto transcrito, ou "" se não deu (o motivo vai para o log).
    """
    try:
        resposta = request_fn(
            f"/chat/getBase64FromMediaMessage/{instance}",
            method="POST",
            data={"message": {"key": {"id": msg_data.get("id", "")}}, "convertToMp4": False},
        )
        audio, mimetype = decode_base64_media(resposta)
        return transcribe_audio(audio, mimetype or msg_data.get("audio_mimetype") or "audio/ogg")
    except TranscricaoErro as e:
        logger.warning(f"🎤 Áudio não transcrito: {e}")
        return ""
    except Exception as e:  # Evolution fora do ar, resposta inesperada: o lead não pode ficar sem tratamento
        logger.warning(f"🎤 Áudio não transcrito ({type(e).__name__}): {e}")
        return ""
