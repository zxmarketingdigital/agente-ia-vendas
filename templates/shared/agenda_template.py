"""
agenda_template.py — Registro simples de agendamentos (nichos clínica e estética)

O prompt do nicho manda a IA terminar a confirmação com uma linha:

    [[AGENDAR: nome | procedimento | DD/MM/AAAA | HH:MM]]

O agente tira essa linha da resposta (o cliente nunca vê) e grava o agendamento
em uma planilha CSV local — abre direto no Excel, no Google Planilhas ou no
LibreOffice. Nenhum serviço externo, nenhuma chave.

Onde fica o arquivo (nesta ordem):
  1. variável de ambiente AGENDA_PATH
  2. AGENDA_PATH abaixo ({{AGENDA_PATH}} preenchido no setup)
  3. ~/meu-agente/agendamentos.csv

Ver a agenda:  python3 agenda_template.py --listar
"""

import csv
import logging
import os
import re
import sys
from datetime import datetime
from pathlib import Path

# r"..." para o caminho do Windows (C:\Users\...) não ser lido como escape do Python.
# Sem barra invertida no fim do caminho.
logger = logging.getLogger(__name__)

AGENDA_PATH = r"{{AGENDA_PATH}}"  # vazio ou {{...}} = padrão ~/meu-agente/agendamentos.csv

DEFAULT_PATH = "~/meu-agente/agendamentos.csv"
COLUNAS = ["registrado_em", "telefone", "nome", "procedimento", "data", "horario", "status"]

STATUS_AGENDADO = "agendado"   # data e horário no formato certo
STATUS_REVISAR = "revisar"     # algum campo veio fora do formato: a equipe confere

# Tolera colchete simples e falta dos dois pontos (a IA erra o formato; nada vaza nem se perde).
# 1) marcador fechado com ]] (aceita "]" ou quebra de linha no meio, até 300 caracteres);
# 2) senão, fechado com "]" só ou sem fechar: vai até o fim da linha e nunca além dela.
_MARCADOR = re.compile(
    r"\[{1,2}\s*AGENDAR\s*:?(?:(.{0,300}?)\]\]|([^\]\n]{0,300})\]*)", re.IGNORECASE | re.DOTALL
)
_MARCADOR_ABERTO = re.compile(r"\[{1,2}\s*AGENDAR[^\n]*", re.IGNORECASE)  # rede final: nunca vaza ao cliente
FALTOU = "(faltou)"
_DATA = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_HORA = re.compile(r"^\d{2}:\d{2}$")


def agenda_path() -> Path:
    env = os.environ.get("AGENDA_PATH", "").strip()
    cfg = AGENDA_PATH.strip()
    if env:
        bruto = env
    elif cfg and not cfg.startswith("{{"):
        bruto = cfg
    else:
        bruto = DEFAULT_PATH
    return Path(bruto).expanduser()


def extract_agendamento(texto: str):
    """
    Separa o marcador de agendamento da resposta da IA.

    Returns:
        (texto_limpo, dados) — dados é dict com nome/procedimento/data/horario,
        ou None se não há marcador. Marcador completo vale o primeiro da resposta.
        Marcador malformado (campo faltando ou sobrando) NUNCA é descartado em
        silêncio: vira um agendamento com "(faltou)" nos campos ausentes, que
        o registro grava com status "revisar" para a equipe conferir.
    """
    if not texto:
        return texto, None

    dados = None
    malformado = None
    for m in _MARCADOR.finditer(texto):
        corpo = m.group(1) if m.group(1) is not None else (m.group(2) or "")
        partes = [p.strip() for p in corpo.split("|")]
        if len(partes) == 4 and all(partes):
            if dados is not None:  # o prompt manda UM marcador por resposta
                logger.warning("📅 Segundo marcador na mesma resposta ignorado")
                continue
            dados = dict(zip(("nome", "procedimento", "data", "horario"), partes))
        elif malformado is None:
            malformado = partes
    if dados is None and malformado is not None:
        p = [x for x in malformado]
        if len(p) > 4:  # "|" a mais no nome ou no procedimento
            p = [p[0], " | ".join(p[1:-2]), p[-2], p[-1]]
        p = (p + [""] * 4)[:4]
        dados = dict(zip(("nome", "procedimento", "data", "horario"), [x or FALTOU for x in p]))

    limpo = _MARCADOR.sub("", texto)
    limpo = _MARCADOR_ABERTO.sub("", limpo)
    limpo = re.sub(r"\n{3,}", "\n\n", limpo).strip()
    return limpo, dados


def _seguro_csv(valor: str) -> str:
    """Neutraliza fórmula de planilha (=, +, -, @) vinda do texto do lead."""
    v = " ".join(str(valor).split())
    if v and v[0] in "=+-@":
        v = "'" + v
    return v


def _status(dados: dict) -> str:
    ok = bool(_DATA.match(dados["data"]) and _HORA.match(dados["horario"]))
    if FALTOU in (dados["nome"], dados["procedimento"]):
        ok = False
    if ok:
        try:
            datetime.strptime(dados["data"], "%d/%m/%Y")
            datetime.strptime(dados["horario"], "%H:%M")
        except ValueError:
            ok = False
    return STATUS_AGENDADO if ok else STATUS_REVISAR


def _encoding(path: Path) -> str:
    """O Excel pode salvar o CSV em ANSI (cp1252). Segue a codificação que o arquivo já usa."""
    try:
        path.read_bytes().decode("utf-8")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "cp1252"
    except OSError:
        return "utf-8-sig"


def _separador(path: Path) -> str:
    """O Excel em português salva CSV com ';'. Segue o separador que o arquivo já usa."""
    try:
        with open(path, newline="", encoding=_encoding(path), errors="replace") as f:
            cab = f.readline()
    except OSError:
        return ","
    return ";" if cab.count(";") > cab.count(",") else ","


def _linhas(path: Path) -> list:
    if not path.exists():
        return []
    # errors="replace": arquivo salvo pelo Excel em ANSI não pode derrubar o agendamento
    with open(path, newline="", encoding=_encoding(path), errors="replace") as f:
        return list(csv.DictReader(f, delimiter=_separador(path)))


def registrar_agendamento(telefone: str, dados: dict, path=None) -> str:
    """
    Grava o agendamento. Retorna "agendado", "revisar" ou "duplicado"
    (mesmo telefone, data e horário já registrados — não grava de novo).
    Levanta OSError se não conseguir escrever.
    """
    destino = Path(path).expanduser() if path else agenda_path()
    destino.parent.mkdir(parents=True, exist_ok=True)

    chave = (_seguro_csv(telefone), _seguro_csv(dados["data"]), _seguro_csv(dados["horario"]))
    status = _status(dados)
    if status == STATUS_AGENDADO:  # "revisar" nunca é descartado: dois diferentes teriam a mesma chave
        for linha in _linhas(destino):
            if linha.get("status") == STATUS_AGENDADO and \
                    (linha.get("telefone"), linha.get("data"), linha.get("horario")) == chave:
                return "duplicado"  # linha "revisar" não conta: a versão completa ainda precisa entrar

    novo = not destino.exists() or destino.stat().st_size == 0
    sep = "," if novo else _separador(destino)
    codif = "utf-8-sig" if novo else ("utf-8" if _encoding(destino) == "utf-8-sig" else "cp1252")
    # utf-8-sig só na criação: o Excel do Windows reconhece os acentos
    with open(destino, "a", newline="", encoding=codif, errors="replace") as f:
        w = csv.writer(f, delimiter=sep)
        if novo:
            w.writerow(COLUNAS)
        w.writerow([
            datetime.now().isoformat(timespec="seconds"),
            chave[0],
            _seguro_csv(dados["nome"]),
            _seguro_csv(dados["procedimento"]),
            chave[1],
            chave[2],
            status,
        ])
    return status


def listar_agendamentos(path=None) -> list:
    return _linhas(Path(path).expanduser() if path else agenda_path())


def main():
    if "--listar" in sys.argv:
        linhas = listar_agendamentos()
        if not linhas:
            print(f"Nenhum agendamento ainda. Arquivo: {agenda_path()}")
            return
        for l in linhas:
            print(f"{l['data']} {l['horario']}  {l['nome']} — {l['procedimento']}  ({l['telefone']}) [{l['status']}]")
        print(f"\nArquivo: {agenda_path()}")
    else:
        print("Use: python3 agenda_template.py --listar")


if __name__ == "__main__":
    main()
