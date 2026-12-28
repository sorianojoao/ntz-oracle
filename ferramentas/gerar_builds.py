"""Gera oracle/builds.json (nomes de passivas, gemas e ascendências, do repoe-fork e da árvore oficial da GGG) e perfis/catalogo.json (guias do PoE Vault).
Uso: gerar_builds.py <pasta repoe> <vault.html> [mais vault.html]"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
re_, *vaults = map(Path, sys.argv[1:])
L = lambda n: json.loads((re_ / n).read_text(encoding="utf8"))
arv, arv_pt = (L(p + "passive_skill_trees_Default.min.json")["passives"] for p in ("", "Portuguese_"))
passivas = {v["id"]: [arv_pt.get(k, v)["name"] or v["name"], v["name"], int(v["is_notable"] or v["is_keystone"])]
            for k, v in arv.items() if v["name"]}
limpo = lambda n, i: re.sub(r"\[([^\]|]*)\|?([^\]]*)\]", lambda m: m[2] or m[1], n) if "[" in n else n
passivas = {k: [limpo(v[0], 0), limpo(v[1], 1), v[2]] for k, v in passivas.items()}
# Algumas classes têm versão própria da mesma passiva (Bruxa: dano mágico E de lacaio). Fonte: árvore oficial da GGG.
oficial = L("ggg.json")
trad = {**{v["name"]: arv_pt[k]["name"] for k, v in arv.items() if k in arv_pt and v["name"]}, **L("extra_pt.json")}
troca = {}
for c in oficial["classes"]:
    for chave, pares in [(c["name"], c.get("overridePairs"))] + [(x["id"], x.get("overridePairs")) for x in c.get("ascendancies", [])]:
        for de, para in (pares or {}).items():
            n, o = oficial["nodes"].get(de), oficial["skillOverrides"].get(str(para))
            if n and o:
                troca.setdefault(chave, {})[n["id"]] = [limpo(trad.get(o["name"], o["name"]), 0), limpo(o["name"], 1),
                                                        int(bool(o.get("isNotable") or n.get("isNotable")))]
num = {str(v["hash"]): v["id"] for v in arv.values() if v["id"] in passivas and v.get("hash") is not None}
g, g_pt = L("skill_gems.min.json"), L("Portuguese_skill_gems.min.json")
gemas = {k: [g_pt[k]["base_item"]["display_name"], v["base_item"]["display_name"], v.get("tags") or [], v.get("crafting_level") or 0]
         for k, v in g.items() if v.get("base_item") and v["base_item"]["display_name"]}
a, a_pt = L("ascendancies.min.json"), L("Portuguese_ascendancies.min.json")
asc = {k: [a_pt[k]["name"], v["name"]] for k, v in a.items() if v.get("name")}
defesa = {}
for v in L("base_items.min.json").values():
    p = v.get("properties") or {}
    d = [s for s, k in (("es", "energy_shield"), ("armour", "armour"), ("evasion", "evasion")) if p.get(k)]
    if d and v.get("name"):
        defesa[v["name"]] = d
(RAIZ / "oracle" / "builds.json").write_text(json.dumps({"num": num, "passivas": passivas, "troca": troca, "gemas": gemas, "asc": asc, "defesa": defesa},
                                                        ensure_ascii=False, separators=(",", ":")), encoding="utf8")
CLASSES = sorted({re.sub(r"\d.*", "", k) for k in a})
slug = lambda s: re.sub(r"[^a-z]+", "-", s.lower()).strip("-")
por_asc = {slug(n[1]): (re.sub(r"\d.*", "", k), n[1]) for k, n in asc.items()}
cat = {}


def titulo(s):
    s = re.sub(r"-(endgame|leveling|build|guide|2)(?=-|$)", "", s)
    return " ".join(w if w in ("on", "of", "at", "and") else w.capitalize() for w in s.split("-"))


def add(site, url, s, classe, nome_asc):
    cat[url] = {"site": site, "url": url, "nome": titulo(s), "classe": classe, "asc": nome_asc, "campanha": "level" in s or "beginner" in s}


for f in vaults:
    for c, n, s in set(re.findall(r'/poe2/([a-z]+)/([a-z-]+)/([a-z0-9-]+)', f.read_text(encoding="utf8", errors="replace"))):
        if c.capitalize() in CLASSES and n in por_asc:
            add("PoE Vault", f"https://www.poe-vault.com/poe2/{c}/{n}/{s}", s, c.capitalize(), por_asc[n][1])
itens = sorted(cat.values(), key=lambda x: (x["classe"], not x["campanha"], x["asc"], x["nome"]))
# "pronta" = o guia traz build do planejador atual (marcado à parte); mantém o que já se sabe.
prontas = {x["url"] for x in json.loads((RAIZ / "perfis" / "catalogo.json").read_text(encoding="utf8")) if x.get("pronta")}
itens = [{**x, "pronta": True} if x["url"] in prontas else x for x in itens]
(RAIZ / "perfis" / "catalogo.json").write_text(json.dumps(itens, ensure_ascii=False, indent=0), encoding="utf8")
print({k: len(v) for k, v in troca.items()})
print(len(passivas), len(gemas), len(asc), len(defesa), len(itens), [x["url"] for x in itens if not x["classe"]])
print({c: sum(x["classe"] == c for x in itens) for c in CLASSES})
