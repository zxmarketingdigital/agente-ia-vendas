"""
agent_core_template.py — Núcleo da lógica de IA (reutilizável para todos os módulos)

Use este template como base para criar:
  - ~/meu-agente/agent.py (módulo WhatsApp)
  - FastAPI handler /chat (módulo Widget, v1.1+)

Substitua {{placeholders}} com dados do usuário durante setup.
"""

import json
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path


def _ler_chave() -> str:
    """A chave fica em chave-ia.env, ao lado deste arquivo (gravada por setup/test_api.py)."""
    try:
        linhas = Path(__file__).with_name("chave-ia.env").read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return ""
    return next((l.split("=", 1)[1].strip() for l in linhas if l.startswith("AI_API_KEY=")), "")


# Configurações ({{placeholders}} preenchidos durante setup)
AI_PROVIDER = "{{AI_PROVIDER}}"          # "openai" | "gemini" | "anthropic"
AI_MODEL = "{{AI_MODEL}}"                # gpt-5.4-mini | gemini-2.5-flash | claude-opus-4-6
AI_API_KEY = _ler_chave()                # NÃO escreva a chave aqui: ela vem de chave-ia.env

CHECKOUT_LINK = "{{CHECKOUT_LINK}}"      # Link de compra
SYSTEM_PROMPT = """{{SYSTEM_PROMPT}}"""  # Prompt BANT gerado automaticamente

# Constantes
SESSION_TTL = 1800  # 30 minutos

_DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                "sexta-feira", "sábado", "domingo"]


def system_prompt(agora: datetime = None) -> str:
    """
    SYSTEM_PROMPT que vai para a IA. Nos prompts com agendamento (nichos clínica
    e estética) acrescenta a data e a hora de agora: sem isso a IA não sabe
    converter "amanhã" ou "sexta" em uma data real.
    """
    if "[[AGENDAR" not in SYSTEM_PROMPT:
        return SYSTEM_PROMPT
    agora = agora or datetime.now()
    return (
        f"{SYSTEM_PROMPT}\n\nData e hora atuais: {agora.strftime('%d/%m/%Y %H:%M')} "
        f"({_DIAS_SEMANA[agora.weekday()]})."
    )


def checkout_enabled() -> bool:
    """False quando CHECKOUT_LINK está vazio: os nichos (clínica, delivery...) deixam o
    link dentro do prompt e desligam o envio automático de checkout."""
    link = CHECKOUT_LINK.strip()
    return bool(link) and not link.startswith("{{")


def call_ai(messages: list, max_tokens: int = 512) -> str:
    """
    Chama IA baseado no provider configurado.

    Args:
        messages: Lista de mensagens [{"role": "user", "content": "..."}, ...]
        max_tokens: Máximo de tokens na resposta

    Returns:
        String com resposta da IA
    """

    if AI_PROVIDER == "openai":
        return call_openai(messages, max_tokens)
    elif AI_PROVIDER == "gemini":
        return call_gemini(messages, max_tokens)
    elif AI_PROVIDER == "anthropic":
        return call_anthropic(messages, max_tokens)
    else:
        raise ValueError(f"Provider desconhecido: {AI_PROVIDER}")


def call_openai(messages: list, max_tokens: int) -> str:
    """Chama OpenAI API (gpt-5.4-mini)."""
    url = "https://api.openai.com/v1/chat/completions"

    data = {
        "model": AI_MODEL,
        "messages": [{"role": "system", "content": system_prompt()}] + messages,
        "max_completion_tokens": max_tokens,  # NÃO usar max_tokens com gpt-5.4-mini!
        "temperature": 0.7
    }

    headers = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read())
            return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        return f"Erro OpenAI: {e.reason}"


def call_gemini(messages: list, max_tokens: int) -> str:
    """Chama Google Gemini (endpoint OpenAI-compatible)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions?key={AI_API_KEY}"

    data = {
        "model": AI_MODEL,
        "messages": [{"role": "system", "content": system_prompt()}] + messages,
        "max_completion_tokens": max_tokens,
        "temperature": 0.7
    }

    headers = {"Content-Type": "application/json"}

    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read())
            return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        return f"Erro Gemini: {e.reason}"


def call_anthropic(messages: list, max_tokens: int) -> str:
    """Chama Anthropic Claude (formato próprio)."""
    url = "https://api.anthropic.com/v1/messages"

    data = {
        "model": AI_MODEL,
        "max_tokens": max_tokens,
        "system": system_prompt(),
        "messages": messages
    }

    headers = {
        "x-api-key": AI_API_KEY,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json"
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode(),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            result = json.loads(response.read())
            return result["content"][0]["text"]
    except urllib.error.HTTPError as e:
        return f"Erro Anthropic: {e.reason}"


def is_purchase_intent(message: str, conversation: list = None) -> bool:
    """
    Detecta se o lead tem intenção de compra baseado em keywords e contexto.

    Heurísticas:
    - Palavras-chave: "quero", "comprar", "quanto custa", "como funciona"
    - Respostas positivas após BANT
    - Múltiplas mensagens indicam interesse
    """
    if not message:
        return False

    message_lower = message.lower()
    purchase_keywords = ["quero", "compra", "valor", "preço", "quanto", "custa", "funciona", "começar", "iniciar"]

    # Verificar keywords
    if any(kw in message_lower for kw in purchase_keywords):
        return True

    # Verificar histórico (se 3+ mensagens, pode ter intenção)
    if conversation and len(conversation) >= 3:
        # Se ainda enviou mais de 2 mensagens, provavelmente está interessado
        return True

    return False


def format_checkout_message() -> str:
    """Formata mensagem com link de checkout."""
    return f"""Perfeito! Passei tudo aqui. Deixa eu enviar nosso checkout pra você:

{CHECKOUT_LINK}

Qualquer dúvida depois da compra, eu fico por aqui! 💪"""
