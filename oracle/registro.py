"""Lê o registro (log) que o próprio jogo grava: nível do personagem e área atual. Só leitura."""
import re
import sys
from pathlib import Path

from .campanha import bonus_dos_pontos

AREA = re.compile(r'Generating level (\d+) area "([^"]+)"(?: with seed (\d+))?')
CENA = re.compile(r"\[SCENE\] Set Source \[([^\]]+)\]")
SEM_LUTA = re.compile(r"_town$|hideout", re.I)
COMECO = 4_000_000                          # quanto do fim do arquivo olhar ao abrir


def achar():
    """Client.txt nas bibliotecas da Steam ou na instalação própria do jogo."""
    raizes = [Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2"),
              Path(r"C:\Program Files\Epic Games\PathOfExile2")]
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                steam = Path(winreg.QueryValueEx(k, "SteamPath")[0])
            vdf = (steam / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf8", errors="replace")
            raizes += [Path(p.replace("\\\\", "\\")) / "steamapps" / "common" / "Path of Exile 2"
                       for p in re.findall(r'"path"\s+"([^"]+)"', vdf)]
        except OSError:
            pass
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\GrindingGearGames\Path of Exile 2") as k:
                raizes.append(Path(winreg.QueryValueEx(k, "InstallLocation")[0]))
        except OSError:
            pass
    achados = [r / "logs" / "Client.txt" for r in raizes if (r / "logs" / "Client.txt").is_file()]
    return max(achados, key=lambda p: p.stat().st_mtime) if achados else None


def ato(area):
    m = re.match(r"G(\d)_", area)
    return int(m[1]) if m else None


NIVEL = re.compile(r"\] : (\S+) \([^)]+\)[^\d]*(\d{1,3})\D*$")
FALA = re.compile(r"\] ([^\s:#$%&@]{3,40}): ")
PASSIVA = re.compile(r"\] Successfully (un)?allocated passive skill id: (\S+),")


SISTEMA = re.compile(r"^(\S+ \S+) .*?\] : (.*)")


def _dois(l):
    """(hora, texto) de uma linha do sistema cujo único número é 2: "Você recebeu 2 pontos de..."."""
    m = SISTEMA.search(l)
    return m.groups() if m and re.findall(r"\d+", m[2]) == ["2"] and "(" not in m[2] else None


def foi_ponto(antes, agora):
    """Bônus de campanha sai em duas linhas seguidas, no mesmo segundo: passivas e passivas de conjunto de armas. Vale em
    qualquer idioma, porque só olha o número e a repetição."""
    return bool(antes and agora and antes[0] == agora[0] and antes[1] != agora[1])


def historico(arq, nome=""):
    """O que o registro inteiro conta de um personagem: {"nome", "nivel", "nomes", "tem", "saiu", "bonus"} (passivas pegas e desfeitas, bônus da campanha).
    Sem nome, vale o último que subiu de nível. O registro não diz de quem é a passiva; quem sobe de nível ou fala na mesma
    área é o dono, e quem aparece junto com o nosso personagem é gente do grupo."""
    trechos, niveis, ordem, area, dois = [(set(), [], [])], {}, [], "", None
    try:
        with open(arq, "rb") as f:
            for b in f:
                if b"Got Instance Details" in b:
                    trechos.append((set(), [], []))
                    continue
                if b"Generating level" in b:
                    m = AREA.search(b.decode("utf8", "replace"))
                    area = m[2] if m else area
                    continue
                if b"allocated passive" in b:
                    m = PASSIVA.search(b.decode("utf8", "replace"))
                    if m:
                        trechos[-1][1].append((m[2], not m[1]))
                    continue
                if b": " not in b or b"Client " not in b:
                    continue
                l = b.decode("utf8", "replace").rstrip()
                antes, dois = dois, _dois(l) if b"] : " in b else None
                if foi_ponto(antes, dois):
                    trechos[-1][2].append(bonus_dos_pontos(area))
                    continue
                m = NIVEL.search(l)
                if m and 1 < int(m[2]) <= 100:
                    niveis[m[1]] = int(m[2])
                    ordem.append(m[1])
                    trechos[-1][0].add(m[1])
                    continue
                m = FALA.search(l)
                if m:
                    trechos[-1][0].add(m[1])
    except OSError:
        pass
    nome = next((n for n in niveis if n.casefold() == nome.casefold()), nome) or (ordem[-1] if ordem else "")
    grupo = {n for ns, *_ in trechos if nome in ns for n in ns} - {nome}
    tem, saiu, bonus, dono = {}, set(), set(), None
    for ns, ops, pontos in trechos:
        ns = {n for n in ns if n in niveis} - grupo
        if ns:
            dono = nome if nome in ns else next(iter(ns))
        bonus |= {*pontos} - {None} if dono == nome else set()
        for i, pegou in ops if dono == nome else []:
            tem.pop(i, None)
            saiu.discard(i)
            if pegou:
                tem[i] = True
            else:
                saiu.add(i)
    return {"nome": nome, "nivel": niveis.get(nome, 0), "nomes": list(niveis), "tem": list(tem), "saiu": sorted(saiu), "bonus": sorted(bonus)}


class Cronometro:
    """Tempo dentro de cada área. Ir à cidade pausa; voltar ao mesmo mapa continua de onde parou."""
    def __init__(self):
        self.soma, self.chave, self.desde = {}, None, 0.0

    def entrar(self, chave, agora):
        if chave == self.chave:
            return
        if self.chave:
            self.soma[self.chave] = self.soma.get(self.chave, 0) + agora - self.desde
        self.chave, self.desde = chave, agora

    def total(self, agora):
        return int(self.soma.get(self.chave, 0) + agora - self.desde) if self.chave else 0


class Registro:
    area, lugar, semente = "", "", ""            # onde o jogador está: código, nome no idioma do jogo e o número daquela cópia do mapa
    esperando = False                            # o jogador pediu "/remaining": a próxima frase do sistema é a resposta

    def __init__(self, arq, nome):
        self.arq, self.pos, self.resto, self.dois = arq, None, b"", None
        self.trocar_nome(nome)

    def trocar_nome(self, nome):
        # Linha do sistema ("] : Nome (Classe) ... 25"). Conversa de jogador tem o nome antes dos dois-pontos.
        self.nivel = re.compile(r"\] : " + re.escape(nome) + r" \([^)]+\)[^\d]*(\d{1,3})\D*$", re.I) if nome else None

    def eventos(self, linhas):
        for l in linhas:
            m = self.nivel and self.nivel.search(l)
            if m and 1 < int(m[1]) <= 100:
                yield "nivel", int(m[1])
                continue
            m = CENA.search(l)
            if m:
                self.lugar = "" if m[1].startswith("(") else m[1]
                continue
            m = AREA.search(l)
            if m:
                self.area, self.semente, self.lugar = m[2], m[3] or "", ""
            r = SISTEMA.search(l) if self.esperando and not m else None
            if r:
                self.esperando = False
                yield "restam", r[2].strip()
                continue
            antes, self.dois = self.dois, _dois(l)
            if m:
                yield "nivel_area", int(m[1])
                yield "area", m[2]
            elif foi_ponto(antes, self.dois):
                yield "passiva", ""              # relê o registro: é lá que se sabe de quem foi o ponto
            elif PASSIVA.search(l):
                yield "passiva", ""

    def ler(self):
        """Eventos novos desde a última leitura. A primeira olha o fim do arquivo, para saber onde o jogador está."""
        try:
            with open(self.arq, "rb") as f:
                fim = f.seek(0, 2)
                if self.pos is None:
                    self.pos = max(0, fim - COMECO)
                elif fim < self.pos:             # o jogo recomeçou o arquivo
                    self.pos, self.resto = 0, b""
                f.seek(self.pos)
                dados = self.resto + f.read(COMECO)
                self.pos = f.tell()
        except OSError:
            return []
        *linhas, self.resto = dados.split(b"\n")
        return list(self.eventos(x.decode("utf8", "replace").rstrip("\r") for x in linhas))
