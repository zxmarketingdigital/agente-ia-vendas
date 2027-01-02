#!/usr/bin/env python3
"""
test_api.py — Guarda e testa a chave de IA (OpenAI, Gemini, Anthropic)

A chave NÃO passa pela conversa: na primeira vez abre uma página neste computador, o aluno
cola lá e ela é testada. Só a chave que funcionou é gravada em ~/meu-agente/chave-ia.env; se o
teste falhar, a que já estava guardada continua valendo. Depois disso o teste lê do arquivo.
"""
import sys
import argparse
import json
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chave_segura  # noqa: E402

ARQUIVO = Path.home() / "meu-agente" / "chave-ia.env"
NOMES = {"openai": "OpenAI", "gemini": "Google Gemini", "anthropic": "Anthropic Claude"}


def ler_chave(provider):
    """Chave guardada para este provedor, ou None."""
    if not ARQUIVO.exists():
        return None
    valores = dict(
        linha.split("=", 1)
        for linha in ARQUIVO.read_text(encoding="utf-8").splitlines() if "=" in linha
    )
    return (valores.get("AI_API_KEY") or None) if valores.get("AI_PROVIDER") == provider else None


def gravar_chave(provider, chave):
    """Grava só para o usuário deste computador, trocando o arquivo de uma vez."""
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    temp = ARQUIVO.with_name(ARQUIVO.name + ".tmp")
    if temp.exists():
        temp.unlink()
    fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as arq:
        arq.write(f"AI_PROVIDER={provider}\nAI_API_KEY={chave}\n")
    os.replace(str(temp), str(ARQUIVO))


def test_openai(api_key):
    """Testa OpenAI API."""
    import urllib.request
    import urllib.error

    url = "https://api.openai.com/v1/chat/completions"
    data = {
        "model": "gpt-5.4-mini",
        "messages": [{"role": "user", "content": "Responda com 'IA funcionando!' apenas."}],
        "max_completion_tokens": 50
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode(),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read())
            message = result["choices"][0]["message"]["content"]
            return True, message
    except Exception as e:
        return False, str(e)

def test_gemini(api_key):
    """Testa Google Gemini API."""
    import urllib.request
    import urllib.error

    url = f"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions?key={api_key}"
    data = {
        "model": "gemini-2.5-flash",
        "messages": [{"role": "user", "content": "Responda com 'IA funcionando!' apenas."}],
        "max_completion_tokens": 50
    }

    headers = {"Content-Type": "application/json"}

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode(),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read())
            message = result["choices"][0]["message"]["content"]
            return True, message
    except Exception as e:
        return False, str(e)

def test_anthropic(api_key):
    """Testa Anthropic API."""
    import urllib.request
    import urllib.error

    url = "https://api.anthropic.com/v1/messages"
    data = {
        "model": "claude-opus-4-6",
        "max_tokens": 50,
        "messages": [{"role": "user", "content": "Responda com 'IA funcionando!' apenas."}]
    }

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json"
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode(),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read())
            message = result["content"][0]["text"]
            return True, message
    except Exception as e:
        return False, str(e)

def main():
    parser = argparse.ArgumentParser(description="Testa chave de IA")
    parser.add_argument("--provider", choices=["openai", "gemini", "anthropic"], required=True)
    parser.add_argument("--nova-chave", action="store_true",
                        help="Pede a chave de novo (errada, vencida ou trocada)")
    parser.add_argument("--terminal", action="store_true",
                        help="IA: somente em servidor sem navegador, com entrada privada fora da conversa e dos logs")

    args = parser.parse_args()

    print("=" * 60)
    print(f"🧪 Testando {args.provider.upper()}")
    print("=" * 60 + "\n")

    chave = None if args.nova_chave else ler_chave(args.provider)
    nova = not chave
    if nova:
        nome = NOMES[args.provider]
        chave = chave_segura.pedir_chave(
            f"Chave do {nome}", f"Cole aqui a chave que você criou no site do {nome}:",
            terminal=args.terminal)
        if not chave:
            sys.exit(2)

    if args.provider == "openai":
        success, message = test_openai(chave)
    elif args.provider == "gemini":
        success, message = test_gemini(chave)
    else:  # anthropic
        success, message = test_anthropic(chave)

    if success:
        print(f"✅ API funcionando!")
        print(f"   Resposta: {message}\n")
        if nova:
            gravar_chave(args.provider, chave)
            print(f"✅ Chave guardada em {ARQUIVO} (só neste computador)\n")
        print("Proxima etapa:")
        print("  python3 setup/test_agent.py\n")
    else:
        print(f"❌ Erro na API:")
        print(f"   {message.replace(chave, '***')}\n")
        anterior = next((n for p, n in NOMES.items() if ler_chave(p)), None) if nova else None
        if anterior:
            print(f"A chave nova não foi guardada. A do {anterior}, que já estava neste computador, "
                  "continua valendo.\n")
        elif nova:
            print("A chave não foi guardada.\n")
        print("Se a chave estiver errada, rode de novo com --nova-chave.\n")
        sys.exit(1)

if __name__ == '__main__':
    main()
