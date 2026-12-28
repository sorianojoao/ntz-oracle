"""Gera o filtro de itens: preços do poe.ninja e poe2scout + destaque da build, por cima do filtro do NeverSink (MIT)."""
import ctypes
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from pathlib import Path

from .pastas import DADOS, VERSAO

PRECOS = DADOS / "precos.json"
BASE = DADOS / "neversink-base.filter"
NOME = "NTZ Oracle.filter"
NINJA = "https://poe.ninja/poe2/api/economy/exchange/current/overview?"
NINJA_UNICOS = "https://poe.ninja/poe2/api/economy/stash/current/item/overview?"
LIGAS = "https://poe.ninja/poe2/api/data/index-state"
SCOUT = "https://api.poe2scout.com/poe2/Leagues/{}/Items"
TIPOS = ["Currency", "Fragments", "Runes", "Essences", "SoulCores", "Idols", "Ritual", "Breach", "Delirium", "Abyss",
         "Expedition", "Verisium", "LineageSupportGems"]
TIPOS_UNICOS = ["UniqueWeapons", "UniqueArmours", "UniqueAccessories", "UniqueJewels", "UniqueFlasks", "UniqueCharms",
                "UniqueTablets", "UniqueSanctumRelics"]
ANUNCIOS_MIN = 5     # únicos com menos anúncios que isso: preço incerto
# Onde entram os nossos "esconder": depois das bases raras que vendem e depois de tudo que tem valor por atributo ou nível.
ANCORAS = ("[[0300]]", "[[1100]]")
LIXO = 0.7           # em Exalted: moeda abaixo disso, nas duas fontes, some do chão...
UTEIS = {"Scroll of Wisdom", "Orb of Transmutation", "Orb of Augmentation", "Greater Orb of Transmutation", "Greater Orb of Augmentation",
         "Regal Shard", "Transmutation Shard", "Lesser Jeweller's Orb", "Verisium"}     # ...menos o que se gasta jogando
URL_BASE = ("https://raw.githubusercontent.com/NeverSinkDev/NeverSink-Filter-for-PoE2/main/"
            "NeverSink's%20filter%202%20-%201-REGULAR.filter")
URL_MAPAS = URL_BASE.replace("1-REGULAR", "4-VERY-STRICT")
BASE_MAPAS = DADOS / "neversink-mapas.filter"
URL_UBER = URL_BASE.replace("1-REGULAR", "5-UBER-STRICT")
BASE_UBER = DADOS / "neversink-uber.filter"
VOLUME_MIN = 3.0     # em divinos: abaixo disso quase ninguém negocia e o preço não é confiável
CAMPANHA, MAPAS = "AreaLevel < 65", "AreaLevel >= 65"


def _estilo(tam, texto, borda, fundo, *extra):
    return [f"SetFontSize {tam}", f"SetTextColor {texto}", f"SetBorderColor {borda}", f"SetBackgroundColor {fundo}", *extra]


# A cor é o valor, seja moeda, runa ou único. Roxo é a build.
ESTILO = {
    "divino": _estilo(45, "200 0 60 255", "200 0 60 255", "255 255 255 255",
                      "PlayAlertSound 6 300", "PlayEffect Red", "MinimapIcon 0 Red Star"),
    "alto": _estilo(45, "35 12 0 255", "255 240 175 255", "242 172 32 255",
                    "PlayAlertSound 1 300", "PlayEffect Orange", "MinimapIcon 0 Orange Circle"),
    "medio": _estilo(42, "255 208 95 255", "242 172 32 255", "62 36 5 245",
                     "PlayAlertSound 2 300", "PlayEffect Yellow", "MinimapIcon 1 Yellow Circle"),
    "baixo": _estilo(38, "135 238 222 255", "60 172 166 255", "8 42 47 240", "MinimapIcon 2 Cyan Circle"),
    "sorte": _estilo(42, "255 232 195 255", "255 208 95 255", "150 58 12 250",
                     "PlayAlertSound 2 300", "PlayEffect Orange", "MinimapIcon 1 Yellow Star"),
    "unico": _estilo(38, "255 165 100 255", "205 105 45 255", "62 26 8 240", "MinimapIcon 2 Brown Star"),
    "build": _estilo(45, "255 242 255 255", "228 145 255 255", "96 22 148 255",
                     "PlayAlertSound 3 300", "PlayEffect Purple", "MinimapIcon 0 Purple Diamond"),
    "build2": _estilo(40, "255 238 140 255", "172 92 222 255", "42 13 66 245",
                      "PlayEffect Purple Temp", "MinimapIcon 1 Purple Diamond"),
    "build3": _estilo(34, "172 172 255 255", "112 92 205 255", "22 15 50 230"),
    "resto": _estilo(30, "205 195 120 230", "95 88 50 230", "20 18 10 190"),
}
EQUIP = ["Amulets", "Belts", "Rings", "Body Armours", "Boots", "Gloves", "Helmets", "Sceptres", "Wands", "Staves", "Foci",
         "Bows", "Crossbows", "Quarterstaves", "Spears", "Daggers", "Talismans", "Traps", "One Hand Maces", "Two Hand Maces",
         "One Hand Swords", "Two Hand Swords", "Quivers", "Bucklers", "Targes", "Tower Shields", "Crest Shields"]


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"ntz-oracle/{VERSAO}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf8")


def ligas_atuais():
    """Nomes das ligas em andamento; a principal vem primeiro, para o programa não parar quando a liga mudar."""
    ligas = json.loads(baixar(LIGAS))["economyLeagues"]
    return [l["name"] for l in sorted(ligas, key=lambda l: bool(l.get("hardcore")) or not l.get("indexed"))]


def combinar(ninja, scout):
    """(preço, confiável). Duas fontes próximas: média. Divergem: o menor, marcado como incerto. Só uma: idem scout."""
    if ninja and scout:
        a, b = ninja["ex"], scout
        if max(a, b) <= 3 * min(a, b) or max(a, b) <= 1.5:
            return {"ex": (a * b) ** 0.5, "ok": ninja["ok"], "fontes": 2}
        return {"ex": min(a, b), "ok": False, "fontes": 2}
    if ninja:
        return {**ninja, "fontes": 1}
    return {"ex": scout, "ok": False, "fontes": 1}


def buscar_precos(liga):
    def ninja(base, tipo):
        return json.loads(baixar(base + urllib.parse.urlencode({"league": liga, "type": tipo})))

    def do_scout():
        try:
            return json.loads(baixar(SCOUT.format(urllib.parse.quote(liga))))
        except (OSError, ValueError):
            return []                      # segunda opinião: sem ela o filtro ainda sai, só com o poe.ninja
    with ThreadPoolExecutor(5) as ex:
        segunda = ex.submit(do_scout)
        dados = list(ex.map(lambda t: ninja(NINJA, t), TIPOS))
        unicos = list(ex.map(lambda t: ninja(NINJA_UNICOS, t), TIPOS_UNICOS))
        segunda = segunda.result()
    taxas = dados[0]["core"]["rates"]
    div = taxas["exalted"]
    sc_item, sc_unico = {}, {}
    for x in segunda:
        if x.get("CurrentPrice"):
            if x.get("Name"):
                sc_unico[x["Name"]] = x["CurrentPrice"]
            else:
                sc_item[x["Text"]] = x["CurrentPrice"]
    nj = {}
    for d in dados:
        nome = {i["id"]: i["name"] for i in d.get("items", [])}
        for l in d.get("lines", []):
            if l["id"] in nome and l.get("primaryValue"):
                nj[nome[l["id"]]] = {"ex": l["primaryValue"] * div, "ok": (l.get("volumePrimaryValue") or 0) >= VOLUME_MIN}
    if len(nj) < 50:
        raise ValueError("poucos preços recebidos")
    un = {}
    for d in unicos:
        for l in d.get("lines", []):
            if not l.get("primaryValue"):
                continue
            # versão "Runemastered" é feita pelo jogador e custa mais: nunca é o preço do que cai no chão
            fica = (l["baseType"].startswith("Runemastered "), l["primaryValue"])
            if l["name"] not in un or fica < un[l["name"]][0]:
                un[l["name"]] = (fica, l)
    r = {"liga": liga, "quando": time.time(), "divino": div, "caos": div / taxas["chaos"], "scout": bool(segunda),
         "itens": {n: combinar(nj.get(n), sc_item.get(n)) for n in {**nj, **sc_item}}, "unicos": {}}
    for n, (fica, l) in un.items():
        v = combinar({"ex": l["primaryValue"] * div, "ok": (l.get("listingCount") or 0) >= ANUNCIOS_MIN},
                     None if fica[0] else sc_unico.get(n))
        r["unicos"][n] = {**v, "base": l["baseType"].removeprefix("Runemastered ")}
    return r


def bloco(titulo, condicoes, estilo, acao="Show"):
    return "\n".join([f"{acao} # NTZ: {titulo}"] + ["\t" + c for c in condicoes + (ESTILO[estilo] if estilo else [])]) + "\n"


def lista(nomes):
    return " ".join(f'"{n}"' for n in sorted(nomes))


def nomes_validos(base):
    """Nomes que o filtro base já usa: o jogo recusa o filtro inteiro se um nome não existir."""
    r = set()
    for l in base.splitlines():
        if re.match(r"\s*BaseType\b", l):
            r |= set(re.findall(r'"([^"]+)"', l))
    return r


def faixa(ex, divino):
    return "divino" if ex >= divino * 0.95 else "alto" if ex >= 20 else "medio" if ex >= 3 else "baixo" if ex >= 0.7 else None


def faixas_unicos(precos, validos):
    """O chão só mostra a base do único. Se todos daquela base são caros, a cor é certa; se só algum é, é "sorte"."""
    por_base, r = {}, {}
    for v in precos.get("unicos", {}).values():
        if v["base"] in validos:
            por_base.setdefault(v["base"], []).append(v)
    for b, vs in por_base.items():
        certo = faixa(min(v["ex"] for v in vs), precos["divino"]) if all(v["ok"] for v in vs) else None
        if certo in ("divino", "alto"):
            f = certo
        elif any(v["ok"] and v["ex"] >= 20 for v in vs):
            f = "sorte"
        else:
            # só some a base em que nenhum dos únicos passa de 3 Exalted
            f = "medio" if certo == "medio" else "unico" if any(v["ex"] >= 3 for v in vs) else "barato"
        r.setdefault(f, []).append(b)
    return r


NOSSA = {"nome": "Essence Drain + Skeletons", "armas": ["Sceptres", "Wands"], "defesas": ["es"]}


LEVE, NORMAL, FORTE, PARA_MAPAS, UBER = 0, 1, 2, 3, 4               # o quanto o filtro esconde


def gerar(precos, base, build=None, forca=NORMAL):
    """Leve: também mostra, apagado, o raro de outras builds e o único barato. Forte: some também o equipamento mágico e o ouro miúdo.
    Mapas: o Forte sobre o Very Strict do NeverSink, e arma e armadura rara só com nível de item que alcança os melhores atributos.
    Uber: o mesmo sobre o Uber Strict, com nível de item maior, e nos mapas some a pilha pequena de moeda barata."""
    build = build or NOSSA
    validos = nomes_validos(base)
    faixas = {"divino": [], "alto": [], "medio": [], "baixo": []}
    for n, p in precos["itens"].items():
        f = faixa(p["ex"], precos["divino"]) if n in validos and p["ok"] else None
        if f:
            faixas[f].append(n)
    quando = time.strftime("%d/%m/%Y %H:%M", time.localtime(precos["quando"]))
    topo = [f"""#==============================================================
# NTZ ORACLE - filtro gerado em {quando}
# Liga: {precos['liga']} | Precos: poe.ninja{" + poe2scout" if precos.get("scout") else ""} | 1 Divine = {precos['divino']:.0f} Exalted
# Build: {re.sub(r"[^ -~]", "", build["nome"])}
# Os blocos marcados com "NTZ:" sao nossos. O resto e o filtro do NeverSink (licenca MIT).
# Nao oficial. Sem vinculo com a Grinding Gear Games.
#==============================================================
"""]
    legenda = {"divino": "vale 1 Divine ou mais", "alto": "20 Exalted ou mais", "medio": "3 a 20 Exalted",
               "baixo": "0.7 a 3 Exalted", "sorte": "pode ser um dos caros", "unico": "pode valer algo"}
    baratas = [n for n in faixas["baixo"] if n not in UTEIS | {"Exalted Orb"}]
    if forca == UBER and baratas:
        topo.append(bloco("pilha pequena de moeda barata", [f"BaseType == {lista(baratas)}", "StackSize < 5", MAPAS], None, "Hide"))
    for f, nomes in faixas.items():
        if nomes:
            topo.append(bloco(legenda[f], [f"BaseType == {lista(nomes)}"], f))
    un = faixas_unicos(precos, validos)
    for f in ("divino", "alto", "medio", "sorte", "unico"):
        if un.get(f):
            topo.append(bloco("unico, " + legenda[f], ["Rarity Unique", f"BaseType == {lista(un[f])}"], f))
    roupa = 'Class == "Body Armours" "Boots" "Gloves" "Helmets"'
    cond = {"es": "BaseEnergyShield", "armour": "BaseArmour", "evasion": "BaseEvasion"}
    if un.get("barato"):
        topo.append(bloco("unico barato", ["Rarity Unique", f"BaseType == {lista(un['barato'])}"], *(("resto",) if forca == LEVE else (None, "Hide"))))
    lixo = [n for n, p in precos["itens"].items() if n in validos and p["ex"] < LIXO and p.get("fontes") == 2 and n not in UTEIS]
    if lixo and forca != LEVE:
        topo.append(bloco(f"menos de {LIXO} Exalted", [f"BaseType == {lista(lixo)}"], None, "Hide"))
    if forca >= FORTE:
        topo.append(bloco("ouro miudo", ['BaseType == "Gold"', "StackSize < 100"], None, "Hide"))
    if forca == UBER:                            # o Uber do NeverSink esconde quase toda pedra-guia, até altas: o jogador ficaria sem mapa
        topo.append(bloco("pedra-guia alta", ['Class == "Waystones"', "WaystoneTier >= 14"], "medio"))
        topo.append(bloco("ouro medio", ['BaseType == "Gold"', "StackSize < 500", MAPAS], None, "Hide"))
    armas = [f"Class == {lista(build['armas'])}"] if build["armas"] else None
    # Sem saber a arma da build, nenhuma arma é escondida.
    fora = "Class == " + lista(EQUIP if armas else [c for c in EQUIP if c in ("Amulets", "Belts", "Rings", "Body Armours", "Boots",
                                                                               "Gloves", "Helmets")])
    joias = 'Class == "Amulets" "Belts" "Rings"'
    so_da_build = [roupa] + [c + " 0" for d, c in cond.items() if d not in build["defesas"]]   # híbrida pede atributo que a build não tem

    def raros(onde, forte):
        alto = [f"ItemLevel >= {80 if forca == UBER else 75}"] if forca >= PARA_MAPAS and onde == MAPAS else []
        anel = ["ItemLevel >= 75"] if forca == UBER and onde == MAPAS else []
        return [*([bloco("arma rara da build", armas + ["Rarity Rare", onde] + alto, forte)] if armas else []),
                bloco("aneis, amuletos e cintos raros", [joias, "Rarity Rare", onde] + anel, "build2"),
                bloco("armadura rara da build", so_da_build + ["Rarity Rare", onde] + alto, "build2")]
    topo += raros(CAMPANHA, "build")
    outros = [bloco("raros de outras builds", [fora, "Rarity Rare", "AreaLevel >= 4"], "resto")] if forca == LEVE else []
    magicos = [] if forca >= FORTE else [
        *([bloco("arma magica da build", armas + ["Rarity Magic", CAMPANHA], "build3")] if armas else []),
        bloco("aneis, amuletos e cintos magicos", [joias, "Rarity Magic", CAMPANHA], "build3"),
        bloco("armadura magica da build", so_da_build + ["Rarity Magic", CAMPANHA], "build3"),
    ]
    cedo = magicos + [x.replace("AreaLevel >= 4", "AreaLevel >= 4\n\t" + CAMPANHA) for x in outros] + [
        bloco("equipamento branco", [fora, "Rarity Normal", "AreaLevel >= 4", CAMPANHA], None, "Hide"),
        # identificado passa: logo abaixo a base mostra os atributos que vendem
        bloco("equipamento de outras builds", [fora, "Rarity Magic Rare", "Identified False", "AreaLevel >= 4", CAMPANHA], None, "Hide"),
    ]
    tarde = raros(MAPAS, "build2") + outros + [bloco("o que sobrou de equipamento", [fora, "Rarity Normal Magic Rare", "AreaLevel >= 4"], None, "Hide")]
    topo, cedo, tarde = "\n".join(topo), "\n".join(cedo), "\n".join(tarde)
    erros = validar("\n".join((topo, cedo, tarde)), base)
    onde = [re.search(r"^#=+\n# " + re.escape(a), base, re.M) for a in ANCORAS]
    if not all(onde) or onde[0].start() > onde[1].start():
        erros.append("o filtro base mudou de formato")
    if erros:
        raise ValueError("; ".join(erros[:3]))
    a, b = (m.start() for m in onde)
    base = base[:a] + cedo + "\n" + base[a:b] + tarde + "\n" + base[b:]
    texto = topo + "\n#===== BASE NEVERSINK =====\n" + base
    return texto, {**{k: len(v) for k, v in faixas.items()}, "unicos": {k: len(v) for k, v in un.items()}}


def preco_de_venda(ex, precos):
    """Nota para colar no item: um pouco abaixo da média, em número inteiro, na moeda que não distorce o valor."""
    v = ex * 0.95
    d = v / precos["divino"]
    if d >= 1 and abs(round(d) - d) / d <= 0.06:
        return f"~b/o {round(d)} divine"
    return f"~b/o {max(1, round(v))} exalted"


def validar(meus, base):
    """Só aceita comandos, nomes e valores que o filtro base (já aceito pelo jogo) também usa."""
    def linhas(t):
        for n, l in enumerate(t.splitlines(), 1):
            fora = re.sub(r'"[^"]*"', '""', l)
            c = fora.split("#", 1)[0].strip()
            if c:
                yield n, l, c
    # o Uber Strict não usa os de defesa, mas os outros níveis do NeverSink usam: o jogo aceita
    cmds = {c.split()[0] for _, _, c in linhas(base)} | {"BaseArmour", "BaseEvasion", "BaseEnergyShield"}
    classes = {x for _, l, c in linhas(base) if c.startswith("Class") for x in re.findall(r'"([^"]+)"', l)}
    fixos = {c for _, _, c in linhas(base) if c.split()[0] in ("PlayEffect", "MinimapIcon", "Rarity")}
    cores = {w for c in fixos for w in c.split()}
    bases = nomes_validos(base)
    erros, dentro = [], False
    for n, l, c in linhas(meus):
        w = c.split()[0]
        nomes = re.findall(r'"([^"]+)"', l.split(" # ")[0])
        if w in ("Show", "Hide"):
            dentro = True
        elif not dentro:
            erros.append(f"linha {n}: fora de bloco")
        if w not in cmds:
            erros.append(f"linha {n}: comando {w}")
        if l.count('"') % 2:
            erros.append(f"linha {n}: aspas")
        if w == "Class" and not set(nomes) <= classes:
            erros.append(f"linha {n}: classe {set(nomes) - classes}")
        if w == "BaseType" and not (nomes and set(nomes) <= bases):
            erros.append(f"linha {n}: base {set(nomes) - bases}")
        if w in ("PlayEffect", "MinimapIcon", "Rarity") and not set(c.split()) <= cores:
            erros.append(f"linha {n}: valor {c}")
    return erros


def pasta_do_jogo():
    if "NTZ_ORACLE_DADOS" in os.environ:        # teste: nunca grava na pasta de verdade
        (DADOS / "jogo").mkdir(parents=True, exist_ok=True)
        return DADOS / "jogo"
    if sys.platform == "win32":                 # respeita Documentos movido para o OneDrive ou outro disco
        b = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b)
        docs = Path(b.value)
    else:
        docs = Path.home() / "Documents"
    return docs / "My Games" / "Path of Exile 2"


def carregar_precos():
    try:
        return json.loads(PRECOS.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return None


def gravar(arq, texto):
    tmp = arq.with_name(arq.name + ".tmp")
    tmp.write_text(texto, encoding="utf8", newline="\n")
    tmp.replace(arq)


def _sem_data(texto):
    """O filtro sem o cabeçalho (hora e cotação): serve para saber se algo mudou de verdade."""
    return texto.split("\n", 8)[-1]


def atualizar(liga="", destino=None, build=None, validade=0, forca=NORMAL):
    """Baixa preços e filtro base, gera e instala. Se algo falhar, o filtro anterior continua intacto.
    Preços mais novos que `validade` segundos são reaproveitados: trocar de build não pesa nos sites."""
    precos = carregar_precos()
    url, guardada = {PARA_MAPAS: (URL_MAPAS, BASE_MAPAS), UBER: (URL_UBER, BASE_UBER)}.get(forca, (URL_BASE, BASE))
    novo = not (precos and time.time() - precos["quando"] < validade and liga in ("", precos["liga"]))
    if novo:
        ligas = ligas_atuais()
        precos = {**buscar_precos(liga or ligas[0]), "ligas": ligas}
    PRECOS.parent.mkdir(parents=True, exist_ok=True)
    try:
        baixa = novo or not guardada.exists()
        base = baixar(url) if baixa else guardada.read_text(encoding="utf8")
        if base.count("\nShow") < 100:
            raise ValueError("filtro base incompleto")
        if baixa:
            gravar(guardada, base)
    except (OSError, ValueError):
        if not guardada.exists():
            raise
        base = guardada.read_text(encoding="utf8")
    if novo:
        gravar(PRECOS, json.dumps(precos, ensure_ascii=False))
    texto, n = gerar(precos, base, build, forca)
    pasta = destino or pasta_do_jogo()
    if not pasta.is_dir():
        raise FileNotFoundError(str(pasta))
    try:
        n["mudou"] = _sem_data((pasta / NOME).read_text(encoding="utf8")) != _sem_data(texto)
    except OSError:
        n["mudou"] = True
    if n["mudou"]:
        gravar(pasta / NOME, texto)
    return pasta / NOME, n
