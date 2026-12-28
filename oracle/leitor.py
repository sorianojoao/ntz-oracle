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
    raridade: str = ""   # "magico" | "raro" | "" (outras)
    afixos: list = field(default_factory=list)    # [("p" | "s", nível, [linhas])], do texto detalhado; nível 1 é o melhor
    dps: dict = field(default_factory=dict)       # armas de ataque: {"fisico", "elemental", "total"}


VAGAS = {"magico": 1, "raro": 3}                 # prefixos e sufixos que cabem em cada raridade
DANOS = ("PHYSICAL_DAMAGE", "ELEMENTAL_DAMAGE", "FIRE_DAMAGE", "COLD_DAMAGE", "LIGHTNING_DAMAGE")


def vagas(it):
    """(prefixos, sufixos) livres, ou None quando o texto não diz ou o item não aceita mais nada."""
    if it.corrompido or it.nao_identificado or not it.afixos or it.raridade not in VAGAS:
        return None
    n = VAGAS[it.raridade]
    return tuple(max(0, n - sum(a[0] == t for a in it.afixos)) for t in "ps")


def _afixo(s, linha):
    """("p" | "s", nível) da linha "{ Modificador de Prefixo "Caótico"(Nível: 4) }", ou None."""
    l = _limpa(linha.split('"')[0])
    for tipo, chaves in (("p", ("PREFIX_MODIFIER", "VEILED_PREFIX")), ("s", ("SUFFIX_MODIFIER", "VEILED_SUFFIX"))):
        if any(s.get(k) and _limpa(s[k]).split(" :")[0] in l for k in chaves):
            m = s.get("TIER") and re.search(re.escape(_limpa(s["TIER"])) + r"\s*(\d+)", _limpa(linha))
            return tipo, int(m[1]) if m else 0
    return None


def _dps(s, linhas):
    """Dano por segundo mostrado no topo da arma. Vazio em cajado, varinha e outras que não atacam."""
    vel, soma = 0, {"fisico": 0, "elemental": 0}
    for l in linhas:
        if s.get("ATTACK_SPEED") and l.startswith(s["ATTACK_SPEED"].rstrip()):
            m = re.search(r"\d+(?:[.,]\d+)?", l[len(s["ATTACK_SPEED"].rstrip()):])
            vel = _num(m[0]) if m else 0
        k = next((k for k in DANOS if s.get(k) and l.startswith(s[k].rstrip())), None)
        if k:
            faixas = re.findall(r"(\d+)\s*[-\u2013]\s*(\d+)", l[len(s[k].rstrip()):])
            soma["fisico" if k == DANOS[0] else "elemental"] += sum((int(a) + int(b)) / 2 for a, b in faixas)
    r = {k: v * vel for k, v in soma.items()}
    total = sum(r.values())
    return {**r, "total": total} if total else {}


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


def _casa(d, linha, cru=False):
    """(atributo, valor); cru: (atributo, negativo, [números do texto])."""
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
            crus = (ref, bool(neg), [n for s, n in zip(slots, nums) if s == "#"])
    if cru:
        return crus if melhor else None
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
    raro = linhas[i][len(s["RARITY"].rstrip()):].strip()
    it.raridade = {s.get("RARITY_MAGIC"): "magico", s.get("RARITY_RARE"): "raro"}.get(raro, "")
    resto = linhas[j:]
    it.dps = _dps(s, resto)
    k, dono = 0, None                            # dono: o prefixo ou sufixo a que as próximas linhas pertencem
    while k < len(resto):
        l = resto[k]
        k += 1
        if l and l[0] == "{" or SEP.match(l):
            a = _afixo(s, l) if l[0] == "{" else None
            dono = (*a, []) if a else None
            if a:
                it.afixos.append(dono)
            continue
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
                if dono:
                    dono[2].append(FAIXA.sub("", " ".join([l] + resto[k: k + n - 1])).replace("\u3164", "").strip())
                k += n - 1
                break
        else:
            if not unico:
                it.desconhecidos.append(l)
    return it


@lru_cache(None)
def _modelos():
    """{(atributo, negativo): [textos em inglês do jogo]}: "# additional Arrows" e "an additional Arrow" são o mesmo atributo."""
    r = {}
    for texto, ref, neg in carregar("en")["stats"]:
        r.setdefault((ref, bool(neg)), []).append(texto.replace("\u3164", "").strip())
    return r


def _modelo_en(ref, neg, nums, linha):
    """O texto em inglês com a mesma quantidade de números; se a linha já é inglesa, o que tem as mesmas palavras."""
    ts = _modelos().get((ref, neg)) or _modelos().get((ref, False)) or [ref]
    if [_num(v) for v in nums] == [1]:           # alguns idiomas escrevem "1" onde o inglês diz "an additional"
        um = next((x for x in ts if "#" not in x and re.search(r"\b(an?|1)\b", x)), None)
        if um:
            return um
    return min(ts, key=lambda x: (_chave(x) != _chave(linha), x.count("#") != len(nums)))


RUNA = re.compile(r"[(（][^()（）]*(?:run[ea]|рун|ルーン|룬|รูน)[^()（）]*[)）]\s*$", re.I)


def linhas_em_ingles(it):
    """([(tipo, texto em inglês com os números do item, atributo)], qualidade, nível do item); tipo: "fixo", "runa" ou "mod"."""
    d, linhas = carregar(it.idioma), [l.strip() for l in it.texto.replace("\r\n", "\n").split("\n")]
    s, r_, k, implicito = d["s"], [], 0, False
    pular = [v.rstrip() for c, v in s.items() if v.rstrip().endswith((":", "："))]
    ini = next((i for i, l in enumerate(linhas) if SEP.match(l)), 0)
    qual, nivel = 0, 0
    for l in linhas:
        for c in ("QUALITY", "ITEM_LEVEL"):
            if s.get(c) and l.startswith(s[c].rstrip()):
                m = re.search(r"\d+", l[len(s[c].rstrip()):])
                qual, nivel = (int(m[0]), nivel) if m and c == "QUALITY" else (qual, int(m[0]) if m else 0)
    linhas = linhas[ini:]
    while k < len(linhas):
        l = linhas[k]
        k += 1
        if l.startswith("{"):
            implicito = bool(s.get("IMPLICIT_MODIFIER")) and s["IMPLICIT_MODIFIER"].casefold() in l.casefold()
            continue
        if not l or SEP.match(l) or l[0] in "(（" or any(l.startswith(p) for p in pular):
            continue
        for n in (1, 2, 3):
            bloco = FAIXA.sub("", "\n".join([l] + linhas[k: k + n - 1]))
            marca = re.search(r"\((implicit|rune|enchant)\)\s*$", bloco)
            curto = re.sub(r"\s*[(（][^()（）]*[)）]\s*$", "", bloco)
            for x in dict.fromkeys((bloco, curto)):
                r = _casa(d, x, True)
                if r:
                    break
            if r:
                ref, neg, nums = r
                modelo = _modelo_en(ref, neg, nums, x)
                nums = iter([f"{abs(_num(v)):g}" if neg else f"{_num(v):g}" for v in nums])
                texto = re.sub(r"([+\-]?)#", lambda m: (lambda v: ("+" if m[1] == "+" and v[0] != "-" else "") + v)(next(nums, "1")),
                               modelo)
                texto = re.sub(r"(?m)^(\d[\d.]*%?) to (?!\d)", r"+\1 to ", texto)       # o motor só entende "+19 to maximum Mana"
                r_.append(("runa" if RUNA.search(bloco) else "fixo" if implicito or marca and marca[1] == "implicit" else "mod", texto, ref))
                k += n - 1
                break
    return r_, qual, nivel


def em_ingles(it):
    """O item no texto que o Path of Building entende."""
    linhas, qual, nivel = linhas_em_ingles(it)
    fixos, mods = [x for t, x, _ in linhas if t == "fixo"], [x for t, x, _ in linhas if t != "fixo"]
    rar = "UNIQUE" if it.unico else {"raro": "RARE", "magico": "MAGIC"}.get(it.raridade, "RARE" if mods else "NORMAL")
    cab = [f"Rarity: {rar}"] + ([it.base] if rar in ("MAGIC", "NORMAL") else [it.unico or "NTZ", it.base])
    return "\n".join(cab + [f"Item Level: {nivel or 1}", f"Quality: {qual}", f"LevelReq: {it.nivel}", f"Implicits: {len(fixos)}"]
                     + "\n".join(fixos + mods).split("\n") + (["Corrupted"] if it.corrompido else [])).replace("\n\n", "\n")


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
