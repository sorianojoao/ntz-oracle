"""Atalhos do teclado dentro do jogo, no mesmo estilo do Exiled Exchange 2.

Cada aperto do jogador vira no máximo uma ação: copiar o item sob o mouse ou mandar um comando no chat. Nada roda sozinho."""
import ctypes
import re
import sys
import threading
import time
from ctypes import wintypes

WIN = sys.platform == "win32"
MODS = {"Alt": (1, 0x12), "Ctrl": (2, 0x11), "Shift": (4, 0x10)}
ENTER, CTRL, ALT, C, V = 0x0D, 0x11, 0x12, 0x43, 0x56
PADRAO = {"item": "Ctrl+D", "item_fixo": "Ctrl+Alt+D", "painel": "Shift+Space", "refugio": "F5", "restam": "F6", "filtro": "F7", "personagem": "F8"}
DO_JOGO = {"Ctrl+C", "Ctrl+V", "Ctrl+A", "Ctrl+F", "Ctrl+Enter", "Enter", "Space"}      # o jogo usa: nunca reservar


def ler(texto):
    """"Ctrl+Alt+D" -> (modificadores, código), ou None se não for um atalho aceitável."""
    partes = [p.strip().capitalize() for p in str(texto).split("+")]
    *mods, tecla = partes
    if not all(m in MODS for m in mods) or "+".join(partes) in DO_JOGO:
        return None
    f = re.fullmatch(r"F([1-9]|1[0-2])", tecla)
    vk = 0x6F + int(f[1]) if f else 0x20 if tecla == "Space" else ord(tecla) if re.fullmatch(r"[A-Z0-9]", tecla) else None
    if vk is None or (not mods and not f):       # letra sozinha roubaria a tecla de quem está digitando
        return None
    return sum(MODS[m][0] for m in set(mods)), vk


class Atalhos:
    """Só ficam reservados enquanto o jogo está na frente; fora dele as teclas são do Windows."""
    def __init__(self, teclas, na_frente):
        self.na_frente, self.fila, self.ocupados, self.vivo = na_frente, [], set(), True
        self.teclas = {}
        for nome, texto in teclas.items():
            t = ler(texto) or ler(PADRAO[nome])
            if t not in self.teclas.values():
                self.teclas[nome] = t
        if WIN:
            threading.Thread(target=self.ouvir, daemon=True).start()

    def ouvir(self):
        u, msg, presas = ctypes.WinDLL("user32"), wintypes.MSG(), {}
        nomes = list(self.teclas)
        while self.vivo:
            frente = self.na_frente()
            if frente and not presas:
                for i, n in enumerate(nomes, 1):
                    presas[i] = bool(u.RegisterHotKey(None, i, 0x4000 | self.teclas[n][0], self.teclas[n][1]))      # 0x4000: segurar não repete
                self.ocupados = {n for i, n in enumerate(nomes, 1) if not presas[i]}
            elif not frente and presas:
                for i, ok in presas.items():
                    if ok:
                        u.UnregisterHotKey(None, i)
                presas = {}
            while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                if msg.message == 0x0312 and 1 <= msg.wParam <= len(nomes):
                    self.fila.append(nomes[msg.wParam - 1])
            time.sleep(0.02)


class _TECLADO(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD), ("tempo", wintypes.DWORD), ("extra", ctypes.c_void_p)]


class _MOUSE(ctypes.Structure):                  # não é usado; só dá o tamanho certo à união
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG), ("d", wintypes.DWORD), ("f", wintypes.DWORD), ("t", wintypes.DWORD), ("e", ctypes.c_void_p)]


class _UNIAO(ctypes.Union):
    _fields_ = [("k", _TECLADO), ("m", _MOUSE)]


class _ENTRADA(ctypes.Structure):
    _fields_ = [("tipo", wintypes.DWORD), ("u", _UNIAO)]


def segurando(vk):
    return WIN and bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def enviar(passos):
    """passos: [(código, desce?)]"""
    if not WIN or not passos:
        return 0
    u = ctypes.windll.user32
    l = (_ENTRADA * len(passos))()
    for x, (vk, desce) in zip(l, passos):
        x.tipo, x.u.k = 1, _TECLADO(vk, u.MapVirtualKeyW(vk, 0), 0 if desce else 2, 0, None)
    return u.SendInput(len(passos), l, ctypes.sizeof(_ENTRADA))


def passos_copiar(solta, ctrl):
    """Solta a letra do atalho e aperta C com Ctrl. Se o jogador já segura Ctrl, não mexe nele."""
    return [(solta, False)] + ([] if ctrl else [(CTRL, True)]) + [(C, True), (C, False)] + ([] if ctrl else [(CTRL, False)])


def copiar_item(solta):
    enviar(passos_copiar(solta, segurando(CTRL)))


def abrir_chat():
    enviar([(ENTER, True), (ENTER, False)])


def colar_e_enviar():
    enviar([(CTRL, True), (V, True), (V, False), (CTRL, False), (ENTER, True), (ENTER, False)])
