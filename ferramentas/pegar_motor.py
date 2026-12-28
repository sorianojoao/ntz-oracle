"""Baixa do repositório oficial só o motor de cálculo do Path of Building (PoE2), numa versão fixa, para a pasta motor/.

Uso: python ferramentas/pegar_motor.py      (precisa do git; cerca de 45 MB)"""
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2.git"
VERSAO = "v0.28.0"
COMMIT = "e149e23ace8f0af29a50b385d0703c28b3b74701"      # o que a versão acima aponta: se mudar, não aceita
PARTES = ["/LICENSE*", "/manifest.xml", "/src/*.lua", "/src/Data/**/*.lua", "/src/Modules/**/*.lua", "/src/Classes/**/*.lua",
          "/src/TreeData/1_0/tree.lua", "/runtime/lua/**", "/runtime/lua51.dll", "/runtime/lua-utf8.dll"]
DESTINO = Path(__file__).resolve().parent.parent / "motor"


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        git = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", VERSAO, "--filter=blob:none", "--no-checkout", REPO, tmp], check=True)
        if git("rev-parse", "HEAD") != COMMIT:
            raise SystemExit("a versão baixada não é a esperada")
        git("sparse-checkout", "set", "--no-cone", *PARTES)
        git("checkout", "-q", COMMIT)
        if DESTINO.exists():
            shutil.rmtree(DESTINO)
        shutil.copytree(tmp, DESTINO, ignore=shutil.ignore_patterns(".git"))
    print("motor pronto:", sum(f.stat().st_size for f in DESTINO.rglob("*") if f.is_file()) // 2**20, "MB")


if __name__ == "__main__":
    main()
