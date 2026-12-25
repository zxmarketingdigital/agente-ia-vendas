"""Utilitários dos testes. Nenhum teste chama rede real: HTTP é sempre substituído."""
import os
import re
import shutil
import sys
from pathlib import Path

# AIV_REPO_DIR permite rodar a mesma suíte contra outra cópia do repo
REPO = Path(os.environ.get("AIV_REPO_DIR") or Path(__file__).resolve().parent.parent)
TEMPLATES = REPO / "templates"
SHARED = TEMPLATES / "shared"
SETUP = REPO / "setup"

PLACEHOLDERS_PADRAO = {
    "AI_PROVIDER": "openai",
    "AI_MODEL": "gpt-5.4-mini",
    "CHECKOUT_LINK": "",
    "SYSTEM_PROMPT": "Prompt de teste.",
    "TRIGGER_EXACT": "Olá clínica",
    "PRODUCT_NAME": "Clínica Sorriso",
    "EVOLUTION_API_KEY": "evo-teste",
    "AUDIO_TRANSCRIPTION": "off",
    "AGENDA_PATH": "",
}


def renderizar(texto: str, valores: dict) -> str:
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: valores.get(m.group(1), m.group(0)), texto)


def instalar_layout(destino: Path, valores: dict = None) -> Path:
    """Reproduz o que o setup faz: tudo em ~/meu-agente, com {{placeholders}} preenchidos."""
    v = {**PLACEHOLDERS_PADRAO, **(valores or {})}
    destino.mkdir(parents=True, exist_ok=True)
    arquivos = {
        TEMPLATES / "whatsapp" / "agent_template.py": "agent.py",
        TEMPLATES / "whatsapp" / "watcher_template.py": "watcher.py",
    }
    for f in SHARED.glob("*_template.py"):
        arquivos[f] = f.name
    for origem, nome in arquivos.items():
        (destino / nome).write_text(
            renderizar(origem.read_text(encoding="utf-8"), v), encoding="utf-8"
        )
    (destino / "chave-ia.env").write_text(
        "AI_PROVIDER=openai\nAI_API_KEY=sk-teste-nao-e-real\n", encoding="utf-8")
    return destino


def importar_shared():
    """Importa os templates compartilhados direto do repo (placeholders não preenchidos)."""
    if str(SHARED) not in sys.path:
        sys.path.insert(0, str(SHARED))
