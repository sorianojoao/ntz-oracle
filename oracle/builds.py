"""Lê os arquivos .build (formato do próprio jogo) e monta o que o Oracle precisa para guiar por eles."""
import json
import re
import shutil
from functools import lru_cache
from pathlib import Path

from . import avaliador as av
from . import filtro, leitor, pastas

AQUI = Path(__file__).parent
MAXIMO = 2_000_000                             # um .build tem uns 20 KB; muito maior que isso não é build
ATO = re.compile(r"[\s\-–:|]*\b(?:act|ato)\s*(\d)\b.*$", re.I)
MARCAS = {"spell": "magia", "attack": "ataque", "minion": "lacaio", "projectile": "projetil", "melee": "corpo", "chaos": "caos",
          "physical": "fisico", "fire": "fogo", "cold": "gelo", "lightning": "raio"}
SPELL = {"caos": "Chaos", "fisico": "Physical", "fogo": "Fire", "gelo": "Cold", "raio": "Lightning"}
# Estimativas nossas: pontos por unidade, só para habilidades com todas aquelas marcas.
PESOS_HAB = {
    "#% increased Attack Speed": (1.5, ["ataque"]), "#% increased Attack Damage": (0.8, ["ataque"]),
    "# to Level of all Attack Skills": (24, ["ataque"]), "# to Level of all Melee Skills": (24, ["ataque", "corpo"]),
    "#% increased Melee Damage": (0.8, ["ataque", "corpo"]), "#% increased Projectile Damage": (0.8, ["projetil"]),
    "#% increased Elemental Damage with Attacks": (0.4, ["ataque"]), "# to Accuracy Rating": (0.05, ["ataque"]),
    "#% increased Critical Hit Chance for Spells": (0.3, ["magia"]), "#% increased Critical Hit Chance for Attacks": (0.3, ["ataque"]),
    "#% increased Fire Damage": (0.8, ["fogo"]), "#% increased Cold Damage": (0.8, ["gelo"]),
    "#% increased Lightning Damage": (0.8, ["raio"]), "#% increased Physical Damage": (0.8, ["fisico"]),
    "# to Level of all Fire Spell Skills": (24, ["magia", "fogo"]), "# to Level of all Cold Spell Skills": (24, ["magia", "gelo"]),
    "# to Level of all Lightning Spell Skills": (24, ["magia", "raio"]),
}
CLASSE_FILTRO = {"Wand": "Wands", "Sceptre": "Sceptres", "Staff": "Staves", "Focus": "Foci", "Bow": "Bows", "Crossbow": "Crossbows",
                 "Warstaff": "Quarterstaves", "Spear": "Spears", "Dagger": "Daggers", "Talisman": "Talismans", "Trap": "Traps",
                 "One Hand Mace": "One Hand Maces", "Two Hand Mace": "Two Hand Maces", "One Hand Sword": "One Hand Swords",
                 "Two Hand Sword": "Two Hand Swords", "Quiver": "Quivers", "Buckler": "Bucklers", "Targe": "Targes",
                 "Shield": "Tower Shields", "CrestShield": "Crest Shields"}
DEFESA = {"Witch": ["es"], "Sorceress": ["es"], "Warrior": ["armour"], "Marauder": ["armour"], "Ranger": ["evasion"],
          "Huntress": ["evasion"], "Monk": ["evasion", "es"], "Shadow": ["evasion", "es"], "Templar": ["armour", "es"],
          "Druid": ["armour", "es"], "Duelist": ["armour", "evasion"], "Mercenary": ["armour", "evasion"]}


@lru_cache(None)
def dados():
    return json.loads((AQUI / "builds.json").read_text(encoding="utf8"))


@lru_cache(None)
def catalogo():
    return json.loads((AQUI.parent / "perfis" / "catalogo.json").read_text(encoding="utf8"))


def pasta():
    return filtro.pasta_do_jogo() / "BuildPlanner"


def downloads():
    return pastas.downloads()


def limpar(txt):
    """Tira a marcação do jogo: <b>{Texto} vira Texto."""
    return re.sub(r"[{}]", "", re.sub(r"<[^<>{}]*>", "", str(txt))).strip()


def _id(x):
    return x if isinstance(x, str) else x.get("id", "") if isinstance(x, dict) else ""


def ler(arq):
    """Dicionário da build, ou None se o arquivo não for uma."""
    try:
        if arq.stat().st_size > MAXIMO:
            return None
        d = json.loads(arq.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("passives", []), list) or not (d.get("passives") or d.get("skills")):
        return None
    asc = str(d.get("ascendancy") or "")
    classe, tr, gemas = re.sub(r"\d.*", "", asc), dados()["troca"], dados()["gemas"]
    nomes = {**dados()["passivas"], **tr.get(classe, {}), **tr.get(asc, {})}
    nome = limpar(d.get("name") or arq.stem)[:60] or "Build"
    m = ATO.search(nome)
    b = {"nome": nome, "grupo": ATO.sub("", nome).strip() or nome if m else nome, "ato": int(m[1]) if m else 0,
         "asc": asc, "arq": arq, "passivas": [], "gemas": [], "bases": []}
    for i in map(_id, d.get("passives") or []):
        if i in nomes:
            b["passivas"].append((i, *nomes[i], i.startswith("Ascendancy")))
    for s in d["skills"] if isinstance(d.get("skills"), list) else []:
        if _id(s) in gemas:
            sup = s.get("support_skills") if isinstance(s, dict) else None
            b["gemas"].append((_id(s), [x for x in map(_id, sup if isinstance(sup, list) else []) if x in gemas]))
    for s in d["inventory_slots"] if isinstance(d.get("inventory_slots"), list) else []:
        if isinstance(s, dict):
            linha = (limpar(s.get("additional_text", "")).splitlines() or [""])[0]
            b["bases"].append(re.sub(r"\s*\([^()]*\bBase\)$", "", linha.strip()))      # Maxroll: "Crystal Focus (Int Base)"
    b["bases"] += re.findall(r"Weapon Set \d Weapon \d: ([^\n]+)", limpar(d.get("description") or ""))
    return b


def grupos(onde=None):
    """{nome: [builds em ordem de ato]}: os arquivos "X - Act 1", "X - Act 2"... contam como uma build só."""
    r = {}
    p = onde or pasta()
    for f in sorted(p.glob("*.build")) if p.is_dir() else []:
        b = ler(f)
        if b:
            r.setdefault(b["grupo"], []).append(b)
    for v in r.values():
        v.sort(key=lambda b: (b["ato"], b["arq"].stat().st_mtime))    # exportou de novo: vale a mais nova
    return r


def principal(lista):
    """Grupo a seguir quando chegam várias fases: o da campanha, se houver; senão o primeiro."""
    return min(lista, key=lambda b: b["ato"] or 99)["grupo"]


def ate_nivel(b, nivel):
    """Passivas (sem ascendência) que cabem agora. Arquivo sem atos é o fim do caminho: só as primeiras contam."""
    l = [p for p in b["passivas"] if not p[4]]
    return l if b["ato"] else l[:nivel]


def comparar(tem, b, nivel=100):
    """O que muda ao passar do que o personagem tem (ids de passivas) para a fase b. Ascendência fica de fora."""
    alvo = {p[0]: p for p in ate_nivel(b, nivel)}
    tem = {i for i in tem if not i.startswith("Ascendancy")}
    return {"ficam": len(tem & set(alvo)), "saem": sorted(tem - set(alvo)), "entram": [p for i, p in alvo.items() if i not in tem]}


def nomes(ids, asc=""):
    """[(pt, en, grande)] das passivas, com a versão da classe."""
    tr = dados()["troca"]
    n = {**dados()["passivas"], **tr.get(re.sub(r"\d.*", "", asc), {}), **tr.get(asc, {})}
    return [n[i] for i in ids if i in n]


def do_ato(lista, ato):
    """A fase do ato atual ou, se faltar, a última antes dela."""
    return ([b for b in lista if b["ato"] <= ato] or lista[:1])[-1]


def novas(origem=None, destino=None):
    """Builds em Downloads que ainda não estão na pasta do jogo."""
    o, d = origem or downloads(), destino or pasta()
    ja = {f.read_bytes() for f in d.glob("*.build")} if d.is_dir() else set()
    return [b for b in map(ler, sorted(o.glob("*.build")) if o.is_dir() else []) if b and b["arq"].read_bytes() not in ja]


def instalar(b, destino=None):
    """Copia para a pasta do jogo sem apagar nada que já esteja lá."""
    d = destino or pasta()
    d.mkdir(parents=True, exist_ok=True)
    conteudo = b["arq"].read_bytes()
    igual = next((f for f in d.glob("*.build") if f.read_bytes() == conteudo), None)
    if igual:
        return igual
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", b["nome"]).strip(" .") or "Build"
    alvo, n = d / f"{nome}.build", 2
    while alvo.exists():
        alvo, n = d / f"{nome} ({n}).build", n + 1
    shutil.copyfile(b["arq"], alvo)
    return alvo


def nome_gema(i, ui):
    return dados()["gemas"][i][0 if ui == "pt" else 1].replace(": {0}", "")


def perfil(b, base):
    """Perfil de avaliação tirado do arquivo. Pesos gerais vêm do perfil base; os de dano, das marcas das gemas."""
    d, hab = dados(), {}
    for i, _ in b["gemas"]:
        tags = d["gemas"][i][2]
        marcas = [m for t, m in MARCAS.items() if t in tags]
        if {"magia", "caos"} <= set(marcas) and "duration" in tags:
            marcas.append("continuo")
        if {"magia", "ataque", "lacaio"} & set(marcas):
            hab[i] = {"nome": {"pt": nome_gema(i, "pt"), "en": nome_gema(i, "en")}, "peso": 10, "marcas": marcas}
    if not hab:                                  # só passivas no arquivo: compara vida, resistência e afins
        hab["nada"] = {"nome": {"pt": b["nome"], "en": b["nome"]}, "peso": 1, "marcas": []}
    cat = leitor.carregar("en")["cat"]
    armas = {cat[x] for x in b["bases"] if cat.get(x) in CLASSE_FILTRO}
    sec, pri = armas & av.SECUNDARIA, armas - av.SECUNDARIA
    esperados = {k: sorted(v) for k, v in (("principal", pri), ("secundaria", sec)) if v}
    conta = {}
    for x in b["bases"]:
        if cat.get(x) in ("Body Armour", "Helmet", "Gloves", "Boots"):
            for z in d["defesa"].get(x, []):
                conta[z] = conta.get(z, 0) + 1
    classe = re.sub(r"\d.*", "", b["asc"])
    defesas = [k for k, n in conta.items() if n >= 2] or DEFESA.get(classe, ["es", "armour", "evasion"])
    marcas = {m for x in hab.values() for m in x["marcas"]}
    ataque = "ataque" in marcas and not pri <= {"Wand", "Staff"}
    return {**base, "nome": {"pt": b["grupo"], "en": b["grupo"]}, "bases": {}, "slots_esperados": esperados, "habilidades": hab,
            "pesos_habilidade": {**base["pesos_habilidade"], **{k: {"v": v, "marcas": m} for k, (v, m) in PESOS_HAB.items()}},
            "propriedades": {**base["propriedades"], **{k: (0.3 if k == "es" else 0.08) if k in defesas else 0.02
                                                         for k in ("es", "armour", "evasion")}},
            "filtro": {"nome": b["grupo"], "armas": sorted(CLASSE_FILTRO[x] for x in armas), "defesas": defesas},
            "quer": quer(marcas, hab, pri, sec), "arma_ataque": ataque}


def quer(marcas, hab, pri, sec):
    """O que procurar em cada peça. Arma de ataque fica de fora: o que vale nela é o DPS, que o jogo já mostra."""
    from . import guia as g
    conta = {m: sum(m in x["marcas"] and "magia" in x["marcas"] for x in hab.values()) for m in SPELL}
    m = max(conta, key=conta.get)
    nivel = f"# to Level of all {SPELL[m]} Spell Skills" if conta[m] else "# to Level of all Spell Skills"
    lac = [g.LAC] if "lacaio" in marcas else []
    q = {k: [x for x in v if x != g.LAC or lac] for k, v in g.PADRAO["quer"].items()}
    q["amuleto"] = [x for x in q["amuleto"] if x != g.ESP or lac]
    q["peitoral"] = [x for x in q["peitoral"] if x != g.ESP or lac]
    cats = {}
    for slot, tipos in (("principal", pri), ("secundaria", sec)):
        q.pop(slot)
        for t, c in (("Wand", "weapon.wand"), ("Staff", "weapon.staff"), ("Sceptre", "weapon.sceptre"), ("Focus", "armour.focus")):
            if t in tipos and slot not in q and (t != "Sceptre" or lac) and (t == "Sceptre" or "magia" in marcas):
                q[slot] = [g.LAC, g.ESP, g.ALIADOS] if t == "Sceptre" else [nivel, g.DANO_M] if t != "Focus" else [nivel, g.VIDA, g.RES]
                cats[slot] = c
    return {"quer": q, "categoria": cats, "tipo": {}}
