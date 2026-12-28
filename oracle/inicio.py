"""Abrir junto com o Windows (só se o jogador ligar) e esperar o jogo sem mostrar nada."""
import os
import subprocess
import sys
import time
import winreg

from .pastas import DADOS, RAIZ

NOME = "NTZ Oracle"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
APROVADO = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"     # onde o Gerenciador de Tarefas anota o que foi desativado
QUIETO = "--quieto"
ABRIR = DADOS / "abrir"          # abriram o programa de novo: mostre o painel
FECHAR = DADOS / "fechar"        # o instalador pede para sair antes de trocar os arquivos


def partes():
    if getattr(sys, "frozen", False):
        return [sys.executable, QUIETO]
    return [os.path.join(os.path.dirname(sys.executable), "pythonw.exe"), str(RAIZ / "ntz_oracle.pyw"), QUIETO]


def comando():
    return " ".join(p if p == QUIETO else f'"{p}"' for p in partes())


def _ler(chave):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave) as k:
            return winreg.QueryValueEx(k, NOME)[0]
    except OSError:
        return None


def _apagar(chave):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, NOME)
    except FileNotFoundError:
        pass


def ligado():
    a = _ler(APROVADO)
    desativado = isinstance(a, bytes) and a and a[0] & 1
    return (_ler(RUN) or "").lower() == comando().lower() and not desativado


def ligar(sim):
    if sim:
        _apagar(APROVADO)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            winreg.SetValueEx(k, NOME, 0, winreg.REG_SZ, comando())
    else:
        _apagar(RUN)


def esperar(jogo, pausa=2.0):
    """Dorme até o jogo abrir ou o jogador abrir o programa. Falso: o instalador pediu para sair."""
    ABRIR.unlink(missing_ok=True)
    while not jogo() and not ABRIR.exists():
        if FECHAR.exists():
            FECHAR.unlink(missing_ok=True)
            return False
        time.sleep(pausa)
    return True


def recomecar():
    """O jogo fechou: um processo novo, leve, volta a esperar."""
    subprocess.Popen(partes(), env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}, close_fds=True)
