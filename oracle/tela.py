"""Lê a tela de personagem (tecla C) quando o jogador aperta a tecla de leitura: uma foto por aperto, nada além disso.

A foto é da janela do jogo como aparece no monitor (não acessa o processo do jogo), fica só o tempo da leitura e é apagada.
Quem lê o texto é o próprio Windows. As posições são as da tela com 1080 de altura; o jogo aumenta tudo junto com a altura."""
import collections
import ctypes
import difflib
import os
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes
from pathlib import Path

ROTEIRO = Path(__file__).with_name("ler_tela.ps1")
LARGURA, ALTURA = 657, 620                     # pedaço da tela onde fica o painel de personagem
CAMPOS = {"nome": (170, 92, 320, 32), "nivel": (66, 122, 200, 28), "liga": (66, 172, 210, 28), "str": (505, 122, 80, 28),
          "dex": (505, 146, 80, 28), "int": (505, 169, 80, 28), "espirito": (505, 284, 105, 30), "fogo": (190, 468, 125, 36),
          "gelo": (480, 468, 128, 36), "raio": (190, 526, 125, 36), "caos": (480, 526, 128, 36)}
ESCALAS = (2, 3, 4, 5, 6)
RES = ("fogo", "gelo", "raio", "caos")


def porcento(t):
    """'-10%' -> -10. O leitor do Windows costuma ver o sinal de % como '0/0', '0/6' ou '96'."""
    m = re.fullmatch(r"([-\u2010-\u2015\u2212]?)(\d*?)(?:%|0/[06]|96)", t.strip("()[] ").replace("O", "0").replace("o", "0"))
    if not m or len(m[2]) > 3:
        return None
    return (-1 if m[1] else 1) * int(m[2] or 0)


def interpretar(lido):
    """{campo: [textos de cada ampliação]} -> valores. Vale o que mais leituras concordam; o que não deu para ler fica de fora."""
    voto = lambda l: collections.Counter(l).most_common(1)[0][0] if l else None
    r = {}
    for k in ("str", "dex", "int", "espirito"):
        v = voto([int(m[0]) for t in lido.get(k, []) for m in [re.fullmatch(r"\D{0,2}(\d{1,4})\D{0,2}", t)] if m for m in [re.search(r"\d+", t)]])
        if v is not None:
            r[k] = v
    for k in RES:
        fora, dentro = [], []                    # "23% (30%)": fora do parêntese é o que vale, com o teto do jogo
        for t in lido.get(k, []):
            for p in t.split():
                v = porcento(p)
                if v is not None:
                    (dentro if "(" in p or ")" in p else fora).append(v)
        v = voto(fora) if fora else voto(dentro)
        if v is not None:
            r[k] = max(-200, min(v, 90))
    niveis = [int(m[1]) for t in lido.get("nivel", []) for m in [re.search(r"(?<!\d)(\d{1,3})(?!\d)", t)] if m and 1 <= int(m[1]) <= 100]
    if niveis:
        r["nivel"] = voto(niveis)
    for k in ("nome", "liga"):
        v = voto([t.strip() for t in lido.get(k, []) if len(t.strip()) > 2])
        if v:
            r[k] = v
    r["classe"] = voto([re.sub(r"^.*?\d+\s*", "", t).strip(" <>") for t in lido.get("nivel", []) if re.search(r"\d", t)]) or ""
    return r


def valida(r):
    """É mesmo a tela de personagem? Precisa de nível e de pelo menos dois atributos."""
    return "nivel" in r and sum(k in r for k in ("str", "dex", "int")) >= 2


def parecido(t, nomes, minimo=0.7):
    """O nome conhecido mais parecido com o que foi lido (o leitor troca l por i, por exemplo)."""
    limpo = lambda x: re.sub(r"[\W_]", "", x).casefold()
    por = {limpo(n): n for n in nomes}
    a = difflib.get_close_matches(limpo(t), por, 1, minimo)
    return por[a[0]] if a else None


def ler_imagem(arq, altura):
    """Lê os campos de uma foto BMP. altura: a da janela do jogo."""
    f = altura / 1080
    pedidos = ";".join(f"{k},{x * f:.0f},{y * f:.0f},{l * f:.0f},{a * f:.0f},{e / f:.4f}" for k, (x, y, l, a) in CAMPOS.items() for e in ESCALAS)
    p = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "-"], input=ROTEIRO.read_text(encoding="utf8"),
                       capture_output=True, text=True, encoding="utf8", errors="replace", timeout=30,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), env={**os.environ, "NTZ_TELA": str(Path(arq)), "NTZ_REGIOES": pedidos})
    linhas = {}
    for l in p.stdout.splitlines():
        c = l.split("\t")
        if len(c) == 3 and c[0].isdigit():
            linhas.setdefault(int(c[0]), []).append((int(c[1]), c[2]))
    if not linhas and p.stderr.strip():
        raise OSError("sem-ocr" if "sem-ocr" in p.stderr else p.stderr.strip()[:120])
    lido, n = {}, 0
    for k in CAMPOS:
        for _ in ESCALAS:
            if n in linhas:
                lido.setdefault(k, []).append(" ".join(t for _, t in sorted(linhas[n])))
            n += 1
    return interpretar(lido)


def fotografar(arq, classe="POEWindowClass"):
    """Grava em BMP o pedaço da janela do jogo onde fica o painel. Devolve a altura da janela, ou None sem o jogo."""
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    P = ctypes.c_void_p
    u.FindWindowW.restype, u.FindWindowW.argtypes = P, [wintypes.LPCWSTR, wintypes.LPCWSTR]
    u.GetClientRect.argtypes, u.ClientToScreen.argtypes = [P, P], [P, P]
    u.GetDC.restype, u.GetDC.argtypes, u.ReleaseDC.argtypes = P, [P], [P, P]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = P, [P]
    g.CreateCompatibleBitmap.restype, g.CreateCompatibleBitmap.argtypes = P, [P, ctypes.c_int, ctypes.c_int]
    g.SelectObject.restype, g.SelectObject.argtypes = P, [P, P]
    g.BitBlt.argtypes = [P] + [ctypes.c_int] * 4 + [P, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
    g.GetDIBits.argtypes = [P, P, wintypes.UINT, wintypes.UINT, P, P, wintypes.UINT]
    g.DeleteObject.argtypes = g.DeleteDC.argtypes = [P]
    h, r, p = u.FindWindowW(classe, None), wintypes.RECT(), wintypes.POINT()
    if not h or not u.GetClientRect(h, ctypes.byref(r)) or r.bottom < 400:
        return None
    u.ClientToScreen(h, ctypes.byref(p))
    f = r.bottom / 1080
    l, a = min(r.right, round(LARGURA * f)), min(r.bottom, round(ALTURA * f))
    tela = u.GetDC(None)
    dc, bmp = g.CreateCompatibleDC(tela), g.CreateCompatibleBitmap(tela, l, a)
    velho = g.SelectObject(dc, bmp)
    try:
        ok = g.BitBlt(dc, 0, 0, l, a, tela, p.x, p.y, 0x00CC0020)
        g.SelectObject(dc, velho)
        cab = ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, l, a, 1, 32, 0, l * a * 4, 0, 0, 0, 0), 40)
        px = ctypes.create_string_buffer(l * a * 4)
        if not ok or not g.GetDIBits(dc, bmp, 0, a, px, cab, 0):
            raise OSError("foto")
    finally:
        g.DeleteObject(bmp)
        g.DeleteDC(dc)
        u.ReleaseDC(None, tela)
    with open(arq, "wb") as s:
        s.write(b"BM" + struct.pack("<IHHI", 54 + len(px), 0, 0, 54) + cab.raw + px.raw)
    return r.bottom


def ler_personagem():
    """Uma foto, uma leitura. Devolve os valores ou None se a tela de personagem não estiver aberta."""
    d = tempfile.mkdtemp(prefix="ntz-oracle-")
    arq = Path(d) / "tela.bmp"
    try:
        altura = fotografar(arq)
        r = ler_imagem(arq, altura) if altura else {}
        return r if valida(r) else None
    finally:
        arq.unlink(missing_ok=True)
        os.rmdir(d)


class Tecla:
    """Tecla de leitura. Só fica reservada enquanto o jogo está na frente; fora dele a tecla é do Windows."""
    def __init__(self, nome, na_frente):
        m = re.fullmatch(r"F([1-9]|1[0-2])", str(nome).upper())
        self.vk, self.na_frente, self.apertada, self.vivo = 0x6F + int(m[1]) if m else 0x77, na_frente, False, True
        if sys.platform == "win32":
            threading.Thread(target=self.ouvir, daemon=True).start()

    def ouvir(self):
        u, msg, presa = ctypes.WinDLL("user32"), wintypes.MSG(), False
        while self.vivo:
            frente = self.na_frente()
            if frente != presa:
                presa = bool(u.RegisterHotKey(None, 1, 0x4000, self.vk)) if frente else (u.UnregisterHotKey(None, 1), False)[1]
            while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == 0x0312:
                    self.apertada = True
            time.sleep(0.08)
