"""Dano real: conversa com o motor de cálculo do Path of Building (PoE2), que roda num processo separado e sem janela.

O motor é o código oficial do projeto (licença MIT), sem mudanças. Aqui só se monta o personagem e se lê a resposta."""
import ctypes as C
import json
import os
import re
import subprocess
import sys
import threading
from xml.sax.saxutils import escape

from . import builds, leitor
from .pastas import RAIZ

PASTA = RAIZ / "motor"
SLOT = {"principal": "Weapon 1", "secundaria": "Weapon 2", "elmo": "Helmet", "peitoral": "Body Armour", "luvas": "Gloves", "botas": "Boots",
        "cinto": "Belt", "amuleto": "Amulet", "anel1": "Ring 1", "anel2": "Ring 2"}
# O que cada bônus permanente da campanha soma. Os de escolha ficam de fora: não dá para saber qual foi.
DA_CAMPANHA = {"G1_2": "+10% to Cold Resistance", "G1_12": "+30 to Spirit", "G1_15": "+20 to maximum Life", "G2_9_2": "+10% to Lightning Resistance",
               "G3_6_1": "+10% to Fire Resistance", "G3_7": "+30 to Spirit", "G4_4_1": "5% increased maximum Mana",
               "G5_3_1": "5% increased maximum Life", "G5_8_2": "+40 to Spirit"}
ESPERA = 30


def existe():
    return (PASTA / "runtime" / "lua51.dll").exists() and (PASTA / "src" / "HeadlessWrapper.lua").exists()


class ErroMotor(Exception):
    pass


# --- lado de dentro do processo separado
class Lua:
    """O interpretador LuaJIT que vem com o Path of Building."""
    def __init__(self, dll):
        d, V = C.CDLL(str(dll)), C.c_void_p
        d.luaL_newstate.restype, d.luaL_openlibs.argtypes = V, [V]
        d.luaL_loadbuffer.argtypes = [V, C.c_char_p, C.c_size_t, C.c_char_p]
        d.lua_pcall.argtypes, d.lua_settop.argtypes = [V, C.c_int, C.c_int, C.c_int], [V, C.c_int]
        d.lua_getfield.argtypes, d.lua_pushlstring.argtypes = [V, C.c_int, C.c_char_p], [V, C.c_char_p, C.c_size_t]
        d.lua_tolstring.argtypes, d.lua_tolstring.restype = [V, C.c_int, C.POINTER(C.c_size_t)], V
        self.d, self.L = d, d.luaL_newstate()
        d.luaL_openlibs(self.L)

    def _fim(self, erro):
        n = C.c_size_t()
        p = self.d.lua_tolstring(self.L, -1, C.byref(n))
        t = C.string_at(p, n.value).decode("utf8", "replace") if p else ""
        self.d.lua_settop(self.L, 0)
        if erro:
            raise ErroMotor(t)
        return t

    def rodar(self, codigo, nome="ntz"):
        b = codigo.encode()
        return self._fim(self.d.luaL_loadbuffer(self.L, b, len(b), nome.encode()) or self.d.lua_pcall(self.L, 0, 1, 0))

    def chamar(self, funcao, texto):
        b = texto.encode()
        self.d.lua_getfield(self.L, -10002, funcao.encode())          # LUA_GLOBALSINDEX
        self.d.lua_pushlstring(self.L, b, len(b))
        return self._fim(self.d.lua_pcall(self.L, 1, 1, 0))


def servir(entrada, saida):
    """Uma linha de JSON por pedido e uma por resposta, até fecharem a entrada."""
    os.environ.pop("CI", None)                   # o Path of Building muda de comportamento quando vê isto
    codigo = (RAIZ / "oracle" / "motor.lua").read_text(encoding="utf8")
    os.chdir(PASTA / "src")
    if sys.platform == "win32":                  # a versão pronta tira a pasta atual da busca de DLLs; caminho inteiro falharia com acento
        C.windll.kernel32.SetDllDirectoryW(None)
    l = Lua(PASTA / "runtime" / "lua51.dll")
    l.rodar('package.path = "../runtime/lua/?.lua;../runtime/lua/?/init.lua;./?.lua"; package.cpath = "../runtime/?.dll"; arg = {}')
    l.rodar(codigo, "@motor.lua")
    saida.write(b'{"ok": true}\n')
    saida.flush()
    for linha in entrada:
        saida.write(l.chamar("ntz", linha.decode("utf8")).replace("\n", " ").encode() + b"\n")
        saida.flush()


# --- lado do Oracle
def xml(perso, ato, pegas, bonus, itens, classe_asc="", soltos=None):
    """A build no formato do Path of Building. itens: {slot: Item}."""
    num = {v: k for k, v in builds.dados()["num"].items()}
    asc = classe_asc or next((m[1] for i in pegas if (m := re.match(r"Ascendancy([A-Za-z]+\d+)", i))), "")
    classe = re.sub(r"\d.*", "", asc) or "Witch"
    nos = [num[i] for i in pegas if i in num]
    asc_xml = f'ascendancyInternalId="{asc}" ' if asc != classe else 'ascendancyInternalId="" '      # antes da ascendência só existe a classe
    # O arquivo da árvore não diz qual atributo foi escolhido em cada ponto solto: vem de `soltos`, deduzido da tela do personagem.
    nomes, fila = builds.dados()["passivas"], dict(soltos or {})
    listas = {"str": [], "dex": [], "int": []}
    for i in pegas:
        if i in num and nomes[i][1] == "Attribute":
            a = next((a for a, n in fila.items() if n > 0), "int")
            fila[a] = fila.get(a, 0) - 1
            listas[a].append(num[i])
    listas = {a: ",".join(v) for a, v in listas.items()}
    pecas, usos = [], []
    for n, (slot, it) in enumerate(itens.items(), 1):
        pecas.append(f'<Item id="{n}">\n{escape(leitor.em_ingles(it))}\n</Item>')
        usos.append(f'<Slot name="{SLOT[slot]}" itemId="{n}"/>')
    extras = "\n".join(DA_CAMPANHA[b] for b in bonus if b in DA_CAMPANHA)
    return (f'<?xml version="1.0" encoding="UTF-8"?><PathOfBuilding2><Build level="{perso["nivel"]}" targetVersion="0_1" className="{classe}" '
            f'mainSocketGroup="1" viewMode="ITEMS" characterLevelAutoMode="false"/>'
            f'<Tree activeSpec="1"><Spec treeVersion="1_0" classInternalId="{classe}" {asc_xml}nodes="{",".join(nos)}">'
            f'<Overrides><AttributeOverride strNodes="{listas["str"]}" dexNodes="{listas["dex"]}" intNodes="{listas["int"]}"/></Overrides></Spec></Tree>'
            f'<Items activeItemSet="1">{"".join(pecas)}<ItemSet id="1" useSecondWeaponSet="false">{"".join(usos)}</ItemSet></Items>'
            f'<Config activeConfigSet="1"><ConfigSet id="1" title="NTZ"><Input name="resistancePenalty" number="{-10 * (min(max(ato, 1), 7) - 1)}"/>'
            f'<Input name="enemyIsBoss" string="None"/><CustomModifierBlock title="Campanha" enabled="true">{escape(extras)}</CustomModifierBlock>'
            f'</ConfigSet></Config>'
            f'</PathOfBuilding2>')


def soltos(perso, base, total, ponto=5):
    """Quantos pontos soltos foram para cada atributo: a diferença entre a tela do jogo e a conta sem eles."""
    falta = {a: max(0.0, (perso.get(a, 0) - base.get(a.capitalize(), 0)) / ponto) for a in ("str", "dex", "int")}
    r = {a: 0 for a in falta}
    for _ in range(total):
        a = max(falta, key=lambda k: falta[k] - r[k])
        r[a] += 1
    return r


def comparar(r):
    """(dano %, vida efetiva %, [(habilidade, %)]) a partir da resposta de trocar(); dano None quando a build não causa dano na conta."""
    a, b = r["base"], r["novo"]
    pct = lambda x, y: (y / x - 1) * 100 if x else None
    antes = {h["nome"]: h["dps"] for h in a["habilidades"] if not h["nome"].startswith("Full ")}
    depois = {h["nome"]: h["dps"] for h in b["habilidades"]}
    habs = [(n, pct(v, depois.get(n, 0))) for n, v in antes.items() if v]
    return pct(a["total"], b["total"]), pct(a.get("TotalEHP", 0), b.get("TotalEHP", 0)), habs


def veredito(atual, dano, vida, folga=3.0, claro=5.0):
    """A conta só vence a estimativa quando é clara: um lado muda bem e o outro não piora (ou não compensa)."""
    if atual not in ("troca", "empate", "manter") or dano is None or vida is None:
        return atual
    if dano <= -claro and vida <= folga or vida <= -claro and dano <= folga:
        return "manter"
    if dano >= claro and vida >= -folga or vida >= claro and dano >= -folga:
        return "troca"
    return atual


class Motor:
    """Abre o processo na primeira conta. As chamadas esperam a resposta: use fora da janela principal."""
    def __init__(self):
        self.p, self.trava, self.montado = None, threading.Lock(), None

    def _abrir(self):
        cmd = [sys.executable, "--motor"] if getattr(sys, "frozen", False) else [
            sys.executable.replace("pythonw", "python"), "-X", "utf8", str(RAIZ / "ntz_oracle.pyw"), "--motor"]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
        self.montado = None
        self._ler()

    def _ler(self):
        t = threading.Timer(ESPERA, self.p.kill)               # travou: derruba, e a leitura abaixo termina
        t.start()
        try:
            linha = self.p.stdout.readline()
        finally:
            t.cancel()
        if not linha:
            self.p = None
            raise ErroMotor("o motor fechou")
        r = json.loads(linha)
        if not r["ok"]:
            raise ErroMotor(r["erro"])
        return r.get("r")

    def _pedir(self, **p):
        if not self.p or self.p.poll() is not None:
            self._abrir()
        try:
            self.p.stdin.write(json.dumps(p, ensure_ascii=False).encode() + b"\n")
            self.p.stdin.flush()
        except OSError as e:
            self.p = None
            raise ErroMotor(str(e)) from e
        return self._ler()

    def montar(self, texto, gemas, nivel):
        """Só remonta quando algo do personagem mudou."""
        with self.trava:
            return self._montar(texto, gemas, nivel)

    def _montar(self, texto, gemas, nivel):
        chave = (texto, json.dumps(gemas), nivel)
        if not self.montado or self.montado[0] != chave or not self.p or self.p.poll() is not None:
            r = self._pedir(cmd="montar", xml=texto, gemas=gemas, nivel=nivel)
            self.montado = (chave, r)
        return self.montado[1]

    def trocar(self, texto, gemas, nivel, slot, item):
        with self.trava:
            self._montar(texto, gemas, nivel)
            return self._pedir(cmd="trocar", slot=SLOT[slot], item=leitor.em_ingles(item) if item else "")

    def fechar(self):
        p, self.p = self.p, None
        if p:
            p.kill()

    def personagem(self, est, b, itens):
        """Monta a partir do que o Oracle já sabe. Devolve (texto, gemas, nível, resposta) para usar em trocar()."""
        perso, ato = est["perso"], est.get("ato") or 1
        pegas = [i for i in est.get("pegas", [])]
        gemas = [{"id": i, "suportes": s} for i, s in b["gemas"]]
        # Bônus de atos que já ficaram para trás contam como feitos; do ato atual, só os marcados.
        bonus = sorted({*est.get("bonus", []), *(i for i in DA_CAMPANHA if int(i[1]) < ato)})
        nivel, asc = perso["nivel"], next((b["asc"] for i in pegas if i.startswith("Ascendancy")), "") or re.sub(r"\d.*", "", b["asc"])
        n = sum(builds.dados()["passivas"].get(i, ("", ""))[1] == "Attribute" for i in pegas)
        with self.trava:
            livres = [i for i in pegas if builds.dados()["passivas"].get(i, ("", ""))[1] != "Attribute"]
            s = {}
            if n:
                r = self._montar(xml(perso, ato, livres, bonus, itens, asc), [], nivel)
                s = soltos(perso, r["base"], n)
            texto = xml(perso, ato, pegas, bonus, itens, asc, s)
            return texto, gemas, nivel, self._montar(texto, gemas, nivel)
