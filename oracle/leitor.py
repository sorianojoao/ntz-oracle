"""Lê o texto que o jogo copia com Ctrl+C (ou Ctrl+Alt+C) em qualquer um dos 9 idiomas."""
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).resolve().parent / "idiomas"
IDIOMAS = ["pt", "en", "es", "fr", "de", "ru", "th", "ja", "ko"]
NUM = re.compile(r"[+\-\u2212]?(?:\d+(?:[.,]\d+)?|#)")
FAIXA = re.compile(r"(?<=\d)\([^()]*\)")
SEP = re.compile(r"^-{4,}$")
PROPS = {"BASE_SPIRIT": "spirit", "ENERGY_SHIELD": "es", "ARMOUR": "armour", "EVASION": "evasion"}


@dataclass
class Item:
    idioma: str
    nome: str
    base: str            # nome de referência em inglês
    base_local: str
    categoria: str
    nivel: int = 0
    req: dict = field(default_factory=dict)
    props: dict = field(default_factory=dict)
    mods: dict = field(default_factory=dict)      # atributo em inglês -> valor somado
    skill: str = ""
    skill_nivel: int = 0
    desconhecidos: list = field(default_factory=list)
    nao_identificado: bool = False
    corrompido: bool = False
    texto: str = ""
    unico: str = ""      # nome em inglês, se for único conhecido


class ErroItem(Exception):
    """codigo: 'nao_item' (ignorar), 'base' (item que não é equipamento conhecido)."""


def _limpa(t):
    return re.sub(r"\s+", " ", t.replace("\u3164", " ").replace("\u00a0", " ")).strip().casefold()


def _num(t):
    return float(t.replace("\u2212", "-").replace(",", "."))


def _chave(t):
    return NUM.sub("#", _limpa(t))


@lru_cache(None)
def carregar(lg):
    d = json.loads((PASTA / f"{lg}.json").read_text(encoding="utf8"))
    idx = {}
    rotulo = {}
    for texto, ref, neg in d["stats"]:
        rotulo.setdefault(ref, texto.replace("\u3164", "").strip())
        idx.setdefault(_chave(texto), []).append((ref, neg, [t[0] for t in _slots(texto)]))
    d["idx"], d["rotulo"] = idx, rotulo
    d["bases_ord"] = sorted(d["bases"], key=len, reverse=True)
    return d


def _slots(t):
    """[(literal ou '#', tem_menos)] para cada número/placeholder do modelo."""
    r = []
    for m in NUM.finditer(_limpa(t)):
        x = m[0]
        r.append(("#" if x.endswith("#") else x, x[0] in "-\u2212"))
    return r


def _casa(d, linha):
    nums = [m[0] for m in NUM.finditer(_limpa(linha))]
    melhor = None
    for ref, neg, slots in d["idx"].get(_chave(linha), []):
        if len(slots) != len(nums):
            continue
        if any(s != "#" and _num(s) != _num(n) for s, n in zip(slots, nums)):
            continue
        vals = [_num(n) for s, n in zip(slots, nums) if s == "#"]
        v = sum(vals) / len(vals) if vals else 1.0
        if neg:
            v = -abs(v)
        # Quando só o sinal separa as versões positiva e negativa, vale o sinal do texto.
        cand = (ref, v)
        if melhor is None or (melhor[2] and not neg):
            melhor = (*cand, neg)
    return melhor[:2] if melhor else None


def atributo(d, linha):
    linha = FAIXA.sub("", linha)
    un = d["s"].get("UNSCALABLE_VALUE")
    if un and linha.endswith(un):
        linha = linha[: -len(un)]
    r = _casa(d, linha)
    if not r:                                    # "(rune)", "(implicit)", "(runa)"...
        curta = re.sub(r"\s*[(（][^()（）]*[)）]\s*$", "", linha)
        if curta != linha:
            r = _casa(d, curta)
    return r


def detectar(texto):
    ini = texto.lstrip("\ufeff\r\n ").split("\n", 1)[0]
    for lg in IDIOMAS:
        if ini.startswith(carregar(lg)["s"]["ITEM_CLASS"].rstrip()):
            return lg
    return None


def ler(texto):
    texto = texto.replace("\r\n", "\n").strip("\ufeff\n ")
    lg = detectar(texto) if len(texto) < 20000 else None
    if not lg:
        raise ErroItem("nao_item")
    d = carregar(lg)
    s = d["s"]
    linhas = [l.strip() for l in texto.split("\n")]
    i = next((k for k, l in enumerate(linhas) if l.startswith(s["RARITY"].rstrip())), None)
    if i is None:
        raise ErroItem("nao_item")
    cab = []
    j = i + 1
    while j < len(linhas):
        l = linhas[j]
        if SEP.match(l):
            if cab:
                break
        elif l and l != s.get("CANNOT_USE_ITEM"):
            cab.append(l)
        j += 1
    if not cab:
        raise ErroItem("base")
    base = next((b for l in reversed(cab) for b in ([l] if l in d["bases"] else [])), None)
    if not base:
        alvo = cab[-1].casefold()
        base = next((b for b in d["bases_ord"] if b.casefold() in alvo), None)
    if not base:
        raise ErroItem("base")
    ref = d["bases"][base]
    it = Item(lg, cab[0], ref, base, d["cat"][ref], texto=texto)

    pular = [s[k].rstrip() for k in ("ITEM_LEVEL", "SOCKETS", "QUALITY", "PRICE_NOTE", "RUNIC_WARD", "BLOCK_CHANCE",
             "PHYSICAL_DAMAGE", "ELEMENTAL_DAMAGE", "LIGHTNING_DAMAGE", "COLD_DAMAGE", "FIRE_DAMAGE", "CRIT_CHANCE",
             "ATTACK_SPEED", "CHARM_SLOTS", "RELOAD_SPEED") if k in s]
    fixas = {s.get(k) for k in ("MIRRORED", "FRACTURED_ITEM", "SANCTIFIED")}
    unico = linhas[i].endswith(s.get("RARITY_UNIQUE", "\0"))
    if unico:
        it.unico = d["unicos"].get(cab[0], "")
    resto = linhas[j:]
    k = 0
    while k < len(resto):
        l = resto[k]
        k += 1
        if not l or SEP.match(l) or l[0] in "{(（" or l in fixas:
            continue
        if l == s.get("CORRUPTED"):
            it.corrompido = True
            continue
        if s.get("UNIDENTIFIED") and re.match(s["UNIDENTIFIED"], l):
            it.nao_identificado = True
            continue
        if l.startswith(s["REQUIRES"].rstrip()):
            m = re.match(s["REQUIRES_LINE"], re.sub(r"\s*\([^()]*\)", "", l))
            if m:
                g = m.groupdict()
                it.nivel = int(g["level"] or 0)
                it.req = {a: int(g[a]) for a in ("str", "dex", "int") if g.get(a)}
            continue
        if l.startswith(s["GRANTS_SKILL"].rstrip()):
            it.skill = l[len(s["GRANTS_SKILL"].rstrip()):].strip()
            n = re.search(r"\d+", it.skill)
            it.skill_nivel = int(n[0]) if n else 0
            continue
        prop = next((p for c, p in PROPS.items() if c in s and l.startswith(s[c].rstrip())
                     and re.match(r"\s*\d", l[len(s[c].rstrip()):])), None)
        if prop:
            it.props[prop] = _num(re.search(r"\d+(?:[.,]\d+)?", l)[0])
            continue
        if any(l.startswith(p) for p in pular):
            continue
        for n in (1, 2, 3):                      # alguns atributos ocupam mais de uma linha
            r = atributo(d, "\n".join([l] + resto[k: k + n - 1]))
            if r:
                it.mods[r[0]] = it.mods.get(r[0], 0) + r[1]
                k += n - 1
                break
        else:
            if not unico:
                it.desconhecidos.append(l)
    return it


def ler_negociavel(texto):
    """Moedas, runas, essências etc.: devolve (nome mostrado, nome em inglês, quantidade) ou None."""
    texto = texto.replace("\r\n", "\n").strip("\ufeff\n ")
    lg = detectar(texto) if len(texto) < 20000 else None
    if not lg:
        return None
    d, qtd = carregar(lg), 1
    linhas = [l.strip() for l in texto.split("\n")]
    fim = next((i for i, l in enumerate(linhas) if SEP.match(l)), len(linhas))
    nomes = {**d["outros"], **d["unicos"]}
    nome = next((l for l in linhas[1:fim] if l in nomes), None)
    if not nome:
        return None
    pilha = d["s"].get("STACK_SIZE", "\0").rstrip()
    for l in linhas:
        if l.startswith(pilha):
            n = re.match(r"[\d.,\s\u00a0\u202f]+", l[len(pilha):].split("/")[0])
            qtd = int(re.sub(r"\D", "", n[0]) or 1) if n else 1
    return nome, nomes[nome], qtd


def rotulo(ref, idioma):
    return carregar(idioma)["rotulo"].get(ref) or ref
