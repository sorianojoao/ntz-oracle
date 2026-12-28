"""Atualização automática: baixa o instalador oficial da versão nova, confere e instala quando o jogo está fechado.

Só vale para o programa instalado (o zip e o código continuam como estão) e o jogador pode desligar na aba Mais."""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from .pastas import DADOS, DADOS_JOGADOR, REPO, VERSAO

PASTA = DADOS / "atualizacao"
NOTA = PASTA / "pronta.json"
MAXIMO = 120_000_000
num = lambda v: tuple(int(n) for n in v.split("."))


def pasta_instalada():
    p = Path(sys.executable).parent
    return p if getattr(sys, "frozen", False) and (p / "unins000.exe").exists() else None


def querer():
    try:
        return json.loads(DADOS_JOGADOR.read_text(encoding="utf8")).get("atualizar", True) is not False
    except (OSError, ValueError, AttributeError):
        return True


def escolher(lancamento):
    """(versão, endereço, sha256, tamanho) do instalador, ou None se algo não for exatamente o esperado."""
    m = re.fullmatch(r"v(\d{1,4}\.\d{1,4}\.\d{1,4})", str(lancamento.get("tag_name")))
    if not m or lancamento.get("draft") or lancamento.get("prerelease") or num(m[1]) <= num(VERSAO):
        return None
    nome = f"NTZ-Oracle-v{m[1]}-instalador.exe"
    for a in lancamento.get("assets") or []:
        sha = re.fullmatch(r"sha256:([0-9a-f]{64})", str(a.get("digest")))
        if a.get("name") == nome and sha and a.get("browser_download_url") == f"https://github.com/{REPO}/releases/download/v{m[1]}/{nome}" \
                and 0 < a.get("size", 0) <= MAXIMO:
            return m[1], a["browser_download_url"], sha[1], a["size"]
    return None


def nota():
    try:
        n = json.loads(NOTA.read_text(encoding="utf8"))
        num(n["versao"])
        return n
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _gravar(n):
    PASTA.mkdir(parents=True, exist_ok=True)
    NOTA.write_text(json.dumps(n), encoding="utf8")


def _sha(arq):
    with open(arq, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def baixar(lancamento, abrir=urllib.request.urlopen):
    """Versão que ficou pronta para instalar, ou "" se não há o que fazer sozinho."""
    alvo = escolher(lancamento)
    if not alvo or not pasta_instalada() or not querer():
        return ""
    v, url, sha, tamanho = alvo
    n = nota()
    if n and n["versao"] == v and n.get("sha") == sha:
        if n.get("tentou"):                      # já tentei uma vez e não deu: agora é com o jogador
            return ""
        if (PASTA / "instalador.exe").exists():
            return v
    limpar()
    PASTA.mkdir(parents=True, exist_ok=True)
    tmp, soma, total = PASTA / "baixando.tmp", hashlib.sha256(), 0
    with abrir(urllib.request.Request(url, headers={"User-Agent": f"ntz-oracle/{VERSAO}"}), timeout=30) as r, open(tmp, "wb") as f:
        while b := r.read(1 << 16):
            total += len(b)
            if total > tamanho:
                break
            soma.update(b)
            f.write(b)
    if total != tamanho or soma.hexdigest() != sha:
        tmp.unlink()
        return ""
    tmp.replace(PASTA / "instalador.exe")
    _gravar({"versao": v, "sha": sha})
    return v


def limpar():
    for n in ("instalador.exe", "baixando.tmp", "pronta.json"):
        try:
            (PASTA / n).unlink(missing_ok=True)
        except OSError:                          # o instalador que acabou de rodar ainda está fechando
            pass


def aplicar(reabrir="", rodar=subprocess.Popen):
    """Começa a instalar e devolve True: quem chamou precisa sair. reabrir: "normal", "quieto" ou nada."""
    n, onde, arq = nota(), pasta_instalada(), PASTA / "instalador.exe"
    if not n or not onde:
        return False
    if num(n["versao"]) <= num(VERSAO):          # já é esta
        limpar()
        return False
    if n.get("tentou") or not querer():
        return False
    try:
        if _sha(arq) != n["sha"]:                # mudou depois de baixado
            limpar()
            return False
        _gravar({**n, "tentou": True})           # se falhar, não fica tentando para sempre
        rodar([str(arq), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/DIR={onde}"] + ([f"/REABRIR={reabrir}"] if reabrir else []),
              env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}, close_fds=True, cwd=str(DADOS))
    except (OSError, KeyError):
        return False
    return True
