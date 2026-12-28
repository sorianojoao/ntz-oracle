"""Caixinha transparente que aparece ao lado do mouse, por cima do jogo, sem roubar o foco dele."""
import ctypes
import sys
import tkinter as tk
from ctypes import wintypes

WIN = sys.platform == "win32"
MARGEM, PERTO, FOLGA, LARG = 28, 90, 40, 360
if WIN:
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetClassNameW.argtypes = u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetParent.restype, u.GetParent.argtypes = wintypes.HWND, [wintypes.HWND]
    u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    u.FindWindowW.restype, u.FindWindowW.argtypes = wintypes.HWND, [wintypes.LPCWSTR, wintypes.LPCWSTR]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    u.MonitorFromPoint.restype, u.MonitorFromPoint.argtypes = wintypes.HMONITOR, [wintypes.POINT, wintypes.DWORD]


def jogo_na_frente():
    """Olha só o nome da janela ativa; não acessa o processo do jogo."""
    if not WIN:
        return False
    h = u.GetForegroundWindow()
    b = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(h, b, 128)
    if b.value == "POEWindowClass":
        return True
    u.GetWindowTextW(h, b, 128)
    return b.value == "Path of Exile 2"


def area_jogo():
    """Retângulo da janela do jogo, ou None se ele não estiver aberto."""
    if not WIN:
        return None
    h = u.FindWindowW("POEWindowClass", None)
    r = wintypes.RECT()
    if not h or not u.GetWindowRect(h, ctypes.byref(r)):
        return None
    return r.left, r.top, r.right, r.bottom


def sem_foco(janela, atravessa=False):
    """NOACTIVATE + TOOLWINDOW: clicar não tira o foco do jogo e não aparece na barra de tarefas."""
    janela.update_idletasks()
    if WIN:
        h = u.GetParent(janela.winfo_id()) or janela.winfo_id()
        u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x08000000 | 0x00000080 | (0x20 if atravessa else 0))


def area_monitor(x, y, raiz):
    if WIN:
        class MI(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("m", wintypes.RECT), ("w", wintypes.RECT), ("f", wintypes.DWORD)]
        mi = MI(cb=ctypes.sizeof(MI))
        if u.GetMonitorInfoW(wintypes.HMONITOR(u.MonitorFromPoint(wintypes.POINT(x, y), 2)), ctypes.byref(mi)):
            return mi.m.left, mi.m.top, mi.m.right, mi.m.bottom
    return 0, 0, raiz.winfo_screenwidth(), raiz.winfo_screenheight()


def posicao(x, y, w, h, area):
    """Ao lado do mouse, do lado que couber, sempre inteira dentro do monitor."""
    e, t, d, b = area
    px = x + MARGEM if x + MARGEM + w <= d else x - MARGEM - w
    return max(e, min(px, d - w)), max(t, min(y - h // 3, b - h))


def lado_do_painel(x, y, w, h, jogo):
    """Mouse no inventário ou no baú: a janela encosta ao lado dele, sempre no mesmo lugar, sem cobrir item nenhum. None fora deles."""
    e, t, d, b = jogo
    painel = round((b - t) * 370 / 600)          # largura desses painéis do jogo em qualquer resolução
    if d - e < painel * 2 + w or not e <= x <= d:
        return None
    if x < e + painel:
        return e + painel, t
    if x > d - painel:
        return d - painel - w, t
    return None


def deve_sumir(mx, my, ancora, caixa):
    x, y, w, h = caixa
    dentro = x - FOLGA <= mx <= x + w + FOLGA and y - FOLGA <= my <= y + h + FOLGA
    perto = abs(mx - ancora[0]) <= PERTO and abs(my - ancora[1]) <= PERTO
    return not (dentro or perto)


class Sobreposicao:
    def __init__(self, raiz, fundo, borda, opacidade):
        self.r = raiz
        self.j = tk.Toplevel(raiz, bg=borda)
        self.j.withdraw()
        self.j.overrideredirect(True)
        self.j.attributes("-topmost", True)
        self.j.attributes("-alpha", opacidade)
        dentro = tk.Frame(self.j, bg=fundo)
        dentro.pack(fill="both", expand=True, padx=1, pady=1)
        self.txt = tk.Text(dentro, bg=fundo, bd=0, padx=12, pady=8, wrap="word", font=("Segoe UI", 10), cursor="arrow",
                           highlightthickness=0, width=1, height=1)
        self.txt.pack(fill="both", expand=True)
        self.acoes = tk.Frame(dentro, bg=fundo)
        self.acoes.pack(fill="x", padx=8, pady=(0, 8))
        self.visivel, self.ancora, self.fixa, self.segura = False, (0, 0), False, lambda: False
        self.lado = None
        sem_foco(self.j)

    def cabecalho(self, titulo, cor, apagado, fundo):
        """Faixa de cima: nome, cotação e o X."""
        q = tk.Frame(self.txt.master, bg=fundo)
        q.pack(fill="x", side="top", before=self.txt)
        tk.Label(q, text=titulo, bg=fundo, fg=cor, font=("Georgia", 9, "bold")).pack(side="left", padx=(12, 6), pady=4)
        x = tk.Label(q, text="✕", bg=fundo, fg=apagado, font=("Segoe UI", 10, "bold"), cursor="hand2", padx=10)
        x.pack(side="right")
        x.bind("<Button-1>", lambda e: self.esconder())
        self.info = tk.Label(q, bg=fundo, fg=apagado, font=("Segoe UI", 8))
        self.info.pack(side="right", padx=4)
        self.topo = q

    def mostrar(self, manter_lugar=False):
        if not manter_lugar:
            self.ancora = self.r.winfo_pointerxy()
            jogo = area_jogo()
            self.lado = lado_do_painel(*self.ancora, LARG, 0, jogo) if jogo else None
        x, y = self.ancora
        area = area_monitor(x, y, self.r)
        self.j.geometry(f"{LARG}x400+-10000+-10000")
        self.j.deiconify()
        self.j.update_idletasks()
        n = self.txt.count("1.0", "end-1c", "update", "ypixels")
        alt = (n[0] if isinstance(n, tuple) else n or 0) + 24 + 20 + self.acoes.winfo_reqheight() + 14 + self.topo.winfo_reqheight()
        alt = min(alt, area[3] - area[1])
        px, py = self.lado or posicao(x, y, LARG, alt, area)
        self.caixa = (px, py, LARG, alt)
        self.j.geometry(f"{LARG}x{alt}+{px}+{py}")
        self.j.lift()
        if not self.visivel:
            self.visivel = True
            self._vigiar()

    def _vigiar(self):
        if not self.visivel:
            return
        mx, my = self.r.winfo_pointerxy()
        x, y, w, h = self.caixa
        em_cima = x <= mx <= x + w and y <= my <= y + h
        # Fixa: só fecha no X ou no atalho. Segurando Ctrl dá tempo de levar o mouse até ela.
        fica = self.fixa or em_cima or self.segura()
        if not jogo_na_frente() or not fica and deve_sumir(mx, my, self.ancora, self.caixa):
            self.esconder()
        else:
            self.r.after(60, self._vigiar)

    def esconder(self):
        self.visivel = self.fixa = False
        self.j.withdraw()


class Botaozinho:
    """Etiqueta pequena na borda esquerda do jogo; só aparece com o jogo na frente."""
    def __init__(self, raiz, fundo, cor, ao_clicar):
        self.j = tk.Toplevel(raiz, bg=cor)
        self.j.withdraw()
        self.j.overrideredirect(True)
        self.j.attributes("-topmost", True)
        self.j.attributes("-alpha", 0.55)
        l = tk.Label(self.j, text="NTZ", bg=fundo, fg=cor, font=("Georgia", 9, "bold"), padx=6, pady=3, cursor="hand2")
        l.pack(padx=1, pady=(1, 0), fill="x")
        self.mapa = tk.Label(self.j, bg=fundo, fg="#e8e2d4", font=("Segoe UI", 9), padx=6, pady=3, justify="left", anchor="w", wraplength=150, cursor="hand2")
        self.baixo = tk.Frame(self.j, bg=cor, height=1)
        self.baixo.pack(side="bottom", fill="x")
        self.texto = ""
        for x in (l, self.mapa):
            x.bind("<Button-1>", lambda e: ao_clicar())
            x.bind("<Enter>", lambda e: self.j.attributes("-alpha", 0.95))
            x.bind("<Leave>", lambda e: self.j.attributes("-alpha", self.alfa()))
        sem_foco(self.j)
        self.visivel = False

    def alfa(self):
        return 0.8 if self.texto else 0.55

    def escrever(self, texto):
        """Linhas do mapa atual embaixo do nome. Vazio volta à etiqueta pequena."""
        if texto == self.texto:
            return
        if bool(texto) != bool(self.texto):
            self.mapa.pack(padx=1, fill="x") if texto else self.mapa.pack_forget()
        self.texto = texto
        self.mapa.configure(text=texto)
        self.j.attributes("-alpha", self.alfa())

    def atualizar(self, area, mostrar):
        if mostrar and area:
            if not self.visivel:
                self.j.geometry(f"+{area[0]}+{area[1] + (area[3] - area[1]) * 2 // 5}")
                self.j.deiconify()
                self.j.lift()
        elif self.visivel:
            self.j.withdraw()
        self.visivel = bool(mostrar and area)


class Aviso:
    """Faixa no alto do jogo que some sozinha. O clique passa por ela: não atrapalha a luta."""
    LARG = 460

    def __init__(self, raiz, fundo, borda, opacidade):
        self.r, self.fila, self.visivel, self.fim, self.atual = raiz, [], False, None, None
        self.j = tk.Toplevel(raiz, bg=borda)
        self.j.withdraw()
        self.j.overrideredirect(True)
        self.j.attributes("-topmost", True)
        self.j.attributes("-alpha", opacidade)
        self.q = tk.Frame(self.j, bg=fundo)
        self.q.pack(fill="both", expand=True, padx=1, pady=1)
        self.fundo = fundo
        sem_foco(self.j, atravessa=True)

    def mostrar(self, linhas, segundos=14):
        """linhas: [(texto, cor, fonte)]. Espera o jogo estar na frente; um aviso por vez."""
        if linhas == self.atual or any(linhas == l for l, _ in self.fila):
            return                               # o mesmo aviso não se empilha
        self.fila.append((linhas, segundos))
        if not self.visivel:
            self._proximo()

    def _proximo(self):
        area = area_jogo()
        if not self.fila:
            return
        if not area or not jogo_na_frente():
            self.r.after(800, lambda: self.visivel or self._proximo())
            return
        linhas, seg = self.fila.pop(0)
        self.atual = linhas
        for w in self.q.winfo_children():
            w.destroy()
        for i, (t, cor, fonte) in enumerate(linhas):
            tk.Label(self.q, text=t, fg=cor, bg=self.fundo, font=fonte, wraplength=self.LARG - 36, justify="center").pack(
                padx=18, pady=(10 if i == 0 else 1, 10 if i == len(linhas) - 1 else 1))
        self.j.update_idletasks()
        e, t, d, b = area
        self.j.geometry(f"{self.LARG}x{self.q.winfo_reqheight() + 2}+{(e + d - self.LARG) // 2}+{t + (b - t) // 9}")
        self.j.deiconify()
        self.j.lift()
        self.visivel = True
        self.r.after(int(seg * 1000), self._sumir)

    def _sumir(self):
        self.j.withdraw()
        self.visivel, self.atual = False, None
        self._proximo()
