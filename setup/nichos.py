#!/usr/bin/env python3
"""
nichos.py — Prompts prontos por nicho para o agente de WhatsApp

Catálogo em templates/nichos/nichos.json. Cada nicho tem um prompt (.md) com
{{CAMPOS}} que o setup preenche com as respostas do dono do negócio.

Uso (a IA do setup roda estes comandos; o aluno só responde perguntas):
  python3 setup/nichos.py listar                       # nichos disponíveis
  python3 setup/nichos.py campos clinica               # perguntas que o setup faz
  python3 setup/nichos.py gerar clinica \\
      --campo NOME_NEGOCIO="Clínica Sorriso" --campo ENDERECO="Rua A, 10" ... \\
      --saida ~/meu-agente/system_prompt.txt

No Windows use `python` no lugar de `python3`.

A saída de `gerar` já vem pronta para colar entre as aspas triplas de
SYSTEM_PROMPT = \"\"\"{{SYSTEM_PROMPT}}\"\"\" (barras e aspas triplas escapadas).
Use --cru para o texto sem escape.
"""

import argparse
import json
import re
import sys
from pathlib import Path

NICHOS_DIR = Path(__file__).resolve().parent.parent / "templates" / "nichos"
CATALOGO = "nichos.json"
PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")

# Blocos reutilizáveis incluídos nos prompts: {{BLOCO_X}} -> templates/nichos/_x.md
BLOCOS = {"BLOCO_BASE": "_base.md", "BLOCO_AGENDA": "_agenda.md"}


class NichoErro(Exception):
    """Erro de uso (nicho inexistente, campo faltando...). Mensagem já é amigável."""


def carregar_catalogo(base_dir=None) -> dict:
    base = Path(base_dir) if base_dir else NICHOS_DIR
    with open(base / CATALOGO, encoding="utf-8") as f:
        return json.load(f)


def listar(base_dir=None) -> list:
    return carregar_catalogo(base_dir)["nichos"]


def obter(nicho_id: str, base_dir=None) -> dict:
    for n in listar(base_dir):
        if n["id"] == nicho_id:
            return n
    ids = ", ".join(n["id"] for n in listar(base_dir))
    raise NichoErro(f"Nicho '{nicho_id}' não existe. Disponíveis: {ids}")


def _ler(base: Path, nome: str) -> str:
    return (base / nome).read_text(encoding="utf-8").strip()


def render_prompt(nicho_id: str, valores: dict, base_dir=None) -> str:
    """Monta o SYSTEM_PROMPT do nicho. Passada única: um valor que contenha
    {{ALGO}} nunca é reexpandido."""
    base = Path(base_dir) if base_dir else NICHOS_DIR
    nicho = obter(nicho_id, base)
    campos = {c["chave"]: c for c in nicho["campos"]}

    desconhecidos = sorted(set(valores) - set(campos))
    if desconhecidos:
        raise NichoErro(
            "Campo(s) desconhecido(s) para '%s': %s. Válidos: %s"
            % (nicho_id, ", ".join(desconhecidos), ", ".join(campos))
        )

    final = {}
    faltando = []
    for chave, c in campos.items():
        bruto = valores.get(chave)
        v = "" if bruto is None else str(bruto).strip()
        if not v:
            if "default" in c:
                v = c["default"]
            else:
                faltando.append(chave)
                continue
        final[chave] = v
    if faltando:
        raise NichoErro("Faltam campos obrigatórios: " + ", ".join(faltando))

    texto = _ler(base, nicho["arquivo"])
    # 1) expande blocos (que também usam {{NOME_NEGOCIO}}); 2) preenche campos
    for marcador, arquivo in BLOCOS.items():
        texto = texto.replace("{{%s}}" % marcador, _ler(base, arquivo))

    def troca(m):
        chave = m.group(1)
        if chave not in final:
            raise NichoErro(
                f"O prompt do nicho '{nicho_id}' usa {{{{{chave}}}}}, que não está em nichos.json"
            )
        return final[chave]

    return PLACEHOLDER.sub(troca, texto)


def escapar_para_python(texto: str) -> str:
    """Torna o texto seguro dentro de uma string Python entre aspas triplas.
    Toda aspa dupla é escapada: assim nem aspas no fim do texto colam no \"\"\" de fechamento."""
    return texto.replace("\\", "\\\\").replace('"', '\\"')


def _parse_campos(pares: list) -> dict:
    out = {}
    for p in pares or []:
        if "=" not in p:
            raise NichoErro(f"--campo precisa estar no formato CHAVE=valor (recebi: {p})")
        k, v = p.split("=", 1)
        out[k.strip()] = v
    return out


def _cmd_listar(args):
    for n in listar():
        agenda = " [com agenda]" if n.get("agenda") else ""
        print(f"{n['id']:<12} {n['nome']}{agenda}\n{'':<12} {n['descricao']}")
    print("\noutro        Produto ou serviço digital: use o prompt BANT padrão (Etapa 5 do SETUP.md)")


def _cmd_campos(args):
    n = obter(args.nicho)
    print(json.dumps(
        {"id": n["id"], "agenda": n.get("agenda", False), "campos": n["campos"]},
        ensure_ascii=False, indent=2,
    ))


def _cmd_gerar(args):
    valores = _parse_campos(args.campo)
    if args.campos_json:
        with open(args.campos_json, encoding="utf-8") as f:
            valores = {**json.load(f), **valores}
    prompt = render_prompt(args.nicho, valores)
    saida = prompt if args.cru else escapar_para_python(prompt)
    if args.saida:
        dest = Path(args.saida).expanduser()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(saida, encoding="utf-8")
        agenda = " (nicho com agenda: o agente registra os agendamentos)" if obter(args.nicho).get("agenda") else ""
        print(f"Prompt do nicho '{args.nicho}' salvo em {dest}{agenda}")
    else:
        sys.stdout.write(saida + "\n")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # Windows: console cp1252
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Prompts prontos por nicho")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("listar", help="lista os nichos").set_defaults(fn=_cmd_listar)

    p_campos = sub.add_parser("campos", help="mostra as perguntas de um nicho")
    p_campos.add_argument("nicho")
    p_campos.set_defaults(fn=_cmd_campos)

    p_gerar = sub.add_parser("gerar", help="gera o SYSTEM_PROMPT do nicho")
    p_gerar.add_argument("nicho")
    p_gerar.add_argument("--campo", action="append", help="CHAVE=valor (repita para cada campo)")
    p_gerar.add_argument("--campos-json", help="arquivo JSON {CHAVE: valor}")
    p_gerar.add_argument("--saida", help="arquivo de saída (padrão: stdout)")
    p_gerar.add_argument("--cru", action="store_true", help="sem escape para string Python")
    p_gerar.set_defaults(fn=_cmd_gerar)

    args = parser.parse_args(argv)
    try:
        args.fn(args)
    except NichoErro as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
