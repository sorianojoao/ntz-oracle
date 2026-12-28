<p align="center"><img src="recursos/icone.png" width="96" alt=""></p>

# NTZ Oracle

**Ajudante gratuito para Path of Exile 2.** Ele diz se um item é melhor que o seu, quanto vale e o que fazer no seu nível, e cria um filtro de itens para a *sua* build.

[Read in English](README.md) · [**Baixar para Windows**](https://github.com/sorianojoao/ntz-oracle/releases/latest)

| Sua build, passo a passo | Este item é melhor? | Escolha a build em um clique |
|---|---|---|
| ![Agora](recursos/agora-pt.png) | ![Item](recursos/item-pt.png) | ![Builds](recursos/builds-pt.png) |

## O que ele faz

- **Conhece seu personagem sem você digitar.** Nome, nível, ato e passivas vêm do registro do jogo. Atributos, espírito e resistências são lidos da tela de personagem quando você aperta **F8**.
- **Avalia itens com uma tecla.** Passe o mouse no item, aperte **Ctrl+D** e uma janela ao lado do inventário diz se vale trocar, e por quê.
- **Mostra preços.** Moedas, runas, essências e únicos: média do poe.ninja e do poe2scout. Raros e joias: uma estimativa na hora, feita no seu computador, com a faixa em que os parecidos estão anunciados e o que mais pesa no preço.
- **Cria seu filtro de itens.** A cor é o valor, e roxo é a sua build. Equipamento de outras builds e únicos baratos ficam escondidos. Você escolhe entre leve, normal, forte, mapas (Very Strict) e uber (Uber Strict).
- **Avisa quando a troca derruba sua resistência.** Mostra de quanto para quanto, mesmo se o resto do item for melhor.
- **Pesquisa itens parecidos sem sair do jogo.** Um clique abre a página oficial de trade numa janela por cima do jogo, já com a pesquisa feita. O Oracle não lê nada dela.
- **Calcula quanto a troca muda no seu dano e na sua vida efetiva**, com o motor de cálculo do Path of Building.
- **Mostra a qualidade de cada atributo** e quantos prefixos e sufixos ainda cabem no item. Em armas de ataque, compara o dano por segundo.
- **Lembra os bônus permanentes da campanha** nos seis atos. Os pontos de passiva são marcados sozinhos pelo registro do jogo; os outros, com um clique.
- **Avisa quando a área não combina com o seu nível** e quando uma pedra-guia (mapa) é perigosa para o seu nível e as suas resistências.
- **Consulta preços pelo nome**, sem precisar do item na mão.
- **Ajuda a vender e a procurar.** Copia um preço para a nota de itens únicos e uma busca pronta para o vendedor ou o baú. Quem põe à venda é você.
- **Segue uma build.** Um clique nos guias do PoE Vault, ou exporte o arquivo `.build` de qualquer site: ele pega em Downloads.
- **Nível por nível.** Próxima passiva, gemas que você já pode usar e o que melhorar no equipamento.

Lê itens nos 9 idiomas do jogo. A janela está em português e inglês.

## Atalhos

Funcionam só com o jogo na frente, no mesmo estilo do Exiled Exchange 2. Se os dois estiverem abertos, quem abriu primeiro fica com a tecla.

| Tecla | O que faz |
|---|---|
| Ctrl+D | Analisa o item sob o mouse. Segure Ctrl para a janela não fechar |
| Ctrl+Alt+D | Analisa e deixa a janela fixa |
| Shift+Espaço | Abre e fecha o painel |
| F5 | Vai para o refúgio |
| F6 | Pergunta ao jogo quantos monstros faltam no mapa |
| F7 | Recarrega o filtro de itens |
| F8 | Lê seu personagem, com a tela **C** aberta |

## Como instalar

1. Baixe `NTZ-Oracle-…-windows.zip` na [última versão](https://github.com/sorianojoao/ntz-oracle/releases/latest).
2. Clique com o botão direito, **Extrair tudo**, e abra **NTZ Oracle.exe**. Não tem instalador e não precisa de Python.
3. Deixe o jogo em **janela sem bordas**.
4. No jogo, abra a tela de personagem (**C**) e aperte **F8**.
5. Escolha sua build no painel. A etiqueta **NTZ** na borda esquerda do jogo abre ele.
6. Em Opções > Jogo > Filtro de Itens, escolha **NTZ Oracle**. Quando o filtro mudar, aperte **F7** no jogo.
7. Opcional: clique em **Cadastrar peças** e dê Ctrl+D (ou Ctrl+C) em cada peça que você usa, para ele comparar.

O Windows pode mostrar "O Windows protegeu o computador", porque o programa não tem assinatura paga. Confira o arquivo antes (abaixo) e depois clique em *Mais informações > Executar assim mesmo*.

**Confira o que você baixou.** O zip é montado pelo GitHub a partir deste código, não à mão:

```
gh attestation verify NTZ-Oracle-v1.0.0-windows.zip --repo sorianojoao/ntz-oracle
```

Ou compare o SHA-256 com o arquivo `SHA256.txt` da versão.

## O que ele lê, e o que nunca faz

| Lê | Quando |
|---|---|
| Tela de personagem (uma foto, apagada em seguida) | Cada vez que você aperta F8 ou o botão |
| O texto do item que você copiou | Cada Ctrl+D ou Ctrl+C com o jogo na frente |
| `Client.txt`, o registro que o jogo grava | Enquanto está aberto |
| Arquivos `*.build` em Downloads | Quando chega um novo |

- Só aperta teclas quando **você** aperta um atalho, e faz uma ação por aperto: copiar o item sob o mouse ou mandar um comando no chat. Nada roda sozinho, e ele nunca clica nem joga por você.
- Nunca lê a memória nem muda arquivos do jogo.
- Os dados do seu personagem ficam no seu computador, em `%LOCALAPPDATA%\NTZ Oracle`.
- A internet é usada para preços (poe.ninja, poe2scout, StashSage), o filtro base (GitHub), o guia em que você clica (PoE Vault) e para ver se há versão nova (GitHub).

Foi feito para seguir a [política de ferramentas da GGG](https://www.pathofexile.com/developer/docs). A GGG não aprova nem recomenda ferramentas, então usar qualquer uma é escolha sua.

## Bom saber

- O dano vem do motor do [Path of Building (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2) e precisa de uma build em arquivo e das passivas marcadas. Ele supõe as gemas da build no maior nível que você já pode usar e soma todas elas: use a porcentagem para comparar, não como DPS exato. Sem isso, vale a nota, que é **estimativa**.
- Para rodar pelo código com o cálculo de dano: `python ferramentas/pegar_motor.py` (precisa do git, cerca de 40 MB).
- Preço é média, não garantia.
- A leitura da tela foi testada em 1080p. Em 1440p e 4K, só com imagens ampliadas. Em 720p, talvez você precise preencher as resistências.
- Para mudar um atalho, feche o programa e edite `"atalhos"`, por exemplo `{"item": "Ctrl+E", "refugio": "F6"}` (nomes: `item`, `item_fixo`, `painel`, `refugio`, `filtro`, `personagem`), em `%LOCALAPPDATA%\NTZ Oracle\personagem.json`.
- Para remover, apague a pasta do programa e `%LOCALAPPDATA%\NTZ Oracle`.

Problema ou ideia? [Abra uma issue](https://github.com/sorianojoao/ntz-oracle/issues).

## Rodar pelo código

Python 3.11 no Windows, sem pacotes extras: `python ntz_oracle.pyw`. Testes: `python -X utf8 testes/teste_oracle.py`. Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

Copyright © 2026 João Pedro de Carvalho Soriano. Licença [GPL-3.0](LICENSE): pode usar, estudar e mudar; quem distribuir precisa manter o crédito e publicar o código com a mesma licença.

Usa dados do [filtro do NeverSink](https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2), do [Exiled Exchange 2](https://github.com/Kvan7/Exiled-Exchange-2) e do [RePoE](https://github.com/repoe-fork/poe2) e calcula o dano com o [Path of Building (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2), e estima o preço dos raros com os modelos do [StashSage](https://github.com/rheinze08/StashSage), todos MIT, veja [licencas](licencas). A build de exemplo segue o [guia de Lollash e GhazzyTV](https://www.poe-vault.com/poe2/witch/infernalist/minion-leveling-build). Nomes e textos do jogo são da Grinding Gear Games.

Não oficial. Sem vínculo com a Grinding Gear Games. *This product isn't affiliated with or endorsed by Grinding Gear Games in any way.*
