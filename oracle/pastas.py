"""Onde ficam os arquivos do programa e os dados do jogador."""
import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path

VERSAO = "1.0.0"
REPO = "sorianojoao/ntz-oracle"
RAIZ = Path(__file__).resolve().parent.parent
if os.environ.get("NTZ_ORACLE_DADOS"):
    DADOS = Path(os.environ["NTZ_ORACLE_DADOS"])
elif getattr(sys, "frozen", False):              # versão pronta: os dados sobrevivem quando o jogador troca a pasta do programa
    DADOS = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NTZ Oracle"
else:
    DADOS = RAIZ / "dados"
DADOS_JOGADOR = DADOS / "personagem.json"


class _GUID(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


def downloads():
    """Pasta Downloads de verdade, mesmo se o jogador mudou ela de lugar."""
    if sys.platform == "win32":
        g = _GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
        p = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0 and p.value:
            r = Path(p.value)
            ctypes.windll.ole32.CoTaskMemFree(p)
            return r
    return Path.home() / "Downloads"


def idioma_do_windows():
    if sys.platform == "win32":
        return "pt" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x16 else "en"
    return "en"
