"""Janela do site oficial de trade por cima do jogo, já com a pesquisa feita.

A GGG não permite que programas consultem o trade por dentro (Termos de Uso, 7i). Por isso aqui quem pesquisa é a página
oficial, aberta no Edge que já vem no Windows: o Oracle só escolhe a pesquisa e o lugar da janela, e não lê nada dela."""
import ctypes
import os
import subprocess
import time
import webbrowser
from ctypes import wintypes
from pathlib import Path

from .pastas import DADOS
from .sobreposicao import WIN, area_jogo, jogo_na_frente

LARGURA = 620
NA_FRENTE, NORMAL = -1, -2                       # HWND_TOPMOST e HWND_NOTOPMOST
if WIN:
    u = ctypes.WinDLL("user32")
    _ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    u.EnumWindows.argtypes = [_ENUM, wintypes.LPARAM]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.GetForegroundWindow.restype = wintypes.HWND
    u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    u.IsWindow.argtypes = u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]


def edge():
    for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        p = Path(os.environ.get(v, "")) / "Microsoft/Edge/Application/msedge.exe"
        if os.environ.get(v) and p.exists():
            return p
    return None


def lugar(area):
    """Encostada na direita do jogo, onde fica o inventário, sem passar da metade da tela."""
    e, t, d, b = area
    larg, alt = min(LARGURA, (d - e) // 2), (b - t) * 85 // 100
    return d - larg - 10, t + (b - t - alt) // 2, larg, alt


class Mercado:
    def __init__(self):
        self.pids, self.h, self.velhas, self.area, self.limite, self.frente = set(), None, set(), None, 0, None

    def _janelas(self):
        r, b = set(), ctypes.create_unicode_buffer(64)

        def ver(h, _):
            p = wintypes.DWORD()
            u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value in self.pids and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
                u.GetClassNameW(h, b, 64)
                if b.value.startswith("Chrome_WidgetWin"):
                    r.add(h)
            return True
        u.EnumWindows(_ENUM(ver), 0)
        return r

    def abrir(self, url, area=None):
        """Sem Edge ou sem o jogo aberto, usa o navegador de sempre."""
        exe, self.area = WIN and edge(), area or area_jogo()
        if not exe or not self.area:
            return webbrowser.open(url)
        self.velhas = self._janelas()            # fecham quando a nova aparecer: fechar antes encerraria o Edge no meio da abertura
        x, y, w, h = lugar(self.area)
        try:
            self.pids.add(subprocess.Popen([str(exe), f"--app={url}", f"--user-data-dir={DADOS / 'navegador'}", f"--window-position={x},{y}",
                                            f"--window-size={w},{h}", "--no-first-run", "--no-default-browser-check",
                                            "--disable-background-mode"]).pid)
        except OSError:
            return webbrowser.open(url)
        self.h, self.limite = None, time.time() + 20

    def acompanhar(self):
        """Chamado de tempos em tempos: acha a janela nova e só a deixa por cima enquanto se está no jogo ou nela."""
        if not self.h:
            if time.time() > self.limite:
                return
            novas = self._janelas() - self.velhas
            if not novas:
                return
            self.h, self.frente = novas.pop(), None
            for h in self.velhas:
                u.PostMessageW(h, 0x10, 0, 0)
            u.SetWindowPos(self.h, None, *lugar(self.area), 0x14)      # sem mudar a ordem nem tomar o foco
        if not u.IsWindow(self.h):
            self.h, self.limite = None, 0
            return
        frente = jogo_na_frente() or u.GetForegroundWindow() == self.h
        if frente != self.frente:
            self.frente = frente
            u.SetWindowPos(self.h, NA_FRENTE if frente else NORMAL, 0, 0, 0, 0, 0x13)

    def fechar(self):
        for h in self._janelas() if WIN else ():
            u.PostMessageW(h, 0x10, 0, 0)        # WM_CLOSE, só nas janelas que o Oracle abriu
        self.h, self.limite = None, 0
