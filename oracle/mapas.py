"""Pedra-guia (mapa): diz o que nela costuma matar, olhando o seu nível e as suas resistências."""
from . import leitor

ALTO, MEDIO = 2, 1
_MAX, _PEN = "#% maximum Player Resistances", "Monster Damage Penetrates #% Elemental Resistances"
_EXTRA = {"Monsters deal #% of Damage as Extra " + n: e for n, e in (("Fire", "fogo"), ("Cold", "gelo"), ("Lightning", "raio"), ("Chaos", "caos"))}
PERIGO = {
    _MAX: ALTO, _PEN: ALTO,
    "Players have #% less Recovery Rate of Life and Energy Shield": ALTO,
    "Monsters have #% increased Attack, Cast and Movement Speed": ALTO,
    "Monsters have #% Critical Damage Bonus": ALTO,
    "Players are periodically Cursed with Elemental Weakness": ALTO,
    "Monsters fire # additional Projectiles": ALTO,
    "#% increased Monster Damage": MEDIO,
    "Monsters have #% increased Critical Hit Chance": MEDIO,
    "Monsters have #% increased Area of Effect": MEDIO,
    "Players are periodically Cursed with Temporal Chains": MEDIO,
    "Players are periodically Cursed with Enfeeble": MEDIO,
    "Players gain #% reduced Flask Charges": MEDIO,
    "Players have #% more Cooldown Recovery Rate": MEDIO,
    "Area has patches of Shocked Ground": MEDIO,
    "Area has patches of Ignited Ground": MEDIO,
    "Area has patches of Chilled Ground": MEDIO,
    "#% more Monster Life": MEDIO,
}


def ler(texto):
    """{"nome", "ref", "mods": [(atributo, linha)], "ident"} ou None se não for uma pedra-guia."""
    texto = texto.replace("\r\n", "\n").strip("\ufeff\n ")
    lg = leitor.detectar(texto) if len(texto) < 20000 else None
    if not lg:
        return None
    d = leitor.carregar(lg)
    linhas = [l.strip() for l in texto.split("\n")]
    fim = next((i for i, l in enumerate(linhas) if leitor.SEP.match(l)), len(linhas))
    pedras = {n: r for n, r in d["outros"].items() if r.startswith("Waystone (Tier")}
    achado = next(((l, r) for l in linhas[1:fim] for n, r in pedras.items() if n.casefold() in l.casefold()), None)
    if not achado:
        return None
    mods = []
    for l in linhas[fim:]:
        a = leitor.atributo(d, l) if l and l[0] not in "{(（" and not leitor.SEP.match(l) else None
        if a:
            mods.append((a[0], leitor.FAIXA.sub("", l).replace("\u3164", "").strip()))
    ni = d["s"].get("UNIDENTIFIED")
    return {"nome": linhas[2] if fim > 3 else achado[0], "ref": achado[1], "mods": mods,
            "ident": not (ni and any(leitor.re.match(ni, l) for l in linhas))}


def nivel_dos_monstros(mapa):
    """Mapa de nível 1 tem monstros de nível 65; de nível 15, 79."""
    return 64 + int(leitor.re.search(r"\d+", mapa["ref"])[0])


def do_nivel(mapa, perso):
    """[(peso, (texto, números))]: o que já pesa contra o jogador antes de olhar os atributos do mapa. Vazio se o nível não é conhecido."""
    if not perso.get("nivel"):
        return []
    r, falta = [], nivel_dos_monstros(mapa) - perso["nivel"]
    if falta >= 3:
        r.append((ALTO if falta >= 6 else MEDIO, ("m_falta", {"n": falta})))
    for e in ("fogo", "gelo", "raio"):
        v = perso.get(e, 0)
        if v < 75:
            r.append((ALTO if v < 50 else MEDIO, ("m_res", {"e": e, "v": v})))
    if perso.get("caos", 0) < 0:
        r.append((MEDIO, ("m_res", {"e": "caos", "v": perso["caos"]})))
    return r


def julgar(mapa, perso):
    """("perigoso" | "cuidado" | "tranquilo", [(peso, linha ou (texto, números))] do pior para o mais leve)."""
    r = do_nivel(mapa, perso)
    muito = bool(perso.get("nivel")) and nivel_dos_monstros(mapa) - perso["nivel"] >= 10
    for ref, linha in mapa["mods"]:
        peso = PERIGO.get(ref, 0)
        if ref in _EXTRA:
            e = _EXTRA[ref]
            peso = ALTO if perso.get(e, 0) < (30 if e == "caos" else 75) else MEDIO
        if peso:
            r.append((peso, linha))
    r.sort(key=lambda x: -x[0])
    altos = sum(p == ALTO for p, _ in r)
    return ("perigoso" if altos >= 2 or muito else "cuidado" if altos or len(r) >= 3 else "tranquilo"), r
