"""Lê um filtro como o jogo lê (de cima para baixo) e diz qual bloco pega cada item. Só para testes."""
import operator
import re

OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "=": operator.eq, "==": operator.eq}
ORDEM = {"Normal": 0, "Magic": 1, "Rare": 2, "Unique": 3}
ESTILO = ("Set", "Play", "Minimap", "DisableDrop", "EnableDrop", "CustomAlert")


def ler(txt):
    blocos = []
    for n, l in enumerate(txt.splitlines(), 1):
        c = re.sub(r'("[^"]*")|#.*', lambda m: m[1] or "", l).strip()
        if not c:
            continue
        w, *_ = c.split()
        if w in ("Show", "Hide"):
            blocos.append({"acao": w, "nome": l.strip(), "linha": n, "conds": [], "continua": False, "tam": None})
        elif w == "Continue":
            blocos[-1]["continua"] = True
        elif w.startswith(ESTILO):
            if w == "SetFontSize":
                blocos[-1]["tam"] = int(c.split()[1])
        else:
            m = re.match(r"(\w+)\s*(>=|<=|==|!=|=|>|<|!)?\s*(.*)", c)
            v = re.findall(r'"([^"]*)"|(\S+)', m[3])
            blocos[-1]["conds"].append((m[1], m[2] or "", [a or b for a, b in v]))
    return blocos


def bate(cond, item):
    k, op, vs = cond
    x = item.get(k)
    if k in ("Class", "BaseType"):
        ok = x in vs if op in ("==", "!=") else any(v in x for v in vs)
        return ok != (op in ("!", "!="))
    if k == "Rarity":
        x = x or "Normal"
        return x in vs if op in ("", "==", "=") else OPS[op](ORDEM[x], ORDEM[vs[0]])
    if vs and vs[0] in ("True", "False"):
        return bool(x) == (vs[0] == "True")
    if vs and re.fullmatch(r"-?\d+", vs[-1]):
        return any(OPS[op or "="](x or 0, int(v)) for v in vs if re.fullmatch(r"-?\d+", v))
    return bool(x)                               # condição que os itens de exemplo não têm


def ver(blocos, item):
    """(aparece, bloco que decidiu, tamanho da letra)."""
    tam = None
    for b in blocos:
        if all(bate(c, item) for c in b["conds"]):
            tam = b["tam"] or tam
            if not b["continua"]:
                return b["acao"] == "Show", b, tam
    return True, None, tam
