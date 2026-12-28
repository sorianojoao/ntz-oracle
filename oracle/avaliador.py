"""Compara um item copiado com o que o personagem usa."""
import re
from dataclasses import dataclass, field

SLOTS = ["principal", "secundaria", "elmo", "peitoral", "luvas", "botas", "cinto", "amuleto", "anel1", "anel2"]
DUAS_MAOS = {"Staff", "Warstaff", "Bow", "Crossbow", "Two Hand Axe", "Two Hand Mace", "Two Hand Sword"}
SECUNDARIA = {"Sceptre", "Focus", "Shield", "Buckler", "CrestShield", "Targe", "Quiver"}
ARMADURA = {"Helmet": "elmo", "Body Armour": "peitoral", "Gloves": "luvas", "Boots": "botas", "Belt": "cinto",
            "Amulet": "amuleto"}
FR, CR, LR, XR = "fogo", "gelo", "raio", "caos"
RES = {
    "#% to Fire Resistance": (FR,), "#% to Cold Resistance": (CR,), "#% to Lightning Resistance": (LR,),
    "#% to Chaos Resistance": (XR,), "#% to all Elemental Resistances": (FR, CR, LR),
    "#% to Fire and Cold Resistances": (FR, CR), "#% to Fire and Lightning Resistances": (FR, LR),
    "#% to Cold and Lightning Resistances": (CR, LR), "#% to Fire and Chaos Resistances": (FR, XR),
    "#% to Cold and Chaos Resistances": (CR, XR), "#% to Lightning and Chaos Resistances": (LR, XR),
}
REF_RES = {FR: "#% to Fire Resistance", CR: "#% to Cold Resistance", LR: "#% to Lightning Resistance",
           XR: "#% to Chaos Resistance"}
ATTR = {"# to Strength": ("str",), "# to Dexterity": ("dex",), "# to Intelligence": ("int",),
        "# to all Attributes": ("str", "dex", "int"), "# to Strength and Dexterity": ("str", "dex"),
        "# to Strength and Intelligence": ("str", "int"), "# to Dexterity and Intelligence": ("dex", "int")}
# Atributos locais que o jogo já soma no valor mostrado no topo do item.
LOCAIS = {"es": {"# to maximum Energy Shield", "#% increased Energy Shield", "#% increased Armour and Energy Shield",
                 "#% increased Evasion and Energy Shield", "#% increased Armour, Evasion and Energy Shield"},
          "armour": {"# to Armour", "#% increased Armour", "#% increased Armour and Evasion",
                     "# to Armour and Evasion Rating"},
          "evasion": {"# to Evasion Rating", "#% increased Evasion Rating"},
          "spirit": {"# to Spirit", "#% increased Spirit"}}
PROP_REF = {"es": "# to maximum Energy Shield", "spirit": "# to Spirit", "armour": "# to Armour",
            "evasion": "# to Evasion Rating"}


PONTO_POR_DPS = 0.5                              # 1% de dano da arma, na mesma escala dos outros atributos
NO_DPS = re.compile(r"^(#% increased Physical Damage|Adds # to # \w+ Damage|#% increased Attack Speed)$")


@dataclass
class Resultado:
    dps: tuple = field(default=(), init=False)   # (arma atual, arma nova), quando dá para comparar
    veredito: str            # troca | empate | manter | bloqueado | sem_base | nao_ident | fora
    slot: str
    diferenca: float = 0
    ganhos: list = field(default_factory=list)   # (ref, delta, pontos)
    perdas: list = field(default_factory=list)
    faltam: dict = field(default_factory=dict)
    sem_peso: list = field(default_factory=list)
    espirito: float = 0
    base_ganha: str = ""
    base_perdida: str = ""
    ajuda: list = field(default_factory=list)      # habilidades que melhoram
    piora: list = field(default_factory=list)
    usa: str = ""                                 # tipo da peça em uso, quando a build pede outro
    contra: str = ""                              # veredito contra a peça em uso, mesmo quando o item não é da build
    perde_hab: str = ""                           # habilidade que só a peça em uso dá


def slots_do_item(it):
    c = it.categoria
    if c == "Ring":
        return ["anel1", "anel2"]
    if c in ARMADURA:
        return [ARMADURA[c]]
    return ["secundaria"] if c in SECUNDARIA else ["principal"]


def totais(it):
    """Atributos do item sem contar duas vezes o que já está no topo dele."""
    t = {}
    ignorar = set().union(*(LOCAIS[p] for p in it.props)) if it.props else set()
    for ref, v in it.mods.items():
        if ref in ignorar:
            continue
        if ref in RES:
            for r in RES[ref]:
                t[REF_RES[r]] = t.get(REF_RES[r], 0) + v
        else:
            t[ref] = t.get(ref, 0) + v
    for p, v in it.props.items():
        t[PROP_REF[p]] = t.get(PROP_REF[p], 0) + v
    return t


def _soma(*ds):
    r = {}
    for d in ds:
        for k, v in d.items():
            r[k] = r.get(k, 0) + v
    return r


def _valor_res(v, caos):
    """Valor acumulado de uma resistência: vale mais quando está baixa e nada acima de 75%."""
    v = min(v, 75)
    return (v if v <= 40 else 40 + (v - 40) * 0.6) * (0.5 if caos else 1.0)


def attrs(t):
    r = {"str": 0, "dex": 0, "int": 0}
    for ref, quais in ATTR.items():
        for a in quais:
            r[a] += t.get(ref, 0)
    return r


def ativas(perfil, ligadas=None):
    h = perfil["habilidades"]
    return {k: x for k, x in h.items() if ligadas is None or k in ligadas}


def pesos_efetivos(perfil, ligadas=None):
    hab = ativas(perfil, ligadas)
    total = sum(x["peso"] for x in hab.values()) or 1
    p = dict(perfil["pesos"])
    for ref, r in perfil["pesos_habilidade"].items():
        parte = sum(x["peso"] for x in hab.values() if set(r["marcas"]) <= set(x["marcas"])) / total
        p[ref] = r["v"] * parte
    return p


def _habilidades_de(refs, perfil, hab):
    r = []
    for k, x in hab.items():
        if any(ref in perfil["pesos_habilidade"] and set(perfil["pesos_habilidade"][ref]["marcas"]) <= set(x["marcas"])
               for ref in refs):
            r.append(k)
    return r


def comparar(novo, atuais, perso, perfil, slot, ligadas=None):
    """atuais: itens que saem (lista, pode ser vazia)."""
    tn, ta = totais(novo), _soma(*(totais(a) for a in atuais))
    pesos, hab = pesos_efetivos(perfil, ligadas), ativas(perfil, ligadas)
    bases = {b: v for b, v in perfil["bases"].items() if any(x.get("base") == b for x in hab.values())}
    pprop = {PROP_REF[p]: w for p, w in perfil["propriedades"].items()}
    r = Resultado("", slot)
    # Arma de ataque: o dano do topo já inclui os atributos dela; contar os dois seria contar em dobro.
    if perfil.get("arma_ataque") and slot == "principal" and novo.dps and atuais and atuais[0].dps:
        r.dps = (atuais[0].dps["total"], novo.dps["total"])
        r.diferenca += max(-100, min(100, (r.dps[1] / r.dps[0] - 1) * 100)) * PONTO_POR_DPS
        tn, ta = ({k: v for k, v in t.items() if not NO_DPS.search(k)} for t in (tn, ta))
    for ref in set(tn) | set(ta):
        d = tn.get(ref, 0) - ta.get(ref, 0)
        if abs(d) < 1e-9:
            continue
        q = next((k for k, x in REF_RES.items() if x == ref), None)
        if q:
            tot = perso.get(q, 0)
            pts = _valor_res(tot + d, q == XR) - _valor_res(tot, q == XR)
        elif ref in pprop:
            pts = d * pprop[ref]
        elif pesos.get(ref):
            pts = d * pesos[ref]
        else:
            if tn.get(ref):
                r.sem_peso.append((ref, tn[ref]))
            continue
        (r.ganhos if d > 0 else r.perdas).append((ref, d, pts))
        r.diferenca += pts
    bn, ba = novo.base, [a.base for a in atuais]
    if bn in bases and bn not in ba:
        r.diferenca += bases[bn]
        r.base_ganha = bn
    for b in ba:
        if b in bases and b != bn:
            r.diferenca -= bases[b]
            r.base_perdida = b
    r.ajuda = _habilidades_de([g[0] for g in r.ganhos], perfil, hab)
    r.piora = _habilidades_de([g[0] for g in r.perdas], perfil, hab)
    r.ganhos.sort(key=lambda x: -x[2])
    r.perdas.sort(key=lambda x: x[2])
    r.espirito = tn.get("# to Spirit", 0) - ta.get("# to Spirit", 0)
    if novo.nivel > perso.get("nivel", 0):
        r.faltam["nivel"] = novo.nivel - perso.get("nivel", 0)
    # Os atributos do próprio item novo não contam: ele precisa ser equipado antes de dá-los.
    sai = attrs(ta)
    for a, n in novo.req.items():
        tem = perso.get(a, 0) - sai[a]
        if n > tem:
            r.faltam[a] = n - tem
    m = perfil["margem_empate"]
    r.veredito = "troca" if r.diferenca > m else "manter" if r.diferenca < -m else "empate"
    return r


def da_build(it, perfil):
    esp = perfil["slots_esperados"].get(slots_do_item(it)[0])
    return esp is None or it.categoria in esp


DO_CETRO = "_cetro"                              # os lacaios que o cetro em uso dá, mesmo que a build não fale deles


def _com_cetro(perfil, ligadas, usa):
    if not any(x.categoria == "Sceptre" for x in usa) or any("lacaio" in x["marcas"] for x in ativas(perfil, ligadas).values()):
        return perfil, ligadas
    hab = {**perfil["habilidades"], DO_CETRO: {"peso": 10, "marcas": ["lacaio"]}}
    return {**perfil, "habilidades": hab}, None if ligadas is None else [*ligadas, DO_CETRO]


def avaliar(novo, equipados, perso, perfil, ligadas=None):
    """equipados: {slot: Item}. Devolve o melhor resultado entre os slots possíveis."""
    slots = slots_do_item(novo)
    fora = not da_build(novo, perfil)
    res = []
    for s in slots:
        usa = [equipados[s]] if s in equipados else []
        if novo.categoria in DUAS_MAOS and "secundaria" in equipados:
            usa.append(equipados["secundaria"])
        # A referência é sempre o que o jogador usa de verdade, seja ou não da build.
        pf, lg = _com_cetro(perfil, ligadas, usa)
        r = comparar(novo, usa, perso, pf, s, lg)
        r.ajuda, r.piora = ([k for k in ks if k != DO_CETRO] for ks in (r.ajuda, r.piora))
        r.usa = next((x.categoria for x in usa if not da_build(x, perfil)), "")
        sem_nivel = lambda h: re.sub(r"\d+", "", h)
        r.perde_hab = next((x.skill for x in usa if x.skill and sem_nivel(x.skill) != sem_nivel(novo.skill)), "")
        if s not in equipados:
            r.veredito = "sem_base"
        res.append(r)
    com_base = [r for r in res if r.veredito != "sem_base"]
    if len(com_base) < len(res):                 # falta cadastrar algum: avisa em vez de chutar
        r = next(r for r in res if r.veredito == "sem_base")
    else:
        r = max(res, key=lambda x: x.diferenca)
    r.contra = "" if r.veredito == "sem_base" else r.veredito
    if novo.nao_identificado:
        r.veredito = "nao_ident"
    elif fora and r.usa != novo.categoria:       # do mesmo tipo do que ele já usa: vale a comparação normal
        r.veredito = "fora"
    elif r.faltam and r.veredito in ("troca", "empate"):
        r.veredito = "bloqueado"
    return r


def quedas(res, perso, meta):
    """Resistências que caem com a troca e ficam abaixo do necessário: [(elemento, antes, depois)]. Cair de 90 para 80 não conta."""
    d = {ref: v for ref, v, _ in res.ganhos + res.perdas}
    r = []
    for k, ref in REF_RES.items():
        antes = perso.get(k, 0)
        depois = antes + d.get(ref, 0)
        if min(depois, 75) <= min(antes, 75) - 5 and depois < (0 if k == XR else meta):
            r.append((k, round(antes), round(depois)))
    return r


def trocar_peca(perso, antigo, novo):
    """Números do personagem depois da troca. Sem peça antiga conhecida não dá para saber a diferença: não mexe."""
    p = dict(perso)
    if antigo:
        ta, tn = totais(antigo), totais(novo)
        for k, ref in REF_RES.items():
            p[k] = round(p.get(k, 0) + tn.get(ref, 0) - ta.get(ref, 0))
        aa, an = attrs(ta), attrs(tn)
        for k in aa:
            p[k] = round(p.get(k, 0) + an[k] - aa[k])
        p["espirito"] = round(p.get("espirito", 0) + tn.get("# to Spirit", 0) - ta.get("# to Spirit", 0))
    p["nivel"] = max(p.get("nivel", 0), novo.nivel)      # se está usando, tem o nível
    return p
