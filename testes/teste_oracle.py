import json, re, sys, unittest
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf8")
sys.path.insert(0, str(RAIZ))
from oracle import avaliador as av, leitor as L

PERFIL = json.loads((RAIZ / "perfis/ed_lacaios.json").read_text(encoding="utf8"))
PERSO = {"nivel": 20, "str": 22, "dex": 27, "int": 55, "espirito": 158, "fogo": 0, "gelo": 23, "raio": -1, "caos": 0}
MODS = [("# to Level of all Chaos Spell Skills", 2), ("#% more Spell Damage", 26), ("#% increased Cast Speed", 11),
        ("# to Intelligence", 8), ("# to maximum Mana", 20)]


def av_avaliar(it, eq, perfil):
    ps = dict(nivel=60, str=99, dex=99, int=99, espirito=0, fogo=0, gelo=0, raio=0, caos=0)
    return av.avaliar(it, eq, ps, perfil)


def montar(lg, base, mods, nivel=9, intel=20, nome="Teste", props=(), extra=""):
    """Monta um item no formato do jogo usando os textos oficiais do idioma."""
    d = L.carregar(lg); s = d["s"]
    local = next(k for k, v in d["bases"].items() if v == base)
    nivel_txt = {"pt": "Nível", "en": "Level", "es": "Nivel", "fr": "Niveau", "de": "Stufe", "ru": "Уровень",
                 "th": "เลเวล", "ja": "レベル", "ko": "레벨"}[lg]
    i_txt = {"ru": "Инт", "ja": "知性", "ko": "지능"}.get(lg, "Int")
    def linha(ref, v):
        t = d["rotulo"][ref]
        t = t.replace("+#", "#") if "+#" in t else t
        return t.replace("#", ("+" if t.startswith("#") and v >= 0 else "") + str(v), 1)
    partes = [f"{s['ITEM_CLASS']}X\n{s['RARITY']}Y\n{nome}\n{local}"]
    if props: partes.append("\n".join(s[k] + str(v) for k, v in props))
    partes += [f"{s['REQUIRES']}{nivel_txt} {nivel}, {intel} {i_txt}", s["ITEM_LEVEL"] + "10",
               "\n".join(linha(r, v) for r, v in mods)]
    return "\n--------\n".join(partes) + extra


ARMAGEDDON = """Item Class: Wands
Rarity: Rare
Armageddon Gnarl
Withered Wand
--------
Requires: Level 9, 20 Int
--------
Item Level: 10
--------
27% increased chance to Shock (implicit)
--------
Grants Skill: Level 4 Chaos Bolt
--------
+2 to Level of all Chaos Spell Skills
Gain 15% of Damage as Extra Cold Damage
26% more Spell Damage
11% increased Cast Speed
+8 to Intelligence
Gain 6 Life per enemy killed
--------
Corrupted
"""
FRACA = ARMAGEDDON.replace("Armageddon Gnarl", "Fraca").replace("+2 to Level of all Chaos Spell Skills\n", "").replace("26% more", "9% more")


class Testes(unittest.TestCase):
    def test_nove_idiomas(self):
        for lg in L.IDIOMAS:
            with self.subTest(lg):
                it = L.ler(montar(lg, "Withered Wand", MODS))
                self.assertEqual((it.idioma, it.base, it.categoria, it.nivel, it.req), (lg, "Withered Wand", "Wand", 9, {"int": 20}))
                self.assertEqual(it.mods, dict(MODS)); self.assertEqual(it.desconhecidos, [])

    def test_todos_os_atributos(self):
        """Cada texto do jogo volta para o atributo certo; tolera até 5% (textos repetidos no próprio jogo)."""
        for lg in L.IDIOMAS:
            d = L.carregar(lg); ruim = []
            for texto, ref, neg in d["stats"]:
                r = L.atributo(d, re.sub("#", "7", texto))
                if not r or r[0] != ref: ruim.append(texto)
            taxa = 1 - len(ruim) / len(d["stats"])
            print(f"{lg}: {taxa:.1%}", ruim[:2])
            self.assertGreater(taxa, 0.95)

    def test_item_real(self):
        it = L.ler(ARMAGEDDON)
        self.assertEqual(it.mods["#% more Spell Damage"], 26); self.assertTrue(it.corrompido)
        self.assertEqual(it.skill_nivel, 4); self.assertEqual(it.desconhecidos, [])

    def test_formato_avancado(self):
        t = ARMAGEDDON.replace("+2 to Level", '{ Prefix Modifier "X" (Tier: 3) — Chaos, Gem }\n+2(1-2) to Level').replace("26% more", "26(25-30)% more")
        self.assertEqual(L.ler(t).mods, L.ler(ARMAGEDDON).mods)

    def test_negativo(self):
        self.assertEqual(L.atributo(L.carregar("en"), "20% reduced Cast Speed"), ("#% increased Cast Speed", -20))
        self.assertEqual(L.atributo(L.carregar("en"), "-15% to Fire Resistance"), ("#% to Fire Resistance", -15))
        self.assertEqual(L.atributo(L.carregar("pt"), "+26% de dano mágico"), ("#% more Spell Damage", 26))

    def test_ignora_outros_textos(self):
        for t in ["", "senha123", "https://x.com", "Item Class: Wands"]:
            with self.assertRaises(L.ErroItem): L.ler(t)

    def test_vereditos(self):
        a, f = L.ler(ARMAGEDDON), L.ler(FRACA)
        v = lambda n, eq, p=PERSO: av.avaliar(n, eq, p, PERFIL)
        self.assertEqual(v(a, {}).veredito, "sem_base")
        self.assertEqual(v(a, {"principal": f}).veredito, "troca")
        self.assertEqual(v(f, {"principal": a}).veredito, "manter")
        self.assertEqual(v(a, {"principal": a}).veredito, "empate")
        r = v(a, {"principal": f}, {**PERSO, "nivel": 5, "int": 15})
        self.assertEqual((r.veredito, r.faltam), ("bloqueado", {"nivel": 4, "int": 13}))
        self.assertEqual(v(L.ler(ARMAGEDDON.split("+2 to")[0] + "Unidentified"), {"principal": f}).veredito, "nao_ident")

    def test_focus_nao_entra_e_cetro_perde_espirito(self):
        cet = L.ler(montar("pt", "Rattling Sceptre", [], props=[("BASE_SPIRIT", 100)]))
        self.assertEqual(cet.props, {"spirit": 100})
        foc = next(k for k, v in L.carregar("en")["cat"].items() if v == "Focus")
        r = av.avaliar(L.ler(montar("en", foc, MODS)), {"secundaria": cet}, PERSO, PERFIL)
        self.assertEqual((r.veredito, r.espirito), ("fora", -100))

    def test_anel_troca_o_pior(self):
        an = lambda v: L.ler(montar("en", "Topaz Ring", [("#% to Lightning Resistance", v)]))
        r = av.avaliar(an(30), {"anel1": an(25), "anel2": an(5)}, PERSO, PERFIL)
        self.assertEqual((r.slot, r.veredito), ("anel2", "troca"))

    def test_resistencia_no_limite(self):
        an = lambda v: L.ler(montar("en", "Topaz Ring", [("#% to Lightning Resistance", v)]))
        r = av.comparar(an(40), [an(10)], {**PERSO, "raio": 80}, PERFIL, "anel1")
        self.assertEqual(r.diferenca, 0)

    def test_escudo_nao_conta_duas_vezes(self):
        it = L.ler(montar("en", "Bone Raiment", [("# to maximum Energy Shield", 11)], props=[("ENERGY_SHIELD", 65)]))
        self.assertEqual(av.totais(it), {"# to maximum Energy Shield": 65})


    def test_compara_com_o_que_usa_mesmo_fora_da_build(self):
        bastao = L.ler('''Classe do Item: Bastões
Raridade: Normal
Bastão Gótico
--------
Dano Físico: 16-26
--------
Requer: Nível 11, 18 Des, 9 Int
--------
Nível do Item: 17''')
        for w in (ARMAGEDDON, FRACA):
            r = av.avaliar(L.ler(w), {"principal": bastao}, PERSO, PERFIL)
            self.assertEqual((r.veredito, r.usa), ("troca", "Warstaff"))
        r = av.avaliar(bastao, {}, PERSO, PERFIL)
        self.assertEqual((r.veredito, r.contra), ("fora", ""))
        # a build pede foco e o jogador usa cetro
        lich = {**PERFIL, "slots_esperados": {"principal": ["Wand"], "secundaria": ["Focus"]},
                "habilidades": {k: v for k, v in PERFIL["habilidades"].items() if "lacaio" not in v["marcas"]}}
        cet = lambda n, e=100: L.ler(montar("en", "Rattling Sceptre", [("# to Level of all Minion Skills", n)], props=[("BASE_SPIRIT", e)]))
        v = lambda novo, usa: av.avaliar(novo, {"secundaria": usa}, PERSO, lich)
        self.assertEqual([v(cet(n), cet(2)).veredito for n in (5, 2, 0)], ["troca", "empate", "manter"])
        r = v(cet(5), cet(1))
        self.assertEqual((r.usa, r.perde_hab, r.ajuda), ("Sceptre", "", []))
        foc = L.ler(montar("en", next(k for k, x in L.carregar("en")["cat"].items() if x == "Focus"), MODS))
        self.assertIn(v(foc, cet(1)).veredito, ("troca", "empate", "manter"))      # compara, em vez de mandar cadastrar
        r = v(cet(1, 10), foc)
        self.assertEqual((r.veredito, r.usa), ("fora", "")); self.assertTrue(r.contra)

    def test_nota_depende_das_habilidades(self):
        magia = L.ler(montar("en", "Rattling Sceptre", [("# to Level of all Chaos Spell Skills", 1)]))
        lacaio = L.ler(montar("en", "Rattling Sceptre", [("# to Level of all Minion Skills", 1)]))
        v = lambda lig: av.avaliar(lacaio, {"secundaria": magia}, PERSO, PERFIL, lig)
        self.assertEqual(v(["ed", "contagio"]).veredito, "manter")
        r = v(["arqueiro", "enxame"])
        self.assertEqual((r.veredito, r.ajuda), ("troca", ["arqueiro", "enxame"]))
        # sem usar a Seta do Caos, a base Withered Wand deixa de valer pontos
        p = L.ler(montar("en", "Attuned Wand", []) if "Attuned Wand" in L.carregar("en")["bases"] else montar("en", "Bone Wand", []))
        w = L.ler(montar("en", "Withered Wand", []))
        self.assertGreater(av.comparar(w, [p], PERSO, PERFIL, "principal").diferenca, 0)
        self.assertEqual(av.comparar(w, [p], PERSO, PERFIL, "principal", ["ed"]).diferenca, 0)

    def test_preco_nos_nove_idiomas(self):
        for lg in L.IDIOMAS:
            d = L.carregar(lg); s = d["s"]
            nome = next(k for k, v in d["outros"].items() if v == "Chaos Orb")
            t = f"{s['ITEM_CLASS']}X\n{s['RARITY']}Y\n{nome}\n--------\n{s['STACK_SIZE']}1.234/20\n--------\nabc"
            self.assertEqual(L.ler_negociavel(t), (nome, "Chaos Orb", 1234), lg)
        self.assertIsNone(L.ler_negociavel("minha senha"))
        from oracle.app import fmt_preco
        pr = {"divino": 371.4, "caos": 16}
        self.assertEqual([fmt_preco(x, pr) for x in (742.8, 160, 20, 1.15)],
                         ["2.0 Divine", "10.0 Chaos  (160 Exalted)", "20 Exalted", "1.15 Exalted"])

    def test_trocar_peca_recalcula(self):
        velho = L.ler(montar("en", "Topaz Ring", [("#% to Lightning Resistance", 10), ("# to Intelligence", 5)]))
        novo = L.ler(montar("en", "Topaz Ring", [("#% to Lightning Resistance", 25), ("#% to all Elemental Resistances", 6)], nivel=26))
        p = {"nivel": 25, "str": 29, "dex": 26, "int": 50, "espirito": 162, "fogo": -10, "gelo": 13, "raio": -11, "caos": 0}
        self.assertEqual(av.trocar_peca(p, velho, novo), {**p, "nivel": 26, "int": 45, "fogo": -4, "gelo": 19, "raio": 10})
        self.assertEqual(av.trocar_peca(p, None, novo), {**p, "nivel": 26})

    def test_builds(self):
        import tempfile
        from oracle import builds as B, filtro as F, guia as G
        o, d = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        gem = {v[1]: k for k, v in B.dados()["gemas"].items()}
        def grava(nome, arq, **k):
            (o / arq).write_text(json.dumps({"name": nome, **k}), encoding="utf8")
        grava("Arco - Act 1", "a.build", ascendancy="Ranger1", passives=["spells18"], skills=[gem["Lightning Arrow"]],
              inventory_slots=[{"inventory_id": "Weapon1", "additional_text": "<m>{<b>{Shortbow}\n+1}"}])
        grava("Arco - Act 3", "b.build", ascendancy="Ranger1", passives=[{"id": "spells18"}, {"id": "nao_existe"}, 7],
              skills=[{"id": gem["Lightning Arrow"], "support_skills": None}])
        grava("../../mau:nome", "c.build", ascendancy="Witch1", passives=["spells18", "AscendancyWitch1Notable7"])
        grava("Chama", "d.build", ascendancy="Sorceress1", skills=[gem["Fireball"]],
              inventory_slots=[{"additional_text": "<b>{Withered Wand}"}, {"additional_text": "Tattered Robe"}, "lixo"])
        for n, t in (("x1.build", "nada"), ("x2.build", "[]"), ("x3.build", '{"passives": 3}'), ("x4.build", "[" * 5000)):
            (o / n).write_text(t, encoding="utf8")
        nv = B.novas(o, d)
        self.assertEqual(len(nv), 4)
        for b in nv:
            self.assertEqual(B.instalar(b, d).parent, d)
        self.assertEqual(B.novas(o, d), [])
        B.instalar(nv[0], d); self.assertFalse((d / "Arco - Act 1 (2).build").exists())    # igual: não duplica
        nv[0]["arq"].write_text(nv[0]["arq"].read_text(encoding="utf8") + " ", encoding="utf8")
        B.instalar(nv[0], d); self.assertTrue((d / "Arco - Act 1 (2).build").exists())
        self.assertEqual([b["arq"].name for b in B.grupos(d)["Arco"] if b["ato"] == 1][-1], "Arco - Act 1 (2).build")   # a mais nova vale
        (d / "Arco - Act 1 (2).build").unlink()
        g = B.grupos(d)
        self.assertEqual([b["ato"] for b in g["Arco"]], [1, 3])
        self.assertEqual([B.do_ato(g["Arco"], n)["ato"] for n in (1, 2, 3, 6)], [1, 1, 3, 3])
        bruxa = next(v for k, v in g.items() if "mau" in k)[0]
        self.assertEqual(bruxa["passivas"][0][2], "Spell and Minion Damage")     # versão da Bruxa
        self.assertEqual(g["Arco"][0]["passivas"][0][2], "Spell Damage")
        self.assertTrue(bruxa["passivas"][1][4])
        grava("Max", "m.build", ascendancy="Witch3", passives=[{"id": i, "level_interval": [0, 100]} for i in ("spells18", "spells15", "lightning14")],
              skills=[{"id": gem["Essence Drain"], "support_skills": [{"id": gem["Unleash"], "level_interval": [0, 100]}]}],
              inventory_slots=[{"additional_text": x + "\r\n\r\n<b>{<m>{Stat Priority}}"} for x in ("Withered Wand", "Crystal Focus (Int Base)")])
        mx = B.ler(o / "m.build")                                                  # formato do Maxroll
        self.assertEqual((mx["bases"], mx["gemas"][0][1]), (["Withered Wand", "Crystal Focus"], [gem["Unleash"]]))
        self.assertEqual([p[0] for p in B.comparar([], mx, 2)["entram"]], ["spells18", "spells15"])
        (o / "m.build").unlink()
        c = B.comparar(["lightning14", "AscendancyWitch1Notable7"], bruxa)
        self.assertEqual((c["ficam"], c["saem"], [p[0] for p in c["entram"]]), (0, ["lightning14"], ["spells18"]))
        self.assertEqual(B.nomes(["spells18", "x"], "Witch1")[0][1], "Spell and Minion Damage")
        base = json.loads((RAIZ / "perfis/ed_lacaios.json").read_text(encoding="utf8"))
        arco, fogo = B.perfil(g["Arco"][0], base), B.perfil(g["Chama"][0], base)
        self.assertTrue(arco["arma_ataque"]); self.assertEqual(arco["filtro"]["armas"], ["Bows"]); self.assertEqual(arco["filtro"]["defesas"], ["evasion"])
        self.assertFalse(fogo["arma_ataque"]); self.assertEqual(fogo["quer"]["quer"]["principal"][0], "# to Level of all Fire Spell Skills")
        self.assertNotIn(G.LAC, fogo["quer"]["quer"]["elmo"]); self.assertNotIn("principal", arco["quer"]["quer"])
        for r in {*B.PESOS_HAB, *(q for p in (arco, fogo) for v in p["quer"]["quer"].values() for q in v if q != G.RES)}:
            self.assertIn(r, G.ids())
        an = L.ler(montar("en", "Ruby Ring", [("#% increased Fire Damage", 20)]))
        pf = av_avaliar(an, {}, fogo).ganhos
        self.assertTrue(any(x[0] == "#% increased Fire Damage" and x[2] > 0 for x in pf))
        ps = dict(nome="x", nivel=20, str=20, dex=20, int=20, fogo=0, gelo=0, raio=0, caos=0, espirito=0)
        try:
            for p in (arco, fogo):
                G.configurar(p["quer"])
                for sl, _, _ in G.prioridade(ps, {}):
                    self.assertTrue(G.busca(sl, None, ps, "L").startswith("https://www.pathofexile.com/"))
        finally:
            G.configurar()
        self.assertIn("principal", G.QUER)
        fb, pr = RAIZ / "dados/neversink-base.filter", F.carregar_precos()
        if fb.exists() and pr:
            for p in (arco, fogo, B.perfil(bruxa, base), {}):
                tx = F.gerar(pr, fb.read_text(encoding="utf8"), p.get("filtro"))[0]
                esconde = tx[tx.index("NTZ: equipamento branco"):].split("\n")[1]
                self.assertEqual("Bows" in esconde, bool(p.get("filtro", F.NOSSA)["armas"]))

    def test_baixar_guia(self):
        import tempfile, urllib.error
        from oracle import baixar as X, builds as B
        d = Path(tempfile.mkdtemp()); X.MEMORIA, antiga = d / "mem.json", X.MEMORIA
        num, gem = B.dados()["num"], {v[1]: k for k, v in B.dados()["gemas"].items()}
        fase = lambda n: {"n": n, "s": [{"slots": [[1, 2], None, [99]]}], "no": "", "t": {"i": 0, "ts": [{"an": [[4739, 0], [999999, 0]], "at": {}}]},
                          "g": {"s": {"ring1": {"b": "Ruby Ring", "r": "magic", "no": "dica {x}", "m": {"implicit": [
                              {"k": "+#% to Fire Resistance", "rg": [[20, 30]], "ro": [None]}]}}}}}
        plano = {"cls": "witch", "asc": "lich", "ver": "1.0.0.2", "vs": [fase("Act I"), fase("Act IV"), fase("Endgame")]}
        u, pedidos = X.SITE + "/poe2/witch/lich/x", []
        def pedir(url, dados=None, **c):
            pedidos.append(url)
            if dados:
                if c["Next-Action"] == X.ACAO:
                    raise urllib.error.HTTPError(url, 404, "", {}, None)
                self.assertEqual(json.loads(dados), ["SH1LxqgqEMek"])
                return '0:{"a":"$@1"}\n1:' + json.dumps({"success": True, "build": plano}, separators=(",", ":"))
            if url == u: return "build-planner?uid=SH1LxqgqEMek&amp;x"
            if url == u + "/velho": return "skill-planner?ver=0.4.0 passive-tree?uid=SH1LxqgqEMek"
            if url == X.PLANO: return '"/poe2/_next/static/chunks/136-a.js"'
            if url.endswith("136-a.js"): return '(0,e.createServerReference)("' + "ab" * 21 + '",e.callServer,void 0,e.f,"loadBuildPlannerBuild")'
            return json.dumps([{"idx": 1, "id": gem["Fireball"]}] if "skill_" in url else [{"idx": 2, "id": gem["Unleash"]}])
        try:
            r = X.guia(u, "Teste Lich", pedir)
            self.assertEqual([b["name"] for b in r], ["Teste Lich - Act 1", "Teste Lich - Act 4", "Teste Lich - Endgame"])
            self.assertEqual(r[0]["skills"], [{"id": gem["Fireball"], "support_skills": [gem["Unleash"]]}])
            self.assertEqual(r[0]["passives"], [{"id": num["4739"]}])
            self.assertEqual(B.dados()["asc"][r[0]["ascendancy"]][1], "Lich")
            self.assertEqual(r[0]["inventory_slots"][0]["additional_text"], "<m>{<b>{Ruby Ring}\n+30% to Fire Resistance\n<i>{dica (x)}}")
            n = len(pedidos); X.guia(u, "Teste Lich", pedir)
            self.assertEqual(len(pedidos) - n, 2)                    # lembra a ação nova e a tabela de gemas
            with self.assertRaises(X.SemBuild): X.guia(u + "/velho", "x", pedir)
            for ruim in ("https://maxroll.gg/poe2/x", "https://www.poe-vault.com.mau.com/poe2/", "file:///c:/x"):
                with self.assertRaises(ValueError): X.guia(ruim, "x", pedir)
                with self.assertRaises(ValueError): X.pedir(ruim)
            j = d / "jogo"
            self.assertEqual(X.guardar(r, "Teste Lich", j), "Teste Lich"); X.guardar(r, "Teste Lich", j)
            self.assertEqual(len(list(j.iterdir())), 3)              # mesmo guia: atualiza, não duplica
            self.assertEqual([b["ato"] for b in B.grupos(j)["Teste Lich"]], [1, 4])
            meu = j / "Outra - Act 1.build"; meu.write_text('{"link": "meu", "skills": ["x"]}', encoding="utf8")
            outra = [{**r[0], "name": "Outra - Act 1"}]
            self.assertEqual(X.guardar(outra, "Outra", j), "Outra 2"); self.assertIn("meu", meu.read_text(encoding="utf8"))
        finally:
            X.MEMORIA = antiga

    def test_registro(self):
        import tempfile
        from oracle import registro as R
        a = Path(tempfile.mkdtemp()) / "Client.txt"
        b = "2026/12/27 11:56:08 1 a [INFO Client 1] "
        a.write_text(b + ": Testador (Bruxa) chegou ao nível 24\n" + b + 'Generating level 22 area "G2_13" with seed 1\n', encoding="utf8")
        r = R.Registro(a, "Testador")
        self.assertEqual(r.ler(), [("nivel", 24), ("nivel_area", 22), ("area", "G2_13")]); self.assertEqual(r.ler(), [])
        with a.open("a", encoding="utf8") as f:
            f.write(b + ": Outro (Bruxa) chegou ao nível 90\n" + b + "#Fulano: : Testador (Bruxa) chegou ao nível 99\n"
                    + b + ": Testador (Witch) is now lev"); f.flush()
            self.assertEqual(r.ler(), [])            # linha pela metade espera o resto
            f.write("el 25\n"); f.flush()
            self.assertEqual(r.ler(), [("nivel", 25)])
        a.write_text(b + 'Generating level 33 area "G3_1" with seed 1\n', encoding="utf8")
        self.assertEqual(r.ler(), [("nivel_area", 33), ("area", "G3_1")]); self.assertEqual((R.ato("G3_1"), R.ato("Sanctum_1")), (3, None))

    def test_abrir_com_o_windows(self):
        import tempfile, threading, time, winreg
        from unittest import mock
        from oracle import inicio as I
        base = r"Software\\NTZOracleTeste".replace("\\\\", "\\")
        d = Path(tempfile.mkdtemp())
        with mock.patch.multiple(I, RUN=base, APROVADO=base + "A", ABRIR=d / "abrir", FECHAR=d / "fechar"):
            try:
                self.assertFalse(I.ligado()); I.ligar(False)                      # desligar o que não existe não é erro
                I.ligar(True); self.assertTrue(I.ligado()); self.assertTrue(I.comando().endswith(I.QUIETO))
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + "A") as k:
                    winreg.SetValueEx(k, I.NOME, 0, winreg.REG_BINARY, b"\x03" + bytes(11))
                self.assertFalse(I.ligado())                                      # desativado no Gerenciador de Tarefas
                I.ligar(True); self.assertTrue(I.ligado())
                I.ligar(False); self.assertFalse(I.ligado())
            finally:
                for x in (base, base + "A"):
                    try: winreg.DeleteKey(winreg.HKEY_CURRENT_USER, x)
                    except OSError: pass
            v = iter([None, None, (0, 0, 1, 1)])
            self.assertTrue(I.esperar(lambda: next(v), 0.01))                     # o jogo abriu
            threading.Timer(0.1, (d / "abrir").touch).start(); self.assertTrue(I.esperar(lambda: None, 0.01))
            (d / "fechar").touch(); self.assertFalse(I.esperar(lambda: None, 0.01)); self.assertFalse((d / "fechar").exists())

    def test_atualizar_sozinho(self):
        import hashlib, io, tempfile
        from unittest import mock
        from oracle import atualizar as A
        d, exe = Path(tempfile.mkdtemp()), b"instalador" * 9000
        nome, url = "NTZ-Oracle-v99.0.0-instalador.exe", f"https://github.com/{A.REPO}/releases/download/v99.0.0/"
        def l(**k):
            a = {"name": nome, "digest": "sha256:" + hashlib.sha256(exe).hexdigest(), "size": len(exe), "browser_download_url": url + nome}
            return {"tag_name": k.pop("tag", "v99.0.0"), "assets": [{**a, **k}]}
        self.assertEqual(A.escolher(l())[0], "99.0.0")
        for x in (l(tag="v0.9.0"), l(tag="v" + A.VERSAO), l(tag="v99.0.0; x"), l(digest=None), l(name="outro.exe"), l(size=10**9),
                  l(browser_download_url="https://exemplo.com/" + nome), {**l(), "prerelease": True}, {}):
            self.assertIsNone(A.escolher(x), x)
        abrir, rodou = lambda r, timeout: io.BytesIO(exe), []
        with mock.patch.multiple(A, PASTA=d, NOTA=d / "pronta.json", DADOS_JOGADOR=d / "p.json"):
            self.assertEqual(A.baixar(l(), abrir), "")                            # pelo código ou pelo zip: só avisa
            with mock.patch.object(A, "pasta_instalada", lambda: d):
                self.assertEqual(A.baixar(l(digest="sha256:" + "0" * 64), abrir), "")      # arquivo diferente do anunciado
                self.assertFalse(A.aplicar("normal", rodou.append)); self.assertFalse(list(d.glob("*.exe")))
                (d / "p.json").write_text('{"atualizar": false}'); self.assertEqual(A.baixar(l(), abrir), "")
                (d / "p.json").unlink(); self.assertEqual(A.baixar(l(), abrir), "99.0.0")
                roda = lambda c, **k: rodou.append(c)
                self.assertTrue(A.aplicar("quieto", roda)); self.assertIn("/REABRIR=quieto", rodou[0])
                self.assertFalse(A.aplicar("quieto", roda)); self.assertEqual(A.baixar(l(), abrir), "")    # uma tentativa por versão
                A.limpar(); A.baixar(l(), abrir); (d / "instalador.exe").write_bytes(b"trocado")
                self.assertFalse(A.aplicar("", roda)); self.assertEqual(len(rodou), 1)

    def test_mapa_atual(self):
        import tempfile
        from oracle import registro as R
        a = Path(tempfile.mkdtemp()) / "Client.txt"
        b = "2026/12/27 11:56:08 1 a [INFO Client 1] "
        a.write_text(b + 'Generating level 69 area "MapRuina" with seed 77\n' + b + "[SCENE] Set Source [(null)]\n" + b + "[SCENE] Set Source [Ruína]\n"
                     + b + ": 9 monstros antigos\n", encoding="utf8")
        r = R.Registro(a, "Testador")
        self.assertEqual(r.ler(), [("nivel_area", 69), ("area", "MapRuina")])          # sem ter perguntado, não há resposta
        self.assertEqual((r.lugar, r.semente), ("Ruína", "77"))
        with a.open("a", encoding="utf8") as f:
            r.esperando = True
            f.write(b + ": Testador (Bruxa) chegou ao nível 30\n" + b + "#Fulano: 3 monstros\n" + b + ": 23 monstros restantes.\n" + b + ": outra\n"); f.flush()
            self.assertEqual(r.ler(), [("nivel", 30), ("restam", "23 monstros restantes.")])
        self.assertFalse(r.esperando)
        self.assertTrue(R.SEM_LUTA.search("G2_town") and R.SEM_LUTA.search("HideoutFelled") and not R.SEM_LUTA.search("G2_8"))
        c = R.Cronometro()
        c.entrar("m", 10); self.assertEqual(c.total(70), 60)
        c.entrar(None, 100); self.assertEqual(c.total(500), 0)       # na cidade o tempo para
        c.entrar("m", 500); self.assertEqual(c.total(530), 120)
        c.entrar("outro", 600); self.assertEqual(c.total(605), 5)

    def test_passos(self):
        from oracle import passos as P
        ps = json.loads((RAIZ / "perfis/ed_lacaios_passos.json").read_text(encoding="utf8"))["passos"]
        self.assertEqual(len({p["id"] for p in ps}), len(ps))
        self.assertTrue(all(len(p[l]) == 2 for p in ps for l in ("pt", "en")))
        self.assertEqual([p["id"] for p in P.agora(ps, 25, 2, ["b1"])], ["b2", "b3", "b4"])
        self.assertEqual([p["id"] for p in P.agora(ps, 5, 1, [])], ["a1", "a3"])
        self.assertEqual([p["id"] for p in P.da_area(ps, "Sanctum_1_Foyer_1", [])], ["b2"])
        self.assertEqual((P.gema_atual(25), P.proxima_gema(25)), (7, (8, 26, 48)))
        self.assertEqual((P.gema_atual(3), P.proxima_gema(95)), (0, None))

    def test_culpado(self):
        from oracle import guia as G
        am = L.ler(montar("en", "Lunar Amulet", [("#% to all Elemental Resistances", -10)]))
        an = L.ler(montar("en", "Ruby Ring", [("#% to Fire Resistance", 10)]))
        self.assertEqual([(s, n) for s, _, n in G.culpados({"amuleto": am, "anel1": an})], [("amuleto", {"fogo": -10, "gelo": -10, "raio": -10})])

    def test_guia(self):
        import base64, gzip
        from oracle import guia as G
        perso = {"nivel": 25, "str": 29, "dex": 26, "int": 50, "fogo": -10, "gelo": 13, "raio": -11, "caos": 0}
        self.assertEqual(G.res_fracas(perso), ["raio", "fogo", "gelo"])
        for s, qs in G.QUER.items():
            self.assertTrue(all(q == G.RES or G.ids()[q] for q in qs), s)
        it = L.ler(montar("en", "Topaz Ring", [("#% to Lightning Resistance", 20), ("# to maximum Life", 35)]))
        self.assertEqual(G.falta_no_item("anel1", it, perso), [])
        self.assertEqual(G.falta_no_item("anel1", None, perso), [G.RES, G.VIDA])
        self.assertEqual(G.falta_no_item("anel1", None, {**perso, "fogo": 75, "gelo": 75, "raio": 75}), [G.VIDA])
        self.assertEqual(sorted(x[0] for x in G.prioridade(perso, {"anel1": it})), sorted(av.SLOTS))
        self.assertEqual(G.prioridade(perso, {"anel1": it})[-1][0], "anel1")
        def abre(slot):
            link = G.busca(slot, None, perso, "Conquerors of Wraeclast").rsplit("/", 1)[1]
            return json.loads(gzip.decompress(base64.urlsafe_b64decode(link + "=" * (-len(link) % 4))))
        self.assertEqual(abre("botas")["filters"]["req_filters"]["filters"]["int"], {"max": 50})
        q = abre("anel1")
        self.assertEqual(q["filters"]["req_filters"]["filters"], {"lvl": {"max": 25}})
        self.assertEqual(q["stats"][0]["filters"][0]["id"], G.PSEUDO["raio"])

    def test_combinar_fontes(self):
        from oracle import filtro as F
        n = lambda ex: {"ex": ex, "ok": True}
        r = F.combinar(n(100), 121); self.assertEqual((round(r["ex"]), r["ok"]), (110, True))
        r = F.combinar(n(100), 900); self.assertEqual((r["ex"], r["ok"]), (100, False))
        self.assertTrue(F.combinar(n(100), None)["ok"]); self.assertFalse(F.combinar(None, 50)["ok"])

    def test_filtro(self):
        from oracle import filtro as F
        cond = ["Rarity Normal Magic Rare Unique", "AreaLevel >= 12", "BaseEnergyShield > 0", "BaseEvasion 0", "BaseArmour 0", "Identified False"]
        base = ("#x\nShow\n\tClass == " + F.lista(F.EQUIP) + '\n\tBaseType == "Divine Orb" "Orb of Chance" "Vaal Orb" "Rare Thing" '
                '"Gold Amulet" "Silk Robe" "Heavy Belt" "Diamond"\n' + "".join(f"\t{l}\n" for l in cond + sum(F.ESTILO.values(), []))
                + "\n#=====\n# [[0300]] A\n#=====\nShow\n\tSockets >= 2\n#=====\n# [[1100]] B\n#=====\nShow\n\tRarity Rare\nHide\n\tRarity Normal\n")
        i = lambda ex, ok=True, **k: {"ex": ex, "ok": ok, **k}
        pr = {"liga": "L", "quando": 0, "divino": 371, "itens": {"Divine Orb": i(371), "Orb of Chance": i(15), "Vaal Orb": i(4),
              "Rare Thing": i(900, False), "Nome Que Nao Existe": i(999)},
              "unicos": {"A": i(1, base="Gold Amulet"), "B": i(50, base="Gold Amulet"), "C": i(5000, base="Silk Robe"), "C2": i(9, base="Silk Robe"), "G": i(400, base="Diamond"),
                         "D": i(1, base="Heavy Belt"), "E": i(9000, False, base="Heavy Belt"), "F": i(9, base="Inexistente")}}
        t, n = F.gerar(pr, base)
        self.assertEqual(n, {"divino": 1, "alto": 0, "medio": 2, "baixo": 0, "unicos": {"sorte": 2, "divino": 1, "unico": 1}})      # D/E: preco incerto, aparece
        novo = t[:t.index("BASE NEVERSINK =")]
        for x in ("Nome Que Nao Existe", "Rare Thing", "Inexistente"):
            self.assertNotIn(x, novo)
        self.assertTrue(F.validar(novo.replace('"Divine Orb"', '"Divin Orb"', 1), base))
        self.assertTrue(F.validar(novo.replace("SetFontSize", "SetFont", 1), base))
        with self.assertRaises(ValueError):
            F.gerar(pr, base.replace(F.ANCORAS[1], "outro"))

    def test_filtro_so_mostra_build_ou_venda(self):
        """Com o filtro base e os preços reais desta máquina."""
        import simular_filtro as S
        from oracle import filtro as F
        fb, pr = RAIZ / "dados/neversink-base.filter", F.carregar_precos()
        if not fb.exists() or not pr:
            self.skipTest("sem filtro base")
        fb = fb.read_text(encoding="utf8")
        b = S.ler(F.gerar(pr, fb, {"nome": "Lich", "armas": ["Foci", "Staves", "Wands"], "defesas": ["es"]})[0])
        ve = lambda bs, c, r="Rare", area=26, **k: S.ver(bs, {"BaseType": "?", "Class": c, "Rarity": r, "AreaLevel": area, "ItemLevel": area, **k})[0]
        for area in (26, 70):
            for c in ("Wands", "Foci", "Rings", "Belts"):
                self.assertTrue(ve(b, c, area=area), c)
            self.assertTrue(ve(b, "Helmets", BaseEnergyShield=30, area=area))
            for c in ("Bows", "Sceptres", "One Hand Maces", "Tower Shields"):
                for r in ("Normal", "Magic", "Rare"):
                    self.assertFalse(ve(b, c, r, area), (c, r))
            for d in ({"BaseArmour": 50}, {"BaseEvasion": 50}, {"BaseEnergyShield": 20, "BaseArmour": 20}):
                self.assertFalse(ve(b, "Helmets", area=area, **d), d)
            for m in ("Divine Orb", "Exalted Orb", "Chaos Orb", "Orb of Transmutation", "Scroll of Wisdom", "Gold"):
                self.assertTrue(ve(b, "Stackable Currency", "Normal", area, BaseType=m, StackSize=1), m)
            for g in ("Uncut Skill Gem", "Uncut Spirit Gem", "Uncut Support Gem"):
                self.assertTrue(ve(b, "Uncut", "Normal", area, BaseType=g, GemLevel=9), g)
            self.assertTrue(ve(b, "Quest Items", "Normal", area)); self.assertTrue(ve(b, "Coisa Nova Da Liga", "Normal", area))
        self.assertFalse(ve(b, "Bows", "Rare", Sockets=2, Quality=22))
        self.assertTrue(ve(b, "Wands", "Magic")); self.assertFalse(ve(b, "Wands", "Normal")); self.assertTrue(ve(b, "Bows", "Normal", 2))
        for area in (26, 70):                                       # nada que vale 0.7+ some
            for n, p in pr["itens"].items():
                if p["ex"] >= F.LIXO and p["ok"] and n in F.nomes_validos(fb):
                    self.assertTrue(ve(b, "Stackable Currency", "Normal", area, BaseType=n), n)
        caros = {v["base"] for v in pr["unicos"].values() if v["ex"] >= 3 and v["base"] in F.nomes_validos(fb)}
        self.assertEqual([x for x in caros if not ve(b, "Rings", "Unique", BaseType=x)], [])
        lich = {"nome": "Lich", "armas": ["Foci", "Staves", "Wands"], "defesas": ["es"]}
        leve, forte = (S.ler(F.gerar(pr, fb, lich, k)[0]) for k in (F.LEVE, F.FORTE))
        for area in (26, 70):
            self.assertTrue(ve(leve, "Bows", "Rare", area)); self.assertFalse(ve(leve, "Bows", "Normal", area))
            self.assertTrue(ve(forte, "Wands", "Rare", area)); self.assertFalse(ve(forte, "Wands", "Magic", area))
            self.assertFalse(ve(forte, "Bows", "Rare", area))
            for m in ("Divine Orb", "Exalted Orb", "Scroll of Wisdom"):
                self.assertTrue(ve(forte, "Stackable Currency", "Normal", area, BaseType=m, StackSize=1), m)
            self.assertFalse(ve(forte, "Stackable Currency", "Normal", area, BaseType="Gold", StackSize=20))
            self.assertTrue(ve(forte, "Stackable Currency", "Normal", area, BaseType="Gold", StackSize=900))
        mapas = S.ler(F.gerar(pr, fb, forca=F.PARA_MAPAS)[0])
        self.assertTrue(ve(mapas, "Wands", "Rare", 70, ItemLevel=78))
        self.assertFalse(ve(mapas, "Wands", "Rare", 70, ItemLevel=70))
        self.assertTrue(ve(mapas, "Rings", "Rare", 70, ItemLevel=70))
        self.assertTrue(ve(mapas, "Wands", "Rare", 20, ItemLevel=20))         # na campanha não exige nível de item
        uber = S.ler(F.gerar(pr, fb, forca=F.UBER)[0])
        for nivel, arma, anel in ((82, True, True), (78, False, True), (70, False, False)):
            self.assertEqual((ve(uber, "Wands", "Rare", 79, ItemLevel=nivel), ve(uber, "Rings", "Rare", 79, ItemLevel=nivel)), (arma, anel), nivel)
        self.assertTrue(ve(uber, "Wands", "Rare", 20, ItemLevel=20))
        for m in ("Divine Orb", "Exalted Orb", "Chaos Orb"):
            self.assertTrue(ve(uber, "Stackable Currency", "Normal", 79, BaseType=m, StackSize=1), m)
        for bs in (b, forte, mapas, uber):
            for n in (14, 15, 16):
                self.assertTrue(ve(bs, "Waystones", "Rare", 79, BaseType=f"Waystone (Tier {n})", WaystoneTier=n), n)
        barata = next(k for k, p in pr["itens"].items() if F.faixa(p["ex"], pr["divino"]) == "baixo" and p["ok"] and k in F.nomes_validos(fb) and k not in F.UTEIS)
        for area, pilha, certo in ((79, 1, False), (79, 9, True), (26, 1, True)):
            self.assertEqual(ve(uber, "Stackable Currency", "Normal", area, BaseType=barata, StackSize=pilha), certo, (barata, area, pilha))
        n = S.ler(F.gerar(pr, fb, {"nome": "?", "armas": [], "defesas": ["es", "armour", "evasion"]})[0])
        self.assertTrue(ve(n, "Bows", "Rare"))                      # build sem arma conhecida: não esconde arma

    def test_atualizar_reaproveita_e_avisa_so_se_mudou(self):
        import tempfile, time
        from oracle import filtro as F
        guarda = F.PRECOS, F.BASE, F.BASE_MAPAS, F.BASE_UBER, F.buscar_precos, F.baixar, F.gerar
        with tempfile.TemporaryDirectory() as d:
            d, pedidos = Path(d), []
            try:
                F.PRECOS, F.BASE, F.BASE_MAPAS, F.BASE_UBER = d / "p.json", d / "b.filter", d / "m.filter", d / "u.filter"
                F.baixar = lambda u: (pedidos.append(u), json.dumps({"economyLeagues": [
                    {"name": "HC X", "hardcore": True, "indexed": True}, {"name": "X", "hardcore": False, "indexed": True}]})
                    if u == F.LIGAS else "\nShow" * 120)[1]
                F.buscar_precos = lambda liga: (pedidos.append(liga), {"liga": liga, "quando": time.time()})[1]
                corpo = ["a"]
                F.gerar = lambda p, b, build=None, forca=1: ("#\n" * 7 + str(time.time()) + "\n" + corpo[0], {})
                self.assertTrue(F.atualizar(destino=d, validade=600)[1]["mudou"])
                self.assertIn("X", pedidos)                          # liga atual, nunca a hardcore
                n = len(pedidos)
                self.assertFalse(F.atualizar(destino=d, validade=600)[1]["mudou"])      # só a hora mudou
                corpo[0] = "b"
                self.assertTrue(F.atualizar(destino=d, validade=600)[1]["mudou"])
                self.assertEqual(len(pedidos), n)                    # trocar de build não baixa nada
                F.atualizar(destino=d, validade=600, forca=F.PARA_MAPAS)
                self.assertEqual(pedidos[n:], [F.URL_MAPAS])         # o nível Mapas só busca o arquivo que falta
                F.atualizar(destino=d, validade=600, forca=F.UBER)
                self.assertEqual(pedidos[n + 1:], [F.URL_UBER])
                F.atualizar("Standard", destino=d, validade=600)
                self.assertIn("Standard", pedidos)                   # liga escolhida vale na hora
            finally:
                F.PRECOS, F.BASE, F.BASE_MAPAS, F.BASE_UBER, F.buscar_precos, F.baixar, F.gerar = guarda

    def test_sem_nome_nao_le_nivel_dos_outros(self):
        from oracle import registro as R
        r = R.Registro(Path("x"), "")
        l = ["2026/12/27 1 a [INFO Client 1] : Outro (Witch) is now level 90"]
        self.assertEqual(list(r.eventos(l)), [])
        r.trocar_nome("Outro")
        self.assertEqual(list(r.eventos(l)), [("nivel", 90)])

    def test_nada_pessoal_no_que_vai_a_publico(self):
        self.assertIn("dados/", (RAIZ / ".gitignore").read_text(encoding="utf8"))
        ruim = re.compile("@gm" + r"ail|[a-z]:[\\\\/]+users[\\\\/]", re.I)
        for f in RAIZ.rglob("*"):
            if f.suffix in (".py", ".pyw", ".json", ".md", ".bat", ".yml", ".spec") and not {"dados", "dist", "build", ".git"} & set(f.relative_to(RAIZ).parts):
                self.assertIsNone(ruim.search(f.read_text(encoding="utf8")), f)

    def test_tela_numeros(self):
        from oracle import tela as T
        for t, v in {"-10%": -10, "(-10/6)": -1, "00/0": 0, "096": 0, "0/0": 0, "(0%)": 0, "23%": 23, "\u22125%": -5, "2396": 23,
                     "75%": 75, "FRIO": None, "23": None, "": None}.items():
            self.assertEqual(T.porcento(t), v, t)
        r = T.interpretar({"nivel": ["NíVEL 25 BRUXA <", "NIVEL 25 BRUXA"], "str": ["29"], "dex": ["26", "26", "28"], "int": ["50"],
                           "fogo": ["-10% (-10%)", "(-10%)"], "gelo": ["(13%)"], "raio": ["75% (91%)"], "nome": ["ABC", "ABC", "A8C"]})
        self.assertEqual((r["nivel"], r["str"], r["dex"], r["int"], r["fogo"], r["gelo"], r["raio"], r["nome"], r["classe"]),
                         (25, 29, 26, 50, -10, 13, 75, "ABC", "BRUXA"))
        self.assertNotIn("caos", r)                                  # não leu: não inventa
        self.assertTrue(T.valida(r))
        self.assertFalse(T.valida(T.interpretar({"str": ["29"], "nivel": ["Baú"]})))
        self.assertEqual(T.parecido("LTc,A: CONQUERORS OF WRAECIAST".partition(":")[2], ["Standard", "Conquerors of Wraeclast", "HC Conquerors of Wraeclast"], 0.8),
                         "Conquerors of Wraeclast")
        self.assertIsNone(T.parecido("Outro", ["Testador"]))

    def test_historico(self):
        import tempfile
        from oracle import registro as R
        p = "2026/12/27 10:00:00 1 a [INFO Client 1] "
        g, pas = p + "Got Instance Details from login server", lambda i, un="": p + f"Successfully {un}allocated passive skill id: {i}, name: X"
        l = [p + ": Velho (Monge) chegou ao nível 9", pas("v1"), g,
             p + ": Testador (Bruxa) chegou ao nível 2", pas("a"), pas("b"), g, pas("c"), pas("a", "un"), g,
             p + ": Testador (Bruxa) chegou ao nível 3", p + ": Amigo (Monge) chegou ao nível 7", pas("d"), g,
             p + "Amigo: oi", pas("e"), g, p + "#Fulano: : Testador (Bruxa) chegou ao nível 99", p + "Velho: eu", pas("v2")]
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.txt"; f.write_text("\n".join(l), encoding="utf8")
            h = R.historico(f, "testador")
            self.assertEqual((h["nome"], h["nivel"], h["tem"], h["saiu"]), ("Testador", 3, ["b", "c", "d", "e"], ["a"]))
            self.assertEqual(R.historico(f, "Velho")["tem"], ["v1", "v2"])
            self.assertEqual(R.historico(f)["nome"], "Amigo")          # sem saber quem é: o último; a tela (F8) corrige
        self.assertEqual(R.historico(Path("nao-existe"))["nome"], "")

    def test_parecidos(self):
        import base64, gzip
        from oracle import guia as G
        it = L.ler(montar("pt", "Withered Wand", MODS))
        u = G.parecidos(it, "Liga X")
        self.assertTrue(u.startswith("https://www.pathofexile.com/trade2/search/poe2/Liga%20X/"))
        x = u.rsplit("/", 1)[1]; q = json.loads(gzip.decompress(base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))))
        f = q["stats"][0]
        self.assertGreaterEqual(len(f["filters"]), 4)
        self.assertLess(f["value"]["min"], len(f["filters"]))
        self.assertEqual(q["filters"]["type_filters"]["filters"]["category"]["option"], "weapon.wand")
        self.assertIsNone(G.parecidos(L.ler(montar("pt", "Withered Wand", [])), "X"))

    def test_queda_de_resistencia(self):
        F, R = "#% to Fire Resistance", "#% to Lightning Resistance"
        it = lambda *m: L.ler(montar("pt", "Iron Ring", list(m)))
        def q(velho, novo, **p):
            ps = {**PERSO, "nivel": 26, "fogo": 20, "raio": 20, "gelo": 20, "caos": 0, **p}
            return av.quedas(av.comparar(novo, [velho], ps, PERFIL, "anel1"), ps, 30)
        vida = ("# to maximum Life", 60)
        self.assertEqual(q(it((F, 25)), it(vida)), [("fogo", 20, -5)])
        self.assertEqual(q(it((F, 25)), it(vida), fogo=95), [])      # sobra resistência: não alarma
        self.assertEqual(q(it((F, 25)), it((F, 23))), [])            # queda pequena
        self.assertEqual(q(it((F, 25)), it((R, 25))), [("fogo", 20, -5)])
        self.assertEqual(q(it(vida), it((F, 25))), [])

    def test_qualidade_dos_atributos(self):
        """Nível, prefixo ou sufixo e espaço livre, no texto detalhado de cada idioma."""
        vida, fogo = "# to maximum Life", "#% to Fire Resistance"
        for lg in L.IDIOMAS:
            s = L.carregar(lg)["s"]
            simples = montar(lg, "Iron Ring", [(vida, 40), (fogo, 12)]).replace(s["RARITY"] + "Y", s["RARITY"] + s["RARITY_RARE"])
            it = L.ler(simples)
            self.assertEqual((it.raridade, it.afixos, L.vagas(it)), ("raro", [], None), lg)
            partes = simples.split("\n--------\n")
            a, b = partes[-1].split("\n")
            fecha = "»" if s["PREFIX_MODIFIER"].endswith("«") else ""
            cab = lambda k, n: "{ " + s[k] + f' "X"{fecha} ({s["TIER"]} {n}) — Y }}'
            partes[-1] = "\n".join([cab("PREFIX_MODIFIER", 4), a, cab("SUFFIX_MODIFIER", 7), b])
            it = L.ler("\n--------\n".join(partes))
            self.assertEqual([(x[0], x[1], len(x[2])) for x in it.afixos], [("p", 4, 1), ("s", 7, 1)], lg)
            self.assertEqual(L.vagas(it), (2, 2), lg)
            self.assertEqual((it.mods[vida], it.mods[fogo]), (40, 12), lg)
            it.corrompido = True
            self.assertIsNone(L.vagas(it))

    def test_dano_da_arma(self):
        for lg in L.IDIOMAS:
            it = L.ler(montar(lg, "Crude Bow", [("# to Dexterity", 5)], props=(("PHYSICAL_DAMAGE", "10-20 (augmented)"), ("FIRE_DAMAGE", "4-6"), ("ATTACK_SPEED", "1.50"))))
            self.assertEqual((it.dps["fisico"], it.dps["elemental"], it.dps["total"]), (22.5, 7.5, 30), lg)
            self.assertEqual(L.ler(montar(lg, "Withered Wand", [("# to Intelligence", 8)])).dps, {})
        forte = L.ler(montar("en", "Crude Bow", [("#% increased Physical Damage", 90)], props=(("PHYSICAL_DAMAGE", "20-40"), ("ATTACK_SPEED", "1.50"))))
        perfil = {**PERFIL, "arma_ataque": True}
        r = av.comparar(forte, [it := L.ler(montar("en", "Crude Bow", [("# to Dexterity", 5)], props=(("PHYSICAL_DAMAGE", "10-20"), ("ATTACK_SPEED", "1.50"))))], PERSO, perfil, "principal")
        self.assertEqual(r.dps, (22.5, 45)); self.assertGreater(r.diferenca, 40)
        self.assertLess(av.comparar(it, [forte], PERSO, perfil, "principal").diferenca, -20)
        self.assertEqual(av.comparar(forte, [it], PERSO, PERFIL, "principal").dps, ())       # build de magia: o dano da arma não conta

    def test_mapa(self):
        from oracle import mapas as M
        calmo, maximo = "Monsters are Armoured", "#% maximum Player Resistances"
        fogo = "Monsters deal #% of Damage as Extra Fire"
        def pedra(lg, *mods):
            d = L.carregar(lg)
            nome = next(k for k, v in d["outros"].items() if v == "Waystone (Tier 5)")
            linhas = [d["rotulo"][r].replace("#", str(n), 1) for r, n in mods]
            return f"{d['s']['ITEM_CLASS']}X\n{d['s']['RARITY']}{d['s']['RARITY_RARE']}\nNome\n{nome}\n--------\n{d['s']['ITEM_LEVEL']}70\n--------\n" + "\n".join(linhas)
        perso = {"fogo": 75, "gelo": 75, "raio": 75, "caos": 0}
        for lg in L.IDIOMAS:
            m = M.ler(pedra(lg, (calmo, 0)))
            self.assertEqual((m["ref"], m["mods"][0][0], M.julgar(m, perso)), ("Waystone (Tier 5)", calmo, ("tranquilo", [])), lg)
            m = M.ler(pedra(lg, (maximo, -9), (fogo, 30)))
            self.assertEqual([r for r, _ in m["mods"]], [maximo, fogo], lg)
            self.assertEqual(M.julgar(m, perso)[0], "cuidado", lg)
            self.assertEqual(M.julgar(m, {**perso, "fogo": 20})[0], "perigoso", lg)     # mesma pedra, resistência baixa
        m, bom = M.ler(pedra("pt", (calmo, 0))), {**perso, "nivel": 70}                 # mapa 5: monstros de nível 69
        self.assertEqual((M.nivel_dos_monstros(m), M.julgar(m, bom)), (69, ("tranquilo", [])))
        for muda, certo in (({"nivel": 66}, "tranquilo"), ({"nivel": 62}, "cuidado"), ({"nivel": 59}, "perigoso"), ({"fogo": 60}, "tranquilo"),
                            ({"fogo": 20}, "cuidado"), ({"nivel": 62, "fogo": 20}, "perigoso"), ({"fogo": 60, "gelo": 60, "caos": -10}, "cuidado")):
            self.assertEqual(M.julgar(m, {**bom, **muda})[0], certo, muda)
        self.assertIsNone(M.ler(ARMAGEDDON)); self.assertIsNone(M.ler("qualquer coisa"))
        refs = {r for _, r, _ in L.carregar("en")["stats"]}
        self.assertEqual({*M.PERIGO, *M._EXTRA} - refs, set())

    def test_campanha(self):
        import tempfile
        from oracle import campanha as C, registro as R
        self.assertEqual(len(C.POR_ID), len(C.BONUS))
        for a in range(1, 7):                    # 2 missões de +2 pontos por ato: 24 no total, como dizem os guias
            self.assertEqual(sum(b[4] is C._P for b in C.BONUS if b[1] == a), 2, a)
        self.assertEqual([b[1] for b in C.pendentes(2, [])][:4], [2] * 4)
        self.assertEqual((C.descompasso(26, 30), C.descompasso(26, 31), C.descompasso(26, 21)), (0, 1, -1))
        h = "2026/12/27 10:00:0"
        def pontos(n): return f"{h}{n} 1 a [INFO Client 1] : Você recebeu 2 pontos.\n{h}{n} 1 a [INFO Client 1] : Você recebeu 2 pontos de armas.\n"
        area = lambda a: f'{h}0 1 a [INFO Client 1] Got Instance Details\n{h}0 1 a [DEBUG Client 1] Generating level 10 area "{a}" with seed 1\n'
        sobe = lambda n: f"{h}1 1 a [INFO Client 1] : {n} (Bruxa) chegou ao nível 9\n"
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "log.txt"
            f.write_text(area("G1_11") + sobe("Um") + pontos(2) + area("G1_town") + pontos(3) + area("G2_4_1") + sobe("Dois") + pontos(4)
                         + area("G1_12") + sobe("Um") + pontos(5) + f"{h}6 1 a [INFO Client 1] : 2 itens identificados\n" * 2, encoding="utf8")
            self.assertEqual(R.historico(f, "Um")["bonus"], ["G1_11", "G1_13_1"])
            self.assertEqual(R.historico(f, "Dois")["bonus"], ["G2_4_1"])

    def test_veredito_da_conta(self):
        from oracle import builds, leitor, motor as M
        v = M.veredito
        self.assertEqual(v("manter", 12, 0), "troca")
        self.assertEqual(v("troca", -20, 1), "manter")
        self.assertEqual(v("troca", -20, 30), "troca")        # um lado compensa o outro: quem decide é a estimativa
        self.assertEqual(v("empate", 1, 1), "empate")
        self.assertEqual(v("bloqueado", 50, 50), "bloqueado") # sem atributo para usar, dano não muda nada
        self.assertEqual(v("manter", None, 5), "manter")
        self.assertEqual(M.soltos({"str": 34, "dex": 26, "int": 50}, {"Str": 14, "Dex": 26, "Int": 35}, 7), {"str": 4, "dex": 0, "int": 3})

    def test_item_em_ingles(self):
        from oracle import leitor
        for lg in leitor.IDIOMAS:
            t = leitor.em_ingles(leitor.ler(montar(lg, "Withered Wand", [("# to Level of all Chaos Spell Skills", 2), ("#% increased Spell Damage", 34)])))
            self.assertIn("34% increased Spell Damage", t, lg)
            self.assertIn("+2 to Level of all Chaos Spell Skills", t, lg)
            self.assertIn("\nWithered Wand\n", t, lg)

    def test_dano_real(self):
        from oracle import builds, leitor, motor as M
        if not M.existe():
            self.skipTest("motor/ ausente: python ferramentas/pegar_motor.py")
        gema = next(i for i, g in builds.dados()["gemas"].items() if g[1] == "Essence Drain")
        fase = {"asc": "Witch3", "gemas": [(gema, [])]}
        peca = lambda n, d: leitor.ler(montar("pt", "Withered Wand", [("# to Level of all Chaos Spell Skills", n), ("#% increased Spell Damage", d)]))
        est = {"perso": {"nivel": 27, "str": 14, "dex": 7, "int": 60}, "ato": 2, "pegas": ["spells18", "spells15"], "bonus": []}
        m = M.Motor()
        try:
            texto, gemas, nivel, r = m.personagem(est, fase, {"principal": peca(1, 20)})
            self.assertEqual(r["base"]["Spirit"], 30)                                   # bônus do ato 1
            self.assertEqual((r["nos"], r["gemas"]), (3, [["Essence Drain 8"]]))        # início da classe + 2
            troca = lambda n, d: M.comparar(m.trocar(texto, gemas, nivel, "principal", peca(n, d)))[0]
            self.assertAlmostEqual(troca(1, 20), 0, places=3)
            self.assertGreater(troca(2, 20), 5)
            a, b, c = (m.trocar(texto, gemas, nivel, "principal", peca(1, d))["novo"]["total"] for d in (0, 200, 400))      # grande: o jogo arredonda o dano, e em nível baixo isso pesa
            self.assertAlmostEqual(b - a, c - b, delta=0.02 * (b - a))                  # "aumentado" soma em linha reta
            self.assertLess(M.comparar(m.trocar(texto, gemas, nivel, "principal", None))[0], 0)
        finally:
            m.fechar()

    def test_aviso_nao_se_repete(self):
        import tkinter as tk
        from unittest import mock
        from oracle import sobreposicao as O
        r = tk.Tk(); r.withdraw()
        try:
            with mock.patch.object(O, "area_jogo", return_value=(-3000, 0, -1080, 1080)), mock.patch.object(O, "jogo_na_frente", return_value=True):
                a, x, y = O.Aviso(r, "#000", "#fff", 1), [("Filtro", "#fff", ("Segoe UI", 9))], [("Outro", "#fff", ("Segoe UI", 9))]
                for l in (x, x, x, y, y, x):
                    a.mostrar(l)
                self.assertEqual([l for l, _ in a.fila], [y])      # um na tela, um esperando
                a._sumir(); a._sumir()
                self.assertFalse(a.visivel or a.fila)
                a.mostrar(x); self.assertTrue(a.visivel)           # depois de sumir, pode voltar
        finally:
            r.destroy()

    def test_atalhos(self):
        from oracle import teclas as K
        self.assertEqual(K.ler("Ctrl+Alt+D"), (3, 0x44))
        self.assertEqual(K.ler("shift+space"), (4, 0x20))
        self.assertEqual(K.ler("F8"), (0, 0x77))
        for x in ("Ctrl+C", "D", "Space", "F13", "Ctrl+", "Meta+D", ""):
            self.assertIsNone(K.ler(x), x)                    # do jogo, letra sozinha ou tecla que não existe
        self.assertTrue(all(K.ler(v) for v in K.PADRAO.values()))
        self.assertEqual(len({K.ler(v) for v in K.PADRAO.values()}), len(K.PADRAO))
        for ctrl in (True, False):
            p = K.passos_copiar(0x44, ctrl)
            self.assertEqual(sum(1 for vk, d in p if vk == K.C and d), 1)                 # um aperto, uma cópia
            self.assertEqual({vk for vk, d in p if d} - {vk for vk, d in p if not d}, set())   # nada fica preso
            self.assertEqual(any(vk == K.CTRL for vk, _ in p), not ctrl)                  # não solta o Ctrl que o jogador segura
        import ctypes
        self.assertEqual(ctypes.sizeof(K._ENTRADA), 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)

    def test_janela_ao_lado_do_inventario(self):
        from oracle.sobreposicao import lado_do_painel as L
        jogo = (0, 0, 1920, 1080)
        self.assertEqual(L(1700, 700, 360, 0, jogo), (1920 - 666 - 360, 0))
        self.assertEqual(L(200, 400, 360, 0, jogo), (666, 0))
        self.assertIsNone(L(960, 500, 360, 0, jogo))          # no meio da tela: ao lado do mouse, como antes
        self.assertIsNone(L(100, 100, 360, 0, (0, 0, 1280, 1024)))      # não cabe: não cobre os painéis
        self.assertEqual(L(-1800, 400, 360, 0, (-1920, 0, 0, 1080)), (-1920 + 666, 0))

    def test_janela_do_trade(self):
        from unittest import mock
        from oracle import mercado as M
        for area in ((0, 0, 1920, 1080), (-1080, -847, 0, 1073), (0, 0, 3840, 2160), (0, 0, 1280, 720)):
            x, y, w, h = M.lugar(area)
            self.assertTrue(area[0] <= x and x + w <= area[2] and area[1] <= y and y + h <= area[3], area)
        with mock.patch.object(M, "area_jogo", return_value=None), mock.patch.object(M.webbrowser, "open") as nav:
            M.Mercado().abrir("https://exemplo.test")            # sem o jogo aberto: navegador de sempre
            nav.assert_called_once()

    def test_preco_de_venda(self):
        from oracle import filtro as F
        for ex, v in {0.4: "1 exalted", 12: "11 exalted", 210: "200 exalted", 300: "285 exalted", 2110: "10 divine", 330: "314 exalted"}.items():
            self.assertEqual(F.preco_de_venda(ex, {"divino": 200}), "~b/o " + v)

    def test_busca_do_vendedor(self):
        from oracle import guia as G
        p = {**PERSO, "nivel": 26, "fogo": -10, "gelo": 0, "raio": -11}
        for lg in L.IDIOMAS:
            b = G.busca_vendedor(p, lg)
            self.assertLessEqual(len(b), 50, lg)
            rot = {k: v.casefold() for k, v in L.carregar(lg)["rotulo"].items()}
            partes = b.strip('"').split("|")
            self.assertGreaterEqual(len(partes), 2, (lg, b))
            for ref, parte in zip(["#% to Lightning Resistance", "#% to Fire Resistance"], partes):
                self.assertIn(parte, rot[ref], lg)
                self.assertNotIn(parte, rot["#% increased Spell Damage"], lg)

    def test_valor_prepara_o_item(self):
        """Contas feitas à mão com as regras do StashSage."""
        from oracle import valor as V
        cab = "Item Class: X\nRarity: Rare\nTeste\n{}\n--------\n{}\n--------\nItem Level: 80\n--------\n{}"
        nome, x, _ = V.preparar(L.ler(cab.format("Silk Slippers", "Quality: +20% (augmented)\nEnergy Shield: 120 (augmented)\n--------\nSockets: S S",
            "18% increased Armour, Evasion and Energy Shield (rune)\n--------\n30% increased Movement Speed\n+25 to maximum Energy Shield\n"
            "60% increased Energy Shield\n+13% to Cold and Lightning Resistances")))
        self.assertEqual(nome, "boots_es_only")
        self.assertAlmostEqual(x.pop("es_norm"), 120 / (1.2 * 1.78) * 1.6)
        self.assertEqual({k: v for k, v in x.items() if v}, {"extra_sockets": 1, "#% increased movement speed": 30,
                         "#% to cold resistance": 13, "#% to lightning resistance": 13})
        nome, x, _ = V.preparar(L.ler(cab.format("Crude Bow", "Quality: +20% (augmented)\nPhysical Damage: 120-210 (augmented)\nFire Damage: 20-41 (augmented)\n"
            "Lightning Damage: 5-150 (augmented)\nCritical Hit Chance: 7.50% (augmented)\nAttacks per Second: 1.38 (augmented)",
            "20% increased Physical Damage (rune)\nAdds 6 to 10 Fire Damage (rune)\n--------\n120% increased Physical Damage\nAdds 14 to 31 Fire Damage\n"
            "Adds 5 to 150 Lightning Damage\n15% increased Attack Speed\n+30 to Dexterity")))
        self.assertEqual((nome, x["crit_chance"], x["# to dexterity"]), ("bow", 7.5, 30))
        for k, v in (("physical", 165 / 1.44), ("fire", 30.5 - 8), ("lightning", 77.5), ("total", 165 / 1.44 + 22.5 + 77.5)):
            self.assertAlmostEqual(x["dps_" + k], v * 1.38, msg=k)
        self.assertFalse(set(x) & V.JA_NO_DPS)
        for lg in L.IDIOMAS:                                         # uma flecha e duas flechas têm textos diferentes
            d = L.carregar(lg); s = d["s"]
            um, dois = [next(x for x, r, _ in d["stats"] if r == "Bow Attacks fire # additional Arrows" and ("#" in x) == q) for q in (False, True)]
            for linha, certo in ((um, ("bow attacks fire an additional arrow", 1)), (dois.replace("#", "2"), ("bow attacks fire # additional arrows", 2))):
                it = L.ler(montar(lg, "Crude Bow", []).replace(s["RARITY"] + "Y", s["RARITY"] + s["RARITY_RARE"]) + "\n" + linha)
                self.assertEqual(V.preparar(it)[1].get(certo[0]), certo[1], (lg, linha))
        nome, x, origem = V.preparar(L.ler(ARMAGEDDON))
        self.assertEqual((nome, x["level # chaos bolt"], x["# to level of all chaos spell skills"], x["#% more spell damage"]), ("wand", 4, 2, 26))
        self.assertEqual(origem["#% more spell damage"], "#% more Spell Damage")
        self.assertIsNone(V.preparar(L.ler(ARMAGEDDON.replace("Rare", "Magic"))))
        self.assertEqual(V.separar("Adds 5 to 9 Fire Damage"), ("adds # to # fire damage", 7))
        self.assertEqual(V.separar("Enemies within 1.5 m take 10% more damage"), ("enemies within 1.5 m take #% more damage", 10))

    def test_valor_igual_nos_idiomas(self):
        from oracle import valor as V
        def raro(t, lg):
            s = L.carregar(lg)["s"]
            return t.replace(s["RARITY"] + "Y", s["RARITY"] + s["RARITY_RARE"])
        certo = V.preparar(L.ler(raro(montar("en", "Withered Wand", MODS), "en")))[:2]
        self.assertEqual(len(certo[1]), 6)
        for lg in L.IDIOMAS:
            self.assertEqual(V.preparar(L.ler(raro(montar(lg, "Withered Wand", MODS), lg)))[:2], certo, lg)
            d = L.carregar(lg); s = d["s"]
            base = next(k for k, v in d["outros"].items() if v == "Time-Lost Sapphire")
            t = f"{s['ITEM_CLASS']}X\n{s['RARITY']}{s['RARITY_RARE']}\nTeste\n{base}\n--------\n{s['ITEM_LEVEL']}10\n--------\n" + d["rotulo"]["#% increased Cast Speed"].replace("#", "5")
            j = V.joia(t)
            self.assertEqual(V.preparar(j)[:2], ("time-lost_sapphire", {"#% increased cast speed": 5}), lg)
            self.assertIsNone(V.joia(t.replace(s["RARITY_RARE"], s["RARITY_MAGIC"])), lg)
        self.assertIsNone(V.joia("senha123"))

    def test_valor_modelo(self):
        import os, pickle, struct
        from oracle import valor as V
        texto = lambda t: b"i" + bytes([len(t)]) + t.encode()
        arv = b"[$d#i\x03" + struct.pack(">3f", 1.5, 2, 4)
        self.assertEqual(V._ubjson(b"{" + texto("a") + arv + texto("b") + b"[Ti\x05S" + texto("oi") + b"]}"), {"a": (1.5, 2, 4), "b": [True, 5, "oi"]})
        m = V.Modelo.__new__(V.Modelo)
        m.colunas, m.media, m.escala, m.base, m.lo, m.hi = ["x"], [10.0], [2.0], 1.0, 0.0, 5.5
        m.arvores = [((1, -1, -1), (2, -1, -1), (0, 0, 0), (1.5, 2.0, 4.0))]
        self.assertAlmostEqual(m.prever({"x": 12}), V.expm1(3))
        self.assertAlmostEqual(m.prever({"x": 13}), V.expm1(5))       # igual ao corte vai para a direita
        self.assertAlmostEqual(m.prever({}), V.expm1(3))

        class Mau:
            def __reduce__(self):
                return os.system, ("exit 1",)
        r = V._Leitor(V.io.BytesIO(pickle.dumps(Mau()))).load()       # arquivo de fora nunca executa nada
        self.assertIsInstance(r, V._Peca)
        from oracle.app import fmt_faixa
        pr = {"divino": 376, "caos": 16}
        self.assertEqual([fmt_faixa(*x, pr) for x in ((.4, 30), (31, 235), (367, 2700))], [("1", "30 Exalted"), ("1.9", "15 Chaos"), ("1.0", "7.2 Divine")])
        for v in (5, 80, 5000, 1e6):
            a, b = V.faixa(v)
            self.assertTrue(a < v < b)

    def test_valor_de_verdade(self):
        """Com internet: baixa o modelo e confere que atributo melhor vale mais."""
        from oracle import valor as V
        try:
            liga = json.loads(V.arquivo("bundled_league.json").read_bytes())["id"]
            liga = json.loads(V.arquivo(liga + "__model_set.json").read_bytes())["league"]
            a = V.estimar(L.ler(ARMAGEDDON), liga)
        except V.ErroValor as e:
            self.assertEqual(str(e), "rede")
            self.skipTest("sem internet")
        b = V.estimar(L.ler(ARMAGEDDON.replace("+2 to Level", "+6 to Level")), liga)
        self.assertGreater(b["ex"], a["ex"] * 2)
        self.assertTrue(0 < a["de"] < a["ex"] < a["ate"])
        with self.assertRaises(V.ErroValor):
            V.estimar(L.ler(ARMAGEDDON), "Outra Liga")

    def test_unico_tem_preco_nos_idiomas(self):
        for lg in L.IDIOMAS:
            d = L.carregar(lg); s = d["s"]
            nome = next(k for k, v in d["unicos"].items() if v == "Igniferis")
            b = next(k for k, v in d["bases"].items() if v == "Crimson Amulet")
            it = L.ler(f"{s['ITEM_CLASS']}X\n{s['RARITY']}{s['RARITY_UNIQUE']}\n{nome}\n{b}\n--------\n{s['ITEM_LEVEL']}10")
            self.assertEqual(it.unico, "Igniferis", lg)

    def test_caixinha_cabe_na_tela(self):
        from oracle import sobreposicao as so
        area = (0, 0, 1920, 1080)
        for x, y in [(0, 0), (1919, 1079), (960, 540), (1900, 10)]:
            px, py = so.posicao(x, y, 360, 500, area)
            self.assertTrue(0 <= px <= 1560 and 0 <= py <= 580)
            self.assertFalse(px <= x < px + 360)          # nunca cobre o mouse
        self.assertEqual(so.posicao(-100, 500, 360, 300, (-1920, 0, 0, 1080))[0], -488)   # monitor da esquerda
        cx = (128, 0, 360, 300)
        self.assertFalse(so.deve_sumir(150, 100, (100, 100), cx))
        self.assertFalse(so.deve_sumir(110, 105, (100, 100), cx))
        self.assertTrue(so.deve_sumir(900, 900, (100, 100), cx))


if __name__ == "__main__":
    unittest.main(verbosity=1)
