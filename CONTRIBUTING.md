# Contributing / Como contribuir

- Run the tests before a pull request: `python -X utf8 testes/teste_oracle.py`. Rode os testes antes de enviar.
- Standard library only, no packages. Só a biblioteca padrão do Python.
- Keep to GGG's policy: keys are sent only when the player presses a shortcut, one game action per press, no memory reading, one screen or clipboard read per key press. Siga a política da GGG.
- Never commit `dados/`: it holds your character. Nunca envie a pasta `dados/`.
- By contributing you agree to license your change under PolyForm Noncommercial 1.0.0. Ao contribuir, você licencia a mudança em PolyForm Noncommercial 1.0.0.

After a game patch: `ferramentas/gerar_dados.py` (texts and stats) and `ferramentas/gerar_builds.py` (passives and gems).
