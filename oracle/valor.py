"""Quanto pedem por um item raro parecido, calculado no computador do jogador.

Usa os modelos que o projeto StashSage (MIT) treina com os anúncios públicos e publica no GitHub a cada poucos dias.
O programa só baixa o arquivo do tipo da peça: o item não sai do computador e o site de trade não é consultado.
A preparação do item segue a do StashSage, para o modelo receber os números do jeito que aprendeu.
"""
import io
import json
import pickle
import re
import struct
import time
import urllib.request
from functools import lru_cache
from math import expm1

from . import builds, leitor
from .pastas import DADOS, VERSAO

FONTE = "https://github.com/rheinze08/StashSage/releases/latest/download/"
PASTA = DADOS / "valor"
VALIDADE = 24 * 3600
LIMITE = 40_000_000
CATEGORIAS = {
    "Amulet": "amulet", "Belt": "belt", "Ring": "ring", "Quiver": "quiver", "Wand": "wand", "Staff": "staff", "Sceptre": "sceptre",
    "Bow": "bow", "Crossbow": "crossbow", "Dagger": "dagger", "Spear": "spear", "Talisman": "talisman", "TrapTool": "trap",
    "Warstaff": "quarterstaff", "One Hand Mace": "mace_one_hand_mace", "Two Hand Mace": "mace_two_hand_mace",
    "One Hand Sword": "sword_one_hand_sword", "Two Hand Sword": "sword_two_hand_sword", "Body Armour": "body_armour",
    "Boots": "boots", "Gloves": "gloves", "Helmet": "helmet", "Focus": "focus", "Shield": "shield", "CrestShield": "shield",
    "Targe": "shield", "Buckler": "buckler"}
DEFESA = {"body_armour", "boots", "gloves", "helmet", "focus", "shield", "buckler"}
ATAQUE = {"bow", "crossbow", "dagger", "spear", "talisman", "trap", "quarterstaff", "mace_one_hand_mace", "mace_two_hand_mace",
          "sword_one_hand_sword", "sword_two_hand_sword"}
ENCAIXES = {"body_armour": 2, "staff": 2, "bow": 2, "crossbow": 2, "mace_one_hand_mace": 1, "mace_two_hand_mace": 2,
            "sword_one_hand_sword": 1, "sword_two_hand_sword": 2, "dagger": 1, "trap": 2, "quarterstaff": 2, "spear": 2,
            "talisman": 2, "boots": 1, "gloves": 1, "helmet": 1, "focus": 1, "shield": 1, "wand": 1, "sceptre": 1}
PCT_DEFESA = {"#% increased " + x for x in ("armour", "armour and energy shield", "armour and evasion", "energy shield",
              "evasion and energy shield", "evasion rating", "armour, evasion and energy shield")}
FIXA_DEFESA = {"# to armour", "# to evasion rating", "# to maximum energy shield"}
TIPOS = ("physical", "fire", "cold", "lightning", "chaos")
JA_NO_DPS = {"#% increased physical damage", "#% increased attack speed", "#% to critical hit chance",
             *(f"adds # to # {x} damage" for x in TIPOS)}
# Metade dos anúncios fica entre estas partes do valor calculado (187 mil anúncios de 9 tipos de peça, dezembro de 2026).
FAIXAS = ((15, .19, 1.3), (40, .24, 1.7), (100, .33, 2.5), (300, .43, 2.5), (1000, .49, 3.6), (3000, .81, 2.75),
          (10000, .7, 2.3), (float("inf"), .73, 1.6))


JOIAS = {a + b for a in ("", "Time-Lost ") for b in ("Sapphire", "Emerald", "Ruby", "Diamond")}


class ErroValor(Exception):
    pass


def joia(texto):
    """Joia rara como Item, ou None. O leitor só conhece o que se veste."""
    texto = texto.replace("\r\n", "\n").strip("\ufeff\n ")
    lg = leitor.detectar(texto) if len(texto) < 20000 else None
    if not lg:
        return None
    d, linhas = leitor.carregar(lg), [l.strip() for l in texto.split("\n")]
    s, topo = d["s"], linhas[: next((i for i, l in enumerate(linhas) if leitor.SEP.match(l)), len(linhas))]
    local = next((l for l in reversed(topo) if d["outros"].get(l) in JOIAS), None)
    if not local or s["RARITY"].rstrip() + s.get("RARITY_RARE", "\0") not in [re.sub(r"([:：])\s+", r"\1", l) for l in topo]:
        return None
    return leitor.Item(lg, topo[-2], d["outros"][local], local, "Jewel", raridade="raro", texto=texto)


# ---------- o item em números ----------
def _num(t):
    m = re.search(r"\d+(?:[.,]\d+)?", t)
    return float(m[0].replace(",", ".")) if m else 0.0


def separar(linha):
    """"Adds 5 to 9 Fire Damage" -> ("adds # to # fire damage", 7.0). Sem número, vale 1."""
    t = re.sub(r"^\+\s*", "", linha.lower().strip())
    metros = re.compile(r"\b\d+(?:\.\d+)?\s*(?:-\s*\d+(?:\.\d+)?)?\s*m\b")
    n = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", metros.sub("", t))]
    p, fim = "", 0
    for m in metros.finditer(t):                 # distância em metros faz parte do nome do atributo
        p += re.sub(r"\d+(?:\.\d+)?", "#", t[fim: m.start()]) + m[0]
        fim = m.end()
    p += re.sub(r"\d+(?:\.\d+)?", "#", t[fim:])
    return re.sub(r"\s+", " ", p).strip(), (n[0] + n[-1]) / 2 if n else 1.0


def dobrar(linha):
    """"+9% to Fire and Cold Resistances" vira duas linhas."""
    for grupo, fim, novo in (("strength|dexterity|intelligence", "", ""), ("cold|fire|lightning|chaos", r"\s+resistances?", " resistance")):
        m = re.search(rf"\bto\s+({grupo})\s+and\s+({grupo}){fim}\b", linha, re.I)
        if m and m[1].lower() != m[2].lower():
            return [linha[: m.start()] + "to " + m[i] + novo + linha[m.end():] for i in (1, 2)]
    return [linha]


def _topo(it):
    """Números do topo da peça, já com qualidade e runas, como o jogo mostra."""
    s, r = leitor.carregar(it.idioma)["s"], {"dano": {}, "partes": []}
    nomes = {"PHYSICAL_DAMAGE": "physical", "FIRE_DAMAGE": "fire", "COLD_DAMAGE": "cold", "LIGHTNING_DAMAGE": "lightning", "CHAOS_DAMAGE": "chaos"}
    for l in it.texto.split("\n"):
        l = l.strip()
        for k in ("ARMOUR", "EVASION", "ENERGY_SHIELD", "BLOCK_CHANCE", "CRIT_CHANCE", "ATTACK_SPEED", "SOCKETS", "ELEMENTAL_DAMAGE", *nomes):
            c = s.get(k, "\0").rstrip()
            if not c.endswith((":", "：")) or not l.startswith(c):
                continue
            v = l[len(c):]
            faixas = [(float(a) + float(b)) / 2 for a, b in re.findall(r"(\d+)\s*[-\u2013]\s*(\d+)", v)]
            if k == "SOCKETS":
                r[k] = v.upper().count("S")
            elif k in nomes:
                r["dano"][nomes[k]] = sum(faixas)
            elif k == "ELEMENTAL_DAMAGE":
                r["partes"] = faixas
            else:
                r.setdefault(k, _num(v))
            break
    return r


def _habilidade(it):
    """Habilidade que a peça dá, com o nome em inglês."""
    if not it.skill:
        return None
    if it.idioma == "en":
        return separar(it.skill)
    alvo = it.skill.casefold()
    achou = max((g for g in builds.dados()["gemas"].values() if g[0] and g[0].replace(": {0}", "").casefold() in alvo),
                key=lambda g: len(g[0]), default=None)
    return ("level # " + achou[1].replace(": {0}", "").lower(), float(it.skill_nivel or 1)) if achou else None


def preparar(it):
    """(nome do modelo, {coluna: valor}, {coluna: atributo}) ou None se este tipo de peça não tem preço calculado."""
    cat = it.base.lower().replace(" ", "_") if it.base in JOIAS else CATEGORIAS.get(it.categoria)
    if not cat or it.raridade != "raro" or it.nao_identificado:
        return None
    linhas, qual, _ = leitor.linhas_em_ingles(it)
    topo, mods, runas = _topo(it), [], []
    for tipo, texto, ref in linhas:
        for l in texto.split("\n"):
            for x in dobrar(l):
                (runas if tipo == "runa" else mods).append((*separar(x), ref))
    hab = _habilidade(it)
    if hab and cat not in ("shield", "buckler"):
        mods.append((*hab, "skill"))
    x, origem, fora, seg = {}, {}, set(), ""
    if cat in ENCAIXES:
        x["extra_sockets"] = max(0, topo.get("SOCKETS", 0) - ENCAIXES[cat])
    if cat == "belt":
        x["has # charm slots"] = max([1] + [int(v) for p, v, _ in mods if "charm slot" in p])
    if cat in DEFESA:
        fora = PCT_DEFESA | FIXA_DEFESA | ({"#% increased block chance"} if cat in ("shield", "buckler") else set())
        em = max([v for p, v, _ in mods if p in PCT_DEFESA], default=0)
        rm = next((v for p, v, _ in runas if p == "#% increased armour, evasion and energy shield"), 0)
        fator = (1 + em / 100) / ((1 + qual / 100) * (1 + (em + rm) / 100))
        for k, c in (("ARMOUR", "ar"), ("EVASION", "ev"), ("ENERGY_SHIELD", "es")):
            x[c + "_norm"] = topo.get(k, 0) * fator
        if cat in ("shield", "buckler"):
            x["block_norm"] = topo.get("BLOCK_CHANCE", 0)
        tem = [c for c in ("ar", "ev", "es") if x[c + "_norm"]]
        if not tem:
            return None
        seg = "_all_three" if len(tem) == 3 else "_" + "_".join(tem) + "_only"
    elif cat in ATAQUE:
        fora, dano = JA_NO_DPS, dict(topo["dano"])
        if topo["partes"]:                       # "Dano Elemental: 5-9, 3-6" não diz qual é qual: vale a ordem dos atributos
            eles = [e for e in TIPOS[1:4] if any(p == f"adds # to # {e} damage" for p, _, _ in mods + runas)]
            for n, v in enumerate(topo["partes"]):
                e = eles[n] if n < len(eles) else "fire"
                dano[e] = dano.get(e, 0) + v
        pct = sum(v for p, v, _ in runas if p == "#% increased physical damage")
        for e in TIPOS:
            v = dano.get(e, 0)
            v = v / ((1 + qual / 100) * (1 + pct / 100)) if e == "physical" else v
            v -= sum(q for p, q, _ in runas if p == f"adds # to # {e} damage")
            x["dps_" + e] = max(0, v) * topo.get("ATTACK_SPEED", 0)
        x["dps_total"] = sum(x["dps_" + e] for e in TIPOS)
        x["crit_chance"] = topo.get("CRIT_CHANCE", 0)
    for p, v, l in mods:
        if p in fora or "charm slot" in p:
            continue
        x[p] = x.get(p, 0) + v
        origem[p] = l
    return cat + seg, x, origem


# ---------- o modelo ----------
class _Peca:
    """Recebe qualquer objeto do arquivo sem executar nada do que ele pede."""
    def __init__(self, *a, **k):
        self.a = a

    def __call__(self, *a, **k):
        return _Peca(*a)

    def __setstate__(self, e):
        self.e = e


class _Leitor(pickle.Unpickler):
    def find_class(self, modulo, nome):
        return bytearray if (modulo, nome) == ("builtins", "bytearray") else type(nome, (_Peca,), {"_nome": nome})


def _vetor(o):
    dados = o.e[-1]
    return list(struct.unpack(f"<{len(dados) // 8}d", dados)) if isinstance(dados, (bytes, bytearray)) else list(dados)


FORMATO = {"i": "b", "U": "B", "I": "h", "u": "H", "l": "i", "m": "I", "L": "q", "M": "Q", "d": "f", "D": "d"}


def _ubjson(b):
    """Lê o formato binário em que o XGBoost guarda as árvores."""
    i = 0

    def num(t):
        nonlocal i
        f = ">" + FORMATO[t]
        i += struct.calcsize(f)
        return struct.unpack_from(f, b, i - struct.calcsize(f))[0]

    def letra():
        nonlocal i
        i += 1
        return chr(b[i - 1])

    def texto():
        nonlocal i
        n = num(letra())
        i += n
        return bytes(b[i - n: i]).decode()

    def valor(t):
        nonlocal i
        if t == "{":
            d = {}
            while chr(b[i]) != "}":
                k = texto()
                d[k] = valor(letra())
            i += 1
            return d
        if t == "[":
            tipo = n = None
            if chr(b[i]) == "$":
                i += 1
                tipo = letra()
            if chr(b[i]) == "#":
                i += 1
                n = num(letra())
            if tipo:
                f = f">{n}{FORMATO[tipo]}"
                i += struct.calcsize(f)
                return struct.unpack_from(f, b, i - struct.calcsize(f))
            if n is not None:
                return [valor(letra()) for _ in range(n)]
            r = []
            while chr(b[i]) != "]":
                r.append(valor(letra()))
            i += 1
            return r
        return texto() if t == "S" else letra() if t == "C" else t == "T" if t in "TF" else None if t in "ZN" else num(t)
    return valor(letra())


class Modelo:
    def __init__(self, dados):
        d = _Leitor(io.BytesIO(dados)).load()
        passos = dict(d["model_pipeline"].e["steps"])
        esc, reg = passos["scaler"].e, passos["model"].e
        self.colunas = [str(c).lower() for c in d["feature_cols"]]
        self.media = _vetor(esc["mean_"]) if esc.get("with_mean", True) else [0.0] * len(self.colunas)
        self.escala = _vetor(esc["scale_"]) if esc.get("with_std", True) else [1.0] * len(self.colunas)
        cru = next(v for v in reg["base_estimator_"].e["_Booster"].e.values() if isinstance(v, (bytes, bytearray)))
        x = _ubjson(cru)
        x = x.get("Model", x)["learner"]
        g = x["gradient_booster"]
        if x["objective"]["name"] != "reg:squarederror" or g["name"] != "gbtree" or not reg.get("_log_target_", reg.get("log_target")):
            raise ErroValor("formato")
        self.base = float(x["learner_model_param"]["base_score"].strip("[]"))
        self.arvores = [(t["left_children"], t["right_children"], t["split_indices"], t["split_conditions"]) for t in g["model"]["trees"]]
        num = lambda k, p: float(reg[k].a[-1] and struct.unpack("<d", reg[k].a[-1])[0]) if isinstance(reg.get(k), _Peca) else p if reg.get(k) is None else float(reg[k])
        self.lo, self.hi = num("_lo_", float("-inf")), num("_hi_", float("inf"))
        if not len(self.colunas) == len(self.media) == len(self.escala) or not self.arvores:
            raise ErroValor("formato")

    def prever(self, x):
        """Valor em Exalted."""
        f = struct.Struct(f"<{len(self.colunas)}f")          # o modelo compara números de 32 bits
        v = f.unpack(f.pack(*((round(x.get(c, 0.0), 4) - m) / e for c, m, e in zip(self.colunas, self.media, self.escala))))
        soma = self.base
        for esq, dir_, col, corte in self.arvores:
            n = 0
            while esq[n] != -1:
                n = esq[n] if v[col[n]] < corte[n] else dir_[n]
            soma += corte[n]
        return max(0.0, expm1(min(max(soma, self.lo), self.hi)))


def _baixar(nome):
    req = urllib.request.Request(FONTE + nome, headers={"User-Agent": f"ntz-oracle/{VERSAO}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        dados = r.read(LIMITE + 1)
    if len(dados) > LIMITE:
        raise ErroValor("formato")
    return dados


def arquivo(nome):
    """Do computador, se for de hoje; senão baixa. Sem internet, vale o último."""
    arq = PASTA / nome
    if arq.exists() and time.time() - arq.stat().st_mtime < VALIDADE:
        return arq
    try:
        dados = _baixar(nome)
    except OSError as e:
        if not arq.exists() or getattr(e, "code", 0) == 404:
            raise ErroValor("rede") from e
        return arq
    PASTA.mkdir(parents=True, exist_ok=True)
    novo = arq.with_suffix(".novo")
    novo.write_bytes(dados)
    novo.replace(arq)
    return arq


@lru_cache(4)
def _modelo(arq, _data):
    return Modelo(arq.read_bytes())


def faixa(v):
    return next((v * a, v * b) for teto, a, b in FAIXAS if v < teto)


def estimar(it, liga):
    """{"ex", "de", "ate", "pesam": [(atributo, parte do valor)], "fora": n, "quando"}; ErroValor se não der."""
    pronto = preparar(it)
    if not pronto:
        raise ErroValor("tipo")
    nome, x, origem = pronto
    try:
        id_ = json.loads(arquivo("bundled_league.json").read_bytes())["id"]
        if not re.fullmatch(r"[\w\-]+", id_):
            raise ErroValor("formato")
        conj = json.loads(arquivo(id_ + "__model_set.json").read_bytes())
        if conj["league"].casefold() != liga.casefold():
            raise ErroValor("liga")
        arq = arquivo(f"{id_}__super_models__{nome}_xgb_model.pkl")
        m = _modelo(arq, arq.stat().st_mtime)
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, StopIteration, struct.error, pickle.UnpicklingError, EOFError) as e:
        raise ErroValor("formato") from e
    v = m.prever(x)
    pesam = []
    for c, ref in origem.items():
        if c in m.colunas:
            sem = m.prever({k: q for k, q in x.items() if k != c})
            if v and (v - sem) / v >= .15:
                pesam.append((ref, 1 - sem / v))
    de, ate = faixa(v)
    return {"ex": v, "de": de, "ate": ate, "pesam": sorted(pesam, key=lambda p: -p[1])[:3],
            "fora": [origem[c] for c in origem if c not in m.colunas and origem[c] != "skill"], "quando": conj.get("trained_at", "")[:10]}
