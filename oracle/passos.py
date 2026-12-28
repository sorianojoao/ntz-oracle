"""O que fazer agora, conforme nível, ato e área."""
# Nível da gema -> nível do personagem e inteligência (Dreno de Essência e Franco-atirador pedem o mesmo). Fonte: poe2db.
GEMA = {3: (6, 14), 4: (10, 21), 5: (14, 28), 6: (18, 35), 7: (22, 41), 8: (26, 48), 9: (31, 57), 10: (36, 65), 11: (41, 74),
        12: (46, 82), 13: (52, 92), 14: (58, 103), 15: (64, 113), 16: (66, 116), 17: (72, 126), 18: (78, 137), 19: (84, 147),
        20: (90, 157)}


def gema_atual(nivel):
    return max((g for g, (n, _) in GEMA.items() if n <= nivel), default=0)


def proxima_gema(nivel):
    g = min((g for g, (n, _) in GEMA.items() if n > nivel), default=0)
    return (g, *GEMA[g]) if g else None


def agora(passos, nivel, ato, feitos):
    """Pendências do ato atual e as que ficaram para trás (o Ato 1 é só começo de build: não volta)."""
    return [p for p in passos if p["id"] not in feitos and p.get("nivel", 0) <= nivel
            and (p["ato"] == ato or (1 < p["ato"] < ato))]


def da_area(passos, area, feitos):
    return [p for p in passos if p["id"] not in feitos and any(area.startswith(a) for a in p.get("areas", []))]
