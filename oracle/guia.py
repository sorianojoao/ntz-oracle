"""Diz o que está fraco no personagem e monta a busca de cada peça no site oficial de trocas."""
import base64
import gzip
import json
import urllib.parse
from functools import lru_cache
from pathlib import Path

from . import avaliador as av

VIDA, MOV, ESP = "# to maximum Life", "#% increased Movement Speed", "# to Spirit"
CAOS, LAC = "# to Level of all Chaos Spell Skills", "# to Level of all Minion Skills"
DANO_M, DANO_C = "#% increased Spell Damage", "#% increased Chaos Damage"
ALIADOS = "Allies in your Presence deal #% increased Damage"
RES = "res"                                   # qualquer resistência elemental que esteja abaixo da meta
# Por peça, em ordem de importância: o primeiro é obrigatório na busca, dos outros basta um.
QUER = {"principal": [CAOS, DANO_C, DANO_M], "secundaria": [LAC, ESP, ALIADOS], "elmo": [LAC, VIDA, RES],
        "peitoral": [VIDA, ESP, RES], "luvas": [RES, VIDA], "botas": [MOV, VIDA, RES], "cinto": [VIDA, RES],
        "amuleto": [LAC, ESP, VIDA, RES], "anel1": [RES, VIDA], "anel2": [RES, VIDA]}
CATEGORIA = {"principal": "weapon.wand", "secundaria": "weapon.sceptre", "elmo": "armour.helmet", "peitoral": "armour.chest",
             "luvas": "armour.gloves", "botas": "armour.boots", "cinto": "accessory.belt", "amuleto": "accessory.amulet",
             "anel1": "accessory.ring", "anel2": "accessory.ring"}
TIPO = {"principal": "Withered Wand", "secundaria": "Rattling Sceptre"}
PADRAO = {"quer": QUER, "categoria": CATEGORIA, "tipo": TIPO}
ELEM = ("fogo", "gelo", "raio")
PSEUDO = {"fogo": "pseudo.pseudo_total_fire_resistance", "gelo": "pseudo.pseudo_total_cold_resistance",
          "raio": "pseudo.pseudo_total_lightning_resistance"}


def configurar(cfg=None):
    """Troca o que se procura em cada peça conforme a build; sem nada, volta para a build padrão."""
    global QUER, CATEGORIA, TIPO
    cfg = cfg or PADRAO
    QUER, CATEGORIA, TIPO = cfg["quer"], {**PADRAO["categoria"], **cfg["categoria"]}, cfg["tipo"]


def de_nivel(q):
    return q.startswith("# to Level of all")


@lru_cache(None)
def ids():
    return json.loads((Path(__file__).parent / "trade.json").read_text(encoding="utf8"))


def meta_res(nivel):
    """Meta por elemento. O teto do jogo é 75; o valor da campanha é uma referência nossa."""
    return 30 if nivel < 45 else 50 if nivel < 65 else 75


def minimo(ref, nivel):
    if ref == VIDA:
        return 20 if nivel < 20 else 30 if nivel < 40 else 50
    if ref == MOV:
        return 10 if nivel < 16 else 15 if nivel < 33 else 20
    if de_nivel(ref):
        return 1
    return {ESP: 15, DANO_M: 20, DANO_C: 20, ALIADOS: 15}.get(ref, 12)


def res_fracas(perso):
    m = meta_res(perso["nivel"])
    return sorted((e for e in ELEM if perso.get(e, 0) < m), key=lambda e: perso.get(e, 0))


def culpados(equipados):
    """Peças que TIRAM resistência elemental: [(slot, item, {elemento: valor})]."""
    r = []
    for s, it in equipados.items():
        t = av.totais(it)
        neg = {e: t[av.REF_RES[e]] for e in ELEM if t.get(av.REF_RES[e], 0) < 0}
        if neg:
            r.append((s, it, neg))
    return r


def falta_no_item(slot, it, perso):
    """O que a peça deveria ter e não tem. Sem peça cadastrada, é a lista inteira."""
    t = av.totais(it) if it else {}
    fracas, r = res_fracas(perso), []
    for q in QUER[slot]:
        if q == RES:
            if fracas and not any(t.get(av.REF_RES[e], 0) >= minimo(RES, perso["nivel"]) for e in fracas):
                r.append(q)
        elif t.get(q, 0) < minimo(q, perso["nivel"]):
            r.append(q)
    return r


def prioridade(perso, equipados):
    """[(slot, faltas, cadastrada)], da peça que mais ajuda agora para a que menos ajuda."""
    ruins = culpados(equipados)
    urgente = any(perso.get(e, 0) < 0 for e in ELEM)
    r = []
    for s in (s for s in av.SLOTS if s in QUER):
        f = falta_no_item(s, equipados.get(s), perso)
        # Parte do que a peça deveria ter e não tem (o primeiro da lista vale mais).
        peso = lambda qs: sum(3 if q == QUER[s][0] else 1 for q in qs)
        nota = 5 * peso(f) / peso(QUER[s])
        if urgente and RES in f and QUER[s][0] == RES:
            nota += 4                             # resistência negativa: anel e luva consertam primeiro
        if any(x[0] == s for x in ruins):
            nota += 6                             # tira resistência: trocar já melhora
        r.append((nota if s in equipados else nota - 0.5, s, f))
    r.sort(key=lambda x: -x[0])
    return [(s, f, s in equipados) for _, s, f in r]


def _trecho(alvo, outros):
    """O menor pedaço do texto que só aparece neste atributo (ou em versões dele)."""
    resto = alvo.partition(" ")[2]               # "resistência a dano de fogo não é afetada..." também é versão de "à resistência a dano de fogo"
    nucleo = resto if len(resto) >= 12 else alvo
    for n in range(5, len(alvo)):
        for i in range(len(alvo) - n + 1):
            t = alvo[i:i + n]
            if t == t.strip() and not any(t in o and nucleo not in o for o in outros):
                return t
    return alvo


def busca_vendedor(perso, idioma, limite=50):
    """Texto para a caixa de busca do vendedor e do baú: acende os itens com o que falta na build, no idioma do jogo.
    Os guias divergem sobre o limite da caixa (50 ou 250 letras); com 50 serve nos dois casos."""
    from . import leitor
    rot = leitor.carregar(idioma)["rotulo"]
    limpo = lambda t: max(t.replace("%", "#").replace("+", "#").replace("\n", "#").split("#"), key=len).strip().casefold()
    refs = [av.REF_RES[e] for e in res_fracas(perso)] + [MOV]
    refs += [q for s in ("principal", "secundaria", "amuleto") for q in QUER.get(s, []) if q != RES and de_nivel(q)] + [VIDA]
    outros, usados, tam = [t.casefold() for t in rot.values()], [], 2
    for q in dict.fromkeys(refs):
        t = _trecho(limpo(rot[q]), outros) if q in rot else ""
        if t and not set('"|()[].*+?!\\') & set(t) and tam + len(t) + bool(usados) <= limite:
            tam += len(t) + bool(usados)
            usados.append(t)
    return '"' + "|".join(usados) + '"' if usados else ""


DE_CATEGORIA = {"Wand": "weapon.wand", "Staff": "weapon.staff", "Sceptre": "weapon.sceptre", "Focus": "armour.focus", "Helmet": "armour.helmet",
                "Body Armour": "armour.chest", "Gloves": "armour.gloves", "Boots": "armour.boots", "Belt": "accessory.belt",
                "Amulet": "accessory.amulet", "Ring": "accessory.ring"}


def _link(q, liga):
    bruto = gzip.compress(json.dumps(q, separators=(",", ":")).encode(), mtime=0)
    return (f"https://www.pathofexile.com/trade2/search/poe2/{urllib.parse.quote(liga)}/"
            + base64.urlsafe_b64encode(bruto).decode().rstrip("="))


def parecidos(it, liga):
    """Link com itens parecidos à venda, do mais barato ao mais caro: é assim que se descobre o preço de um raro.
    Pede quase todos os atributos do item, com pelo menos 80% do valor. None se ele não tem atributo que o site conheça."""
    t = av.totais(it)
    f = [{"id": i, "value": {"min": int(v * 0.8) if v >= 5 else v}} for ref, v in t.items() if v > 0
         for i in ([PSEUDO[e] for e in ELEM if av.REF_RES[e] == ref] or ids().get(ref, [])[:1])]
    if not f:
        return None
    q = {"status": {"option": "available"}, "sort": {"price": "asc"},
         "stats": [{"type": "count", "value": {"min": len(f) - (len(f) > 2) - (len(f) > 4)}, "filters": f}],
         "filters": {"type_filters": {"filters": {"rarity": {"option": "nonunique"}}}}}
    if it.categoria in DE_CATEGORIA:
        q["filters"]["type_filters"]["filters"]["category"] = {"option": DE_CATEGORIA[it.categoria]}
    else:
        q["type"] = it.base
    return _link(q, liga)


def busca(slot, it, perso, liga, orcamento=7):
    """Link do site oficial, só com itens que dá para usar agora e que cabem no bolso."""
    nv, t = perso["nivel"], av.totais(it) if it else {}

    def filtro(q):
        m = minimo(q, nv)
        if de_nivel(q):
            m = max(m, int(t.get(q, 0)) + 1)      # tem que ser melhor que o atual
        elif t.get(q, 0) >= m:
            m = int(t[q]) + 1
        return [{"id": i, "value": {"min": m}} for i in ids()[q][:1]]
    fracas = res_fracas(perso) or list(ELEM)
    res = [{"id": PSEUDO[e], "value": {"min": minimo(RES, nv)}} for e in fracas[:2]]
    primeiro, resto = QUER[slot][0], QUER[slot][1:]
    grupos = [{"type": "count", "value": {"min": 1}, "filters": res} if primeiro == RES
              else {"type": "and", "filters": filtro(primeiro)}]
    outros = [f for q in resto for f in (res if q == RES else filtro(q))]
    if not (de_nivel(primeiro) and t.get(primeiro)):   # subir o nível já é a melhora; pedir mais zera a busca
        grupos.append({"type": "count", "value": {"min": 1}, "filters": outros})
    req = {"lvl": {"max": nv}}
    if CATEGORIA[slot].startswith("armour"):     # joia, varinha e cetro da build só pedem nível: o site esconderia todos
        req |= {a: {"max": perso[a]} for a in ("str", "dex", "int")}
    filtros = {"type_filters": {"filters": {"category": {"option": CATEGORIA[slot]}, "rarity": {"option": "nonunique"}}},
               "req_filters": {"filters": req},
               "trade_filters": {"filters": {"price": {"max": orcamento}}}}
    q = {"status": {"option": "available"}, "stats": grupos, "filters": filtros}
    if slot in TIPO:
        q["type"] = TIPO[slot]
    return _link(q, liga)
