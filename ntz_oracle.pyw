import os
import sys

if "--motor" in sys.argv:                        # processo separado do cálculo de dano: sem janela
    from oracle.motor import servir
    try:                                         # na versão pronta não existe sys.stdin: vai direto nos canais 0 e 1
        servir(open(0, "rb", closefd=False), open(1, "wb", closefd=False))
    except Exception:                            # sem isto a versão pronta abriria uma caixa de erro por cima do jogo
        os._exit(1)
else:
    from oracle.app import main
    main()
