"""
Normalizacao de texto pt-BR para fala (comando `falar`).

Transforma markdown/texto em uma lista de trechos prontos para o motor de TTS:
remove a sintaxe do markdown, escreve por extenso numeros, moeda, unidades, datas e
horas, e resolve siglas e palavras estrangeiras pelo dicionario `falar_pronuncia.json`
(o usuario sobrescreve em %LOCALAPPDATA%\\Ditar\\pronuncia.json).

A camada e a mesma para qualquer motor (Kokoro hoje, voz clonada depois): o motor so
recebe frases ja faladas por extenso.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from num2words import num2words

AQUI = Path(__file__).resolve().parent
PRONUNCIA_PADRAO = AQUI / "falar_pronuncia.json"
PRONUNCIA_USUARIO = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Ditar" / "pronuncia.json"

MAX_CHARS = 350  # trecho por chamada ao motor; frase maior e quebrada na virgula

# Pausas (segundos) depois de cada tipo de bloco
PAUSA = {"titulo": 0.6, "paragrafo": 0.4, "item": 0.25, "aviso": 0.4}


@dataclass
class Trecho:
    texto: str
    pausa: float  # silencio depois do trecho


# --- dicionario de pronuncia ------------------------------------------------------------

LETRAS = {
    "A": "á", "B": "bê", "C": "cê", "D": "dê", "E": "é", "F": "efe", "G": "gê", "H": "agá",
    "I": "i", "J": "jota", "K": "cá", "L": "ele", "M": "eme", "N": "ene", "O": "ó", "P": "pê",
    "Q": "quê", "R": "erre", "S": "esse", "T": "tê", "U": "u", "V": "vê", "W": "dáblio",
    "X": "xis", "Y": "ípsilon", "Z": "zê",
}


def carregar_pronuncia() -> tuple[dict, dict]:
    siglas: dict = {}
    palavras: dict = {}
    for p in (PRONUNCIA_PADRAO, PRONUNCIA_USUARIO):
        if not p.exists():
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # dicionario quebrado nao pode falhar em silencio
            print(f"[falar] aviso: {p} ignorado ({e})", file=sys.stderr)
            continue
        siglas.update(d.get("siglas", {}))
        palavras.update(d.get("palavras", {}))
    return siglas, palavras


_PRONUNCIAVEL = re.compile(r"^[^aeiou]?(?:[aeiou]+[^aeiou]{0,2})+$")


def falar_sigla(s: str, siglas: dict) -> str:
    if s in siglas:
        return siglas[s]
    baixa = s.lower()
    if len(s) >= 3 and _PRONUNCIAVEL.match(baixa):
        return baixa  # ONU, ISO, OPA: le como palavra
    return " ".join(LETRAS.get(c, c) for c in s)


# --- numeros ------------------------------------------------------------------------------

def _n(x: int, **kw) -> str:
    return num2words(x, lang="pt_BR", **kw).replace(",", "")


def _feminino(s: str) -> str:
    s = re.sub(r"\bum\b", "uma", s)
    s = re.sub(r"\bdois\b", "duas", s)
    return re.sub(r"entos\b", "entas", s)


def numero_por_extenso(tok: str, feminino: bool = False) -> str:
    """'13.800' -> treze mil e oitocentos; '3,5' -> tres virgula cinco; '0,05' -> zero virgula zero cinco."""
    inteiro, _, decimal = tok.partition(",")
    if not decimal and re.fullmatch(r"\d+\.\d{1,2}", tok):  # 3.5 em notacao inglesa
        inteiro, _, decimal = tok.partition(".")
    inteiro = inteiro.replace(".", "")
    if not inteiro.isdigit():
        return tok
    txt = _n(int(inteiro))
    if feminino:
        txt = _feminino(txt)
    if decimal:
        zeros = len(decimal) - len(decimal.lstrip("0"))
        resto = decimal.lstrip("0")
        partes = ["zero"] * zeros + ([_n(int(resto))] if resto else [])
        txt += " vírgula " + " ".join(partes)
    return txt


UNIDADES = {
    # simbolo: (singular, plural, feminino)
    "kWh": ("quilowatt-hora", "quilowatts-hora", False),
    "MWh": ("megawatt-hora", "megawatts-hora", False),
    "kVAr": ("quilovolt-ampère reativo", "quilovolts-ampère reativos", False),
    "kVA": ("quilovolt-ampère", "quilovolts-ampère", False),
    "kW": ("quilowatt", "quilowatts", False),
    "MW": ("megawatt", "megawatts", False),
    "kV": ("quilovolt", "quilovolts", False),
    "mA": ("miliampère", "miliampères", False),
    "Hz": ("hertz", "hertz", False),
    "°C": ("grau Celsius", "graus Celsius", False),
    "ºC": ("grau Celsius", "graus Celsius", False),
    "m²": ("metro quadrado", "metros quadrados", False),
    "m2": ("metro quadrado", "metros quadrados", False),
    "m³": ("metro cúbico", "metros cúbicos", False),
    "m3": ("metro cúbico", "metros cúbicos", False),
    "km": ("quilômetro", "quilômetros", False),
    "kg": ("quilo", "quilos", False),
    "cm": ("centímetro", "centímetros", False),
    "mm": ("milímetro", "milímetros", False),
    "min": ("minuto", "minutos", False),
    "W": ("watt", "watts", False),
    "V": ("volt", "volts", False),
    "A": ("ampère", "ampères", False),
    "m": ("metro", "metros", False),
    "h": ("hora", "horas", True),
    "%": ("por cento", "por cento", False),
}
_UNID_RE = "|".join(re.escape(u) for u in sorted(UNIDADES, key=len, reverse=True))
NUM = r"\d+(?:\.\d{3})*(?:,\d+)?|\d+(?:\.\d{1,2})?"

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]


def _dinheiro(m: re.Match) -> str:
    reais = int(m.group(1).replace(".", ""))
    cent = int(m.group(2)) if m.group(2) else 0
    partes = []
    if reais or not cent:
        partes.append(f"{_n(reais)} {'real' if reais == 1 else 'reais'}")
    if cent:
        partes.append(f"{_n(cent)} {'centavo' if cent == 1 else 'centavos'}")
    return " e ".join(partes)


def _data(m: re.Match) -> str:
    d, mes, ano = int(m.group(1)), int(m.group(2)), m.group(3)
    if not ano and (len(m.group(1)) < 2 or len(m.group(2)) < 2):
        return m.group(0)  # "1/2" e fracao, nao data
    if not (1 <= d <= 31 and 1 <= mes <= 12):
        return m.group(0)
    dia = "primeiro" if d == 1 else _n(d)
    txt = f"{dia} de {MESES[mes - 1]}"
    if ano:
        a = int(ano) + (2000 if len(ano) == 2 else 0)
        txt += f" de {_n(a)}"
    return txt


def _hora(m: re.Match) -> str:
    h, mi = int(m.group(1)), m.group(2)
    if h > 24:
        return m.group(0)
    hh = _feminino(_n(h))
    if mi and int(mi):
        return f"{hh} e {_n(int(mi))}"
    return f"{hh} {'hora' if h == 1 else 'horas'}"


def _unidade(m: re.Match) -> str:
    num, uni = m.group(1), m.group(2)
    sing, plur, fem = UNIDADES[uni]
    valor = num.replace(".", "").replace(",", ".")
    try:
        um = float(valor) == 1
    except ValueError:
        um = False
    return f"{numero_por_extenso(num, feminino=fem)} {sing if um else plur}"


def _ordinal(m: re.Match) -> str:
    txt = _n(int(m.group(1)), to="ordinal")
    if m.group(2) == "ª":
        txt = " ".join(w[:-1] + "a" if w.endswith("o") else w for w in txt.split())
    return txt


ABREVIACOES = [
    (r"\bSr\.", "senhor"), (r"\bSra\.", "senhora"), (r"\bDr\.", "doutor"), (r"\bDra\.", "doutora"),
    (r"\bProf\.", "professor"), (r"\bEng\.", "engenheiro"), (r"\bp\.\s?ex\.", "por exemplo"),
    (r"\bex\.:", "exemplo:"), (r"\betc\.", "etcétera."), (r"\bart\.", "artigo"),
    (r"\bn[º°]\.?\s?(?=\d)", "número "), (r"\bpág\.", "página"), (r"\baprox\.", "aproximadamente"),
    (r"\bvs\.?", "versus"),
]

SIMBOLOS = [
    ("→", ", depois, "), ("←", ", antes, "), ("≥", " maior ou igual a "), ("≤", " menor ou igual a "),
    ("≠", " diferente de "), ("±", " mais ou menos "), ("×", " vezes "), ("≈", " cerca de "),
    ("&", " e "), ("…", "."), ("—", ", "), ("–", ", "), ("·", " "),
]

_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")


def normalizar_frase(t: str, siglas: dict, palavras: dict) -> str:
    for a, b in SIMBOLOS:
        t = t.replace(a, b)
    t = _EMOJI.sub("", t)
    for padrao, troca in ABREVIACOES:
        t = re.sub(padrao, troca, t, flags=re.IGNORECASE)
    t = re.sub(r"https?://(?:www\.)?([^/\s]+)\S*", lambda m: "link para " + m.group(1), t)
    t = re.sub(r"R\$\s?(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{2}))?", _dinheiro, t)
    t = re.sub(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?\b", _data, t)
    t = re.sub(r"\b(\d{1,2})h(\d{2})?\b", _hora, t)
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b", _hora, t)
    t = re.sub(r"\b(\d+)([ºª])", _ordinal, t)
    # norma brasileira se le em pares: NBR 5410 -> cinquenta e quatro dez
    t = re.sub(r"\bNBR\s?(\d{2})(\d{2})\b", lambda m: f"NBR {_n(int(m.group(1)))} {_n(int(m.group(2)))}", t)
    t = re.sub(r"\b(\d+)/(\d+)\b", r"\1 barra \2", t)
    t = re.sub(rf"({NUM})\s?({_UNID_RE})(?![\wÀ-ÿ²³])", _unidade, t)
    for w, p in palavras.items():
        t = re.sub(rf"(?<![\w-]){re.escape(w)}(?![\w-])", p, t, flags=re.IGNORECASE)
    t = re.sub(r"(?<![\w-])([A-Z]{2,6})s?(?![\w-])", lambda m: falar_sigla(m.group(1), siglas), t)
    t = re.sub(NUM, lambda m: numero_por_extenso(m.group(0)), t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip()


# --- markdown -> blocos -------------------------------------------------------------------

def _limpar_inline(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)           # imagem
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)        # link: fica o texto
    s = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or m.group(1), s)  # wikilink
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"(\*\*|__|\*|_|~~)(?=\S)(.+?)(?<=\S)\1", r"\2", s)
    return s.strip()


def _fecha(s: str) -> str:
    return s if re.search(r"[.!?:;]$", s) else s + "."


def blocos_markdown(texto: str) -> list[tuple[str, str]]:
    """Devolve [(tipo, texto)] com tipo em titulo/paragrafo/item/aviso."""
    linhas = texto.replace("\r\n", "\n").split("\n")
    if linhas and linhas[0].strip() == "---":
        for j in range(1, len(linhas)):
            if linhas[j].strip() == "---":
                linhas = linhas[j + 1:]
                break
    out: list[tuple[str, str]] = []
    buf: list[str] = []
    em_codigo = em_tabela = False
    em_comentario = False

    def descarrega():
        if buf:
            out.append(("paragrafo", _fecha(_limpar_inline(" ".join(buf)))))
            buf.clear()

    for bruta in linhas:
        s = bruta.strip()
        if em_comentario:
            em_comentario = "-->" not in s
            continue
        if s.startswith("<!--"):
            descarrega()
            em_comentario = "-->" not in s
            continue
        if s.startswith(("```", "~~~")):
            descarrega()
            if not em_codigo:
                out.append(("aviso", "Trecho de código omitido."))
            em_codigo = not em_codigo
            continue
        if em_codigo:
            continue
        if s.startswith("|"):
            descarrega()
            if not em_tabela:
                out.append(("aviso", "Tabela omitida."))
            em_tabela = True
            continue
        em_tabela = False
        if not s or re.fullmatch(r"[-*_=]{3,}", s):
            descarrega()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", s)
        if m:
            descarrega()
            out.append(("titulo", _fecha(_limpar_inline(m.group(2)))))
            continue
        s = re.sub(r"^>\s?(\[!\w+\]\s*)?", "", s)
        m = re.match(r"^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.*)", s)
        if m:
            descarrega()
            out.append(("item", _fecha(_limpar_inline(m.group(1)))))
            continue
        buf.append(s)
    descarrega()
    return [(t, x) for t, x in out if re.search(r"\w", x)]


def _quebrar(frase: str) -> list[str]:
    if len(frase) <= MAX_CHARS:
        return [frase]
    partes, atual = [], ""
    for pedaco in re.split(r"(?<=[,;:])\s+", frase):
        if atual and len(atual) + len(pedaco) + 1 > MAX_CHARS:
            partes.append(atual)
            atual = pedaco
        else:
            atual = f"{atual} {pedaco}".strip()
    if atual:
        partes.append(atual)
    # pedaco ainda grande (sem virgula): corta por palavras
    final = []
    for p in partes:
        while len(p) > MAX_CHARS:
            corte = p.rfind(" ", 0, MAX_CHARS)
            corte = corte if corte > 0 else MAX_CHARS
            final.append(p[:corte])
            p = p[corte:].strip()
        final.append(p)
    return final


def preparar(texto: str) -> list[Trecho]:
    """Texto/markdown -> trechos falaveis, com a pausa de cada um."""
    siglas, palavras = carregar_pronuncia()
    trechos: list[Trecho] = []
    for tipo, bloco in blocos_markdown(texto):
        frases = re.split(r"(?<=[.!?])\s+(?=[\"“(]?[A-ZÀ-Ý0-9])", bloco)
        falado = [normalizar_frase(f, siglas, palavras) for f in frases if f.strip()]
        juntos: list[str] = []
        for f in falado:
            for parte in _quebrar(f):
                if juntos and len(juntos[-1]) + len(parte) + 1 <= MAX_CHARS:
                    juntos[-1] += " " + parte
                else:
                    juntos.append(parte)
        for i, j in enumerate(juntos):
            ultimo = i == len(juntos) - 1
            trechos.append(Trecho(j, PAUSA[tipo] if ultimo else 0.12))
    return trechos
