"""Baixa a build de um guia do PoE Vault, a pedido do jogador: um clique, um guia. Não varre o site.

A página do guia aponta para o planejador do site; pedimos a ele a mesma build que o navegador pede e
gravamos no formato .build do jogo, igual ao botão "Export .build" de lá."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from . import builds
from .pastas import DADOS, VERSAO

SITE = "https://www.poe-vault.com"
PLANO = SITE + "/poe2/tools/build-planner"
GEMAS = "https://static.icy-veins.com/wp/static/poe/data/{v}/{n}.json"
MEMORIA = DADOS / "poevault.json"
ACAO = "40b008f2dec1f3701d7a10b59a18c376ef30085d47"      # muda quando o site é atualizado; aí achamos a nova
MAXIMO = 8_000_000
UID = re.compile(r"build-planner\?uid=([A-Za-z0-9_-]{12})(?![A-Za-z0-9_-])")
ROMANO = ["", "I", "II", "III", "IV", "V", "VI"]
CASAS = {"helmet": ("Helm1", 0), "body": ("BodyArmour1", 0), "gloves": ("Gloves1", 0), "boots": ("Boots1", 0),
         "amulet": ("Amulet1", 0), "ring1": ("Ring1", 0), "ring2": ("Ring2", 0), "belt": ("Belt1", 0),
         "flask_life": ("Flask1", 0), "flask_mana": ("Flask1", 1), "charm1": ("Charm1", 0), "charm2": ("Charm1", 1),
         "charm3": ("Charm1", 2)}


class SemBuild(Exception):
    """O guia existe, mas não traz uma build do planejador."""


def pedir(url, dados=None, **cab):
    if not url.startswith((SITE + "/", "https://static.icy-veins.com/")):
        raise ValueError("endereço fora do PoE Vault")
    req = urllib.request.Request(url, data=dados, headers={"User-Agent": f"ntz-oracle/{VERSAO}", **cab})
    with urllib.request.urlopen(req, timeout=20) as r:
        b = r.read(MAXIMO + 1)
    if len(b) > MAXIMO:
        raise ValueError("resposta grande demais")
    return b.decode("utf8", "replace")


def _memoria():
    try:
        m = json.loads(MEMORIA.read_text(encoding="utf8"))
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def _lembrar(**k):
    MEMORIA.parent.mkdir(parents=True, exist_ok=True)
    MEMORIA.write_text(json.dumps({**_memoria(), **k}), encoding="utf8")


def achar_acao(pedir=pedir):
    pagina = pedir(PLANO)
    for c in sorted(set(re.findall(r"/poe2/_next/static/chunks/[\w()/.%-]+?\.js", pagina))):
        m = re.search(r'createServerReference\)\("([0-9a-f]{40,44})"[^()]*"loadBuildPlannerBuild"\)', pedir(SITE + c))
        if m:
            return m[1]
    raise ValueError("o PoE Vault mudou o planejador")


def ler_resposta(txt):
    for linha in txt.split("\n"):
        v = linha.partition(":")[2]
        if v.startswith('{"success"'):
            r = json.loads(v)
            if r.get("success") and isinstance(r.get("build"), dict):
                return r["build"]
            raise SemBuild(str(r.get("error", ""))[:80])
    return None


def buscar(uid, pedir=pedir):
    def tentar(acao):
        try:
            return ler_resposta(pedir(PLANO, json.dumps([uid]).encode(), **{
                "Next-Action": acao, "Accept": "text/x-component", "Content-Type": "text/plain;charset=UTF-8"}))
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 500):
                return None
            raise
    b = tentar(_memoria().get("acao", ACAO))
    if b is None:
        nova = achar_acao(pedir)
        b = tentar(nova)
        if b is None:
            raise ValueError("o PoE Vault mudou o planejador")
        _lembrar(acao=nova)
    return b


def tabela_gemas(versao, pedir=pedir):
    """{número no site: id do jogo}. Uma leitura por versão do jogo; depois fica guardada."""
    if not re.fullmatch(r"[0-9a-z.]{1,12}", versao):
        raise ValueError("versão estranha")
    m = _memoria()
    if m.get("versao") != versao:
        t = {}
        for n in ("support_gems", "skill_gems"):
            for g in json.loads(pedir(GEMAS.format(v=versao, n=n))):
                if g.get("id"):
                    t[str(g["idx"])] = g["id"]
        _lembrar(versao=versao, gemas=t)
        return t
    return m["gemas"]


def _mods(item):
    r = [f"Grants Skill: {item['gs']}"] if item.get("gs") else []
    for t in ("enchant", "implicit", "fractured", "explicit", "crafted"):
        for m in (item.get("m") or {}).get(t) or []:
            if isinstance(m, str):
                r.append(m)
            elif isinstance(m, dict) and m.get("k"):
                rolos, faixas = m.get("ro") or [], m.get("rg") or []
                vals = iter([x if x is not None else (faixas[i][1] if i < len(faixas) else "#") for i, x in enumerate(rolos)]
                            or [f[1] for f in faixas])
                r.append(re.sub("#", lambda _: str(next(vals, "#")), m["k"]))
    return r


def _limpo(t):
    return str(t).replace("{", "(").replace("}", ")")


def _item(casa, i):
    (onde, x), d = CASAS[casa] if casa in CASAS else (casa, 0), {}
    d["inventory_id"] = onde
    if x:
        d["slot_x"] = x
    linhas = []
    if i.get("r") == "unique" and i.get("n"):
        d["unique_name"] = i["n"]
    else:
        n, b = i.get("n"), i.get("b") or ""
        linhas = ["<b>{%s}" % _limpo(f"{n}, {b}" if n and n != b else b)] + [_limpo(m) for m in _mods(i)]
    if (i.get("no") or "").strip():
        linhas.append("<i>{%s}" % _limpo(i["no"].strip()))
    if linhas:
        d["additional_text"] = "<m>{%s}" % "\n".join(linhas)
    return d


def converter(b, titulo, link, gemas):
    """[.build de cada fase] a partir do que o planejador devolve."""
    num, asc = builds.dados()["num"], builds.dados()["asc"]
    nome_asc = str(b.get("asc") or "").replace("-", " ").lower()
    ida = next((k for k, v in asc.items() if v[1].lower().replace("-", " ") == nome_asc), None)
    classe = str(b.get("cls") or "").capitalize()
    r, fases = [], [v for v in b.get("vs") or [] if isinstance(v, dict)]
    for v in fases:
        gid = lambda x: gemas.get(str(x)) if isinstance(x, int) else gid(x.get("id")) if isinstance(x, dict) else x
        arv = v.get("t") or {}
        ts = arv.get("ts") or []
        t = ts[min(arv.get("i") or 0, len(ts) - 1)] if ts else {}
        passivas = []
        for n, conj in t.get("an") or []:
            if str(n) in num:
                p = {"id": num[str(n)]}
                at = (t.get("at") or {}).get(str(n))
                if at:
                    p["additional_text"] = "<m>{<b>{%s}}" % _limpo(at.replace("-", " ").capitalize())
                if conj:
                    p["weapon_set"] = conj
                passivas.append(p)
        cheias = [s for s in v.get("s") or [] if any(x and x[0] is not None for x in s.get("slots") or [])]
        habs = []
        for s in (cheias[-1]["slots"] if cheias else []):
            ids = [gid(x) for x in s or [] if x is not None]
            if ids and ids[0]:
                sup = [x for x in ids[1:] if x]
                habs.append({"id": ids[0], "support_skills": sup} if sup else ids[0])
        eq, fora = v.get("g") or {}, []
        itens = [_item(c, i) for c, i in (eq.get("s") or {}).items() if i and c in CASAS]
        for k, casa in (("set1", "Weapon1"), ("set2", "Weapon2")):
            armas = (eq.get("ws") or {}).get(k) or {}
            if armas.get("weapon1"):
                itens.append(_item(casa, armas["weapon1"]))
            if armas.get("weapon2"):
                i = armas["weapon2"]
                fora.append("\n".join([f"Weapon Set {k[-1]} Weapon 2: {i.get('b') or i.get('n')}"] + ["  " + m for m in _mods(i)]
                                      + (["  Note: " + i["no"].strip()] if (i.get("no") or "").strip() else [])))
        if passivas or habs:
            fase = re.sub(r"\bact\s+(IV|V?I{0,3})\b", lambda m: f"Act {ROMANO.index(m[1].upper())}" if m[1] else m[0], str(v.get("n") or ""), flags=re.I)
            nome = titulo + (f" - {fase}" if len(fases) > 1 and fase else "")
            r.append({"name": nome, "link": link, "description": "\n\n".join(filter(None, [str(v.get("no") or "").strip(),
                                                                       "Other gear:\n" + "\n".join(fora) if fora else ""])),
                      "ascendancy": ida or classe, "passives": passivas, "skills": habs, "inventory_slots": itens})
    if not r:
        raise SemBuild("vazia")
    return r


def guia(url, titulo, pedir=pedir):
    """Do endereço do guia às fases da build, prontas para gravar."""
    if not url.startswith(SITE + "/poe2/"):
        raise ValueError("endereço fora do PoE Vault")
    uids = list(dict.fromkeys(UID.findall(pedir(url))))
    if not uids:
        raise SemBuild("sem planejador")
    b = buscar(uids[0], pedir)
    return converter(b, titulo, f"{PLANO}?uid={uids[0]}", tabela_gemas(str(b.get("ver") or "1.0.0.2"), pedir))


def _link(arq):
    try:
        return json.loads(arq.read_text(encoding="utf-8-sig")).get("link")
    except (OSError, ValueError, AttributeError, RecursionError):
        return None


def guardar(fases, titulo, destino=None):
    """Grava na pasta do jogo. Só atualiza arquivos que vieram deste mesmo guia; os outros ficam intactos."""
    d = destino or builds.pasta()
    d.mkdir(parents=True, exist_ok=True)
    limpo = lambda n: re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", n).strip(" .")[:120] or "Build"
    n = 1
    while True:
        base = titulo if n == 1 else f"{titulo} {n}"
        nomes = [base + f["name"][len(titulo):] for f in fases]
        alvos = [d / f"{limpo(x)}.build" for x in nomes]
        if all(not a.exists() or _link(a) == fases[0]["link"] for a in alvos):
            break
        n += 1
    lista = []
    for f, nome, a in zip(fases, nomes, alvos):
        tmp = a.with_suffix(".tmp")
        tmp.write_text(json.dumps({**f, "name": nome}, ensure_ascii=False, indent=2), encoding="utf8")
        tmp.replace(a)
        lista.append(builds.ler(a))
    return builds.principal([b for b in lista if b])
