"""Bônus permanentes da campanha (jogo 1.0) e o quanto a área combina com o nível.

Conferidos em três guias (poexile.com, gameclubz.com e poe2tools.wiki) e no poe2db, que dá o código de cada área."""
# id, ato, área (pt, en), o que fazer (pt, en), o que ganha (pt, en), tipo: "pontos" o jogo registra; "cidade" se entrega na cidade do ato
_P = ("+2 pontos de passiva (conjunto de armas)", "+2 weapon set passive points")
_E = ("Escolha um bônus", "Choose a bonus")
BONUS = [
    ("G1_2", 1, ("Clearfell", "Clearfell"), ("Mate Beira da Matilha Podre e use a cabeça que cai", "Kill Beira of the Rotten Pack and use the head it drops"), ("+10% de resistência a gelo", "+10% cold resistance"), ""),
    ("G1_11", 1, ("Campos de Caça", "Hunting Grounds"), ("Mate o Crowbell e leia o livro", "Kill The Crowbell and read the book"), _P, "pontos"),
    ("G1_12", 1, ("Freythorn", "Freythorn"), ("Mate o Rei nas Brumas e use o crânio", "Kill the King in the Mists and use the skull"), ("+30 de espírito", "+30 spirit"), ""),
    ("G1_13_1", 1, ("Glebas de Ogham", "Ogham Farmlands"), ("Ache o alaúde e devolva para Una na cidade", "Find the lute and return it to Una in town"), _P, "cidade"),
    ("G1_13_2", 1, ("Vilarejo de Ogham", "Ogham Village"), ("Leve as ferramentas para Renly", "Take the smithing tools to Renly"), ("Bancada de reciclagem", "Salvage bench"), ""),
    ("G1_15", 1, ("Mansão de Ogham", "Ogham Manor"), ("Mate Candlemass e use a essência", "Kill Candlemass and use its essence"), ("+20 de vida", "+20 life"), ""),
    ("G2_4_1", 2, ("Keth", "Keth"), ("Mate Kabala e leia o livro", "Kill Kabala and read the book"), _P, "pontos"),
    ("G2_6", 2, ("Vale dos Titãs", "Valley of the Titans"), ("Coloque as duas relíquias dos clãs no altar", "Place both clan relics on the altar"), ("+1 espaço de patuá", "+1 charm slot"), ""),
    ("G2_8", 2, ("Deshar", "Deshar"), ("Pegue a carta do mensageiro morto e leve para Shambrin", "Take the fallen messenger's letter to Shambrin"), _P, "cidade"),
    ("G2_9_2", 2, ("As Torres de Deshar", "The Spires of Deshar"), ("Ative o santuário das Irmãs de Garukhan", "Activate the Sisters of Garukhan shrine"), ("+10% de resistência a raio", "+10% lightning resistance"), ""),
    ("G3_3", 3, ("Ruínas da Selva", "Jungle Ruins"), ("Mate o Punho de Prata e leia o livro", "Kill Mighty Silverfist and read the book"), _P, "pontos"),
    ("G3_4", 3, ("As Criptas Venenosas", "The Venom Crypts"), ("Leve o veneno para Servi. Escolha como se não desse para trocar", "Take the venom to Servi. Choose as if you could not change it"), _E, ""),
    ("G3_6_1", 3, ("Maquinário de Jiquani", "Jiquani's Machinarium"), ("Mate Blackjaw e use o núcleo", "Kill Blackjaw and use the core"), ("+10% de resistência a fogo", "+10% fire resistance"), ""),
    ("G3_7", 3, ("O Charco Azak", "The Azak Bog"), ("Mate Ignagduk e use o crânio", "Kill Ignagduk and use the skull"), ("+30 de espírito", "+30 spirit"), ""),
    ("G3_9", 3, ("O Cofre Derretido", "The Molten Vault"), ("Mate Mektul e leve o martelo para Oswald", "Kill Mektul and take the hammer to Oswald"), ("Bancada do Forjador", "Forgemaster's bench"), ""),
    ("G3_16", 3, ("Aggorat", "Aggorat"), ("Use um coração no altar de sacrifício", "Use a heart on the sacrificial altar"), _P, "pontos"),
    ("G4_2_2", 4, ("Fim da Jornada", "Journey's End"), ("Mate Omnifobia e entregue a missão na cidade", "Kill Omniphobia and hand in the quest in town"), _P, "cidade"),
    ("G4_5_1", 4, ("Prisão Abandonada", "Abandoned Prison"), ("Peça a bênção da deusa na capela", "Ask the goddess for a blessing in the chapel"), _E, ""),
    ("G4_3_1", 4, ("Ilha Whakapanu", "Whakapanu Island"), ("Mate o tubarão e leve a barbatana para Kaimana", "Kill the shark and take the fin to Kaimana"), _E, ""),
    ("G4_4_1", 4, ("Olho de Hinekora", "Eye of Hinekora"), ("Passe nos testes e preste respeito a Navali", "Pass the tests and pay respects to Navali"), ("+5% de mana máxima", "+5% maximum mana"), ""),
    ("G4_4_2", 4, ("Salão dos Mortos", "Halls of the Dead"), ("Faça os três testes: cada um dá uma tatuagem", "Do the three tests: each gives a tattoo"), _E, ""),
    ("G4_4_3", 4, ("Provação dos Ancestrais", "Trial of the Ancestors"), ("Termine a provação e use a tatuagem", "Finish the trial and use the tattoo"), _P, "pontos"),
    ("G5_3_1", 5, ("As Cisternas", "The Cisterns"), ("Pegue o frasco misterioso e use", "Pick up the mysterious vial and use it"), ("+5% de vida máxima", "+5% maximum life"), ""),
    ("G5_6", 5, ("A Grande Arena", "The Grand Arena"), ("Vença a arena, pegue o livro e use", "Win the arena, take the book and use it"), _P, "pontos"),
    ("G5_8_2", 5, ("Cripta Infestada", "Blighted Crypt"), ("Pegue o crânio e use", "Pick up the skull and use it"), ("+40 de espírito", "+40 spirit"), ""),
    ("G5_4", 5, ("Antro dos Prazeres", "Den of Pleasure"), ("Mate o apresentador e leia o livro", "Kill the showman and read the book"), _P, "pontos"),
    ("G6_5", 6, ("Sonho de Oriana", "Oriana's Dream"), ("Vença o sonho e use a recompensa", "Beat the dream and use the reward"), _P, "pontos"),
    ("G6_6_2", 6, ("Nexus do Pesadelo", "Nexus of Nightmare"), ("Vença o chefe. Se faltarem pontos, fale com Doryani", "Beat the boss. If points are missing, talk to Doryani"), _P, "cidade"),
]
POR_ID = {b[0]: b for b in BONUS}


def bonus_dos_pontos(area):
    """O registro diz que chegaram pontos, não de qual missão: a área resolve. Na cidade, é a missão que se entrega lá."""
    b = POR_ID.get(area)
    if b and b[5]:
        return area
    if area.endswith("_town"):
        return next((b[0] for b in BONUS if b[5] == "cidade" and area == f"G{b[1]}_town"), None)
    return None


def pendentes(ato, feitos):
    """Do ato atual primeiro, depois o que ficou para trás."""
    p = [b for b in BONUS if b[1] <= ato and b[0] not in feitos]
    return sorted(p, key=lambda b: -b[1])


def folga(nivel):
    """Diferença de nível sem perder experiência. É a conta que os jogadores mediram; a GGG não publica."""
    return 3 + nivel // 16


def descompasso(nivel, area):
    """-1: área fraca demais, 1: forte demais, 0: boa."""
    return 0 if abs(nivel - area) <= folga(nivel) else (1 if area > nivel else -1)
