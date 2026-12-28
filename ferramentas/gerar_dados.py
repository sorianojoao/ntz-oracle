"""Gera oracle/idiomas/*.json a partir dos dados do Exiled Exchange 2 (licença MIT).
Uso: python ferramentas/gerar_dados.py PASTA   (PASTA tem pt-stats.ndjson, pt-items.ndjson, pt-client_strings.js, ...)
"""
import json, re, sys
from pathlib import Path

LANGS = ["pt", "en", "es", "fr", "de", "ru", "th", "ja", "ko"]
KEYS = ["ITEM_CLASS", "RARITY", "REQUIRES", "BASE_SPIRIT", "GRANTS_SKILL", "ENERGY_SHIELD", "ARMOUR", "EVASION",
        "RUNIC_WARD", "BLOCK_CHANCE", "ITEM_LEVEL", "SOCKETS", "QUALITY", "CORRUPTED", "PRICE_NOTE", "CANNOT_USE_ITEM",
        "MIRRORED", "FRACTURED_ITEM", "SANCTIFIED", "UNSCALABLE_VALUE", "RARITY_UNIQUE", "PHYSICAL_DAMAGE",
        "ELEMENTAL_DAMAGE", "LIGHTNING_DAMAGE", "COLD_DAMAGE", "FIRE_DAMAGE", "CRIT_CHANCE", "ATTACK_SPEED",
        "CHARM_SLOTS", "RELOAD_SPEED", "STACK_SIZE", "RARITY_MAGIC", "RARITY_RARE", "PREFIX_MODIFIER", "SUFFIX_MODIFIER", "IMPLICIT_MODIFIER",
        "VEILED_PREFIX", "VEILED_SUFFIX", "CHAOS_DAMAGE"]
CATS = {"Wand", "Sceptre", "Focus", "Staff", "Shield", "Buckler", "CrestShield", "Targe", "Helmet", "Body Armour",
        "Gloves", "Boots", "Belt", "Amulet", "Ring", "Bow", "Crossbow", "Quiver", "Dagger", "Flail", "Spear",
        "Talisman", "One Hand Axe", "One Hand Mace", "One Hand Sword", "Two Hand Axe", "Two Hand Mace",
        "Two Hand Sword", "Warstaff", "TrapTool"}


def rows(p):
    for line in p.read_text(encoding="utf8").splitlines():
        if line.strip():
            yield json.loads(line)


def main(src):
    out = Path(__file__).resolve().parent.parent / "oracle" / "idiomas"
    for lg in LANGS:
        js = (src / f"{lg}-client_strings.js").read_text(encoding="utf8")
        s = {}
        for k in KEYS:
            m = re.search(rf"^  {k}: '((?:\\.|[^'\\])*)',", js, re.M)
            if m:
                s[k] = re.sub(r"\\(.)", r"\1", m[1])
        for k in ("REQUIRES_LINE", "UNIDENTIFIED"):
            m = re.search(rf"^  {k}: (?:/(.*)/|'(.*)'),$", js, re.M)
            if m:
                s[k] = m[1].replace("(?<", "(?P<") if m[1] else "^" + re.escape(m[2])
        m = re.search(r"\\\(([^()\\]*)\(\?<tier>", js)      # "(Tier: 4)" na linha que descreve o atributo
        if m:
            s["TIER"] = m[1].strip()
        stats = []
        for o in rows(src / f"{lg}-stats.ndjson"):
            group = o.get("stats", [o])
            tests = (o.get("resolve") or {}).get("test") or []
            if None in tests and tests.index(None) < len(group):
                i = tests.index(None)
                group = [group[i]] + group[:i] + group[i + 1:]
            for st in group:
                for m in st["matchers"]:
                    stats.append([m["string"], st["ref"], 1 if m.get("negate") else 0])
        raw = list(rows(src / f"{lg}-items.ndjson"))
        cat = {o["refName"]: o["craftable"]["category"] for o in raw
               if o["namespace"] == "ITEM" and (o.get("craftable") or {}).get("category") in CATS}
        bases = {o["name"]: o["refName"] for o in raw if o["namespace"] == "ITEM" and o["refName"] in cat}
        outros = {o["name"]: o["refName"] for o in raw if o["namespace"] in ("ITEM", "GEM") and o["refName"] not in cat}
        unicos = {o["name"]: o["refName"] for o in raw if o["namespace"] == "UNIQUE" and o.get("name")}
        (out / f"{lg}.json").write_text(json.dumps(
            {"s": s, "stats": stats, "bases": bases, "cat": cat, "outros": outros, "unicos": unicos}, ensure_ascii=False, separators=(",", ":")),
            encoding="utf8")
        print(lg, len(stats), "atributos", len(bases), "bases", "faltam:", [k for k in KEYS if k not in s])

    ids = {}
    for o in rows(src / "en-stats.ndjson"):
        for st in o.get("stats", [o]):
            e = ((st.get("trade") or {}).get("ids") or {}).get("explicit")
            if e:
                ids.setdefault(st["ref"], e)
    (out.parent / "trade.json").write_text(json.dumps(ids, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


main(Path(sys.argv[1]))
