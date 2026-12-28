import ctypes
import json
import os
import re
import sys
import threading
import time
import tkinter as tk
import webbrowser

from . import avaliador as av
from . import atualizar, baixar, builds, campanha, filtro, guia, inicio, leitor, mapas, motor, passos, registro, tela, teclas, valor
from .mercado import Mercado
from .pastas import DADOS, RAIZ, REPO, VERSAO, idioma_do_windows
from .sobreposicao import Aviso, Botaozinho, Sobreposicao, area_jogo, jogo_na_frente

ARQ = DADOS / "personagem.json"
from .inicio import ABRIR, FECHAR
REPETIR = 5           # segundos para o segundo Ctrl+C contar como "estou usando"
AUTO = True           # atualiza preços e filtro ao abrir, se tiverem mais de 6 horas
PADRAO = {"ui": idioma_do_windows(), "opacidade": 0.88, "perfil": "ed_lacaios", "itens": {}, "orcamento": 7, "liga_manual": "", "atalhos": {}, "atualizar": True, "forca": filtro.NORMAL,
          "perso": {"nome": "", "nivel": 1, "str": 0, "dex": 0, "int": 0, "espirito": 0, "fogo": 0, "gelo": 0, "raio": 0, "caos": 0}}
DO_PERSONAGEM = ("perso", "itens", "pegas", "bonus", "ato", "feitos", "build", "por_build", "habilidades", "classe")     # muda junto com o personagem
RECARREGAR = "/reloaditemfilter"                 # comando de chat do próprio jogo
BG, CARD, FG, DIM = "#14110f", "#201b17", "#e8dcc8", "#94866f"
OURO, VERDE, VERM, AMAR = "#d4a84f", "#69c46d", "#e06a5a", "#e6b84c"
T = {
 "pt": {
  "b_trocar": "Build: {n}  ▾", "b_titulo": "ESCOLHA SUA BUILD", "b_suas": "SUAS BUILDS", "b_usar": "Seguir", "b_usando": "✓ seguindo",
  "b_novas": "CHEGOU EM DOWNLOADS", "b_sites": "PROCURAR NOS SITES", "b_camp": "Para subir de nível", "b_fim": "Para o fim do jogo",
  "b_como": "Clique e pronto: eu baixo a build, coloco no jogo e começo a seguir.", "b_prontas": "UM CLIQUE  ·  {c}",
  "b_fim_camp": "Este arquivo não separa por ato: as gemas são as do fim dele. Os suportes II e III vêm mais para frente; use a versão I por enquanto.",
  "b_comparar": "O que muda?", "c_titulo": "O QUE MUDA: {n}", "c_base_m": "Comparo com as passivas que você marcou.",
  "c_base_b": "Comparo com a build que sigo agora ({n}, até o ato {a}). Se você marcar suas passivas em Agora, fica exato.",
  "c_num": "{f} passivas continuam\n{s} saem (é o que você pagaria em ouro para desfazer)\n{e} entram", "c_saem": "GRANDES QUE SAEM", "c_entram": "GRANDES QUE ENTRAM",
  "c_gs": "GEMAS QUE SAEM", "c_ge": "GEMAS QUE ENTRAM", "c_igual": "Nada muda na árvore.", "c_voltar": "Voltar", "p_rumo": "Rumo a ★ {n} (em {q} pontos)",
  "b_chegou": "Build nova: {n}", "b_chegou_d": "Já estou seguindo. Para voltar: Build ▾ no painel.",
  "b_velhas": "SEM BUILD PRONTA PARA A 1.0", "b_velhas_d": "Só texto ou planejador de versão antiga. Abrem no navegador.",
  "b_baixando": "Baixando {n}...", "b_rede": "Não consegui baixar {n}.\nConfira a internet e tente de novo.\n\n{e}",
  "b_vazio": "O guia {n} não tem uma build pronta para esta versão do jogo. Escolha outro ou abra no site.", "b_abrir": "Abrir no site",
  "b_espera": "Abri {n} no navegador.\n\nNo site, exporte a build (Build File Export). Assim que o arquivo chegar em Downloads, eu começo a seguir sozinho.",
  "b_outros": "OUTROS SITES", "b_outros_d": "Abra o site, escolha a build e exporte o arquivo .build. Quando ele chegar em Downloads, eu começo a seguir sozinho.", "b_nossa": "build de exemplo, com passo a passo", "b_ato": "atos {a}", "b_erro": "Não consegui ler essa build.",
  "b_ok": "Agora sigo {n}.",
  "b_pass": "PASSIVAS  {f} de {n}", "b_peguei": "Peguei ✓", "b_ate": "Já tenho até aqui", "b_marcar": "Marcar as que já tenho",
  "b_marcar_d": "Clique na última passiva grande que você já tem nesta ordem. Eu marco ela e as anteriores.", "b_zero": "Não tenho nenhuma ainda",
  "b_todas": "Todas desta fase. Boa!", "b_asc": "ASCENDÊNCIA  {n}", "b_gemas": "GEMAS DESTA BUILD", "b_cedo": "precisa de gema nível {g} (seu nível {n})",
  "b_pegue": "Pegue: {n}", "b_sem_ordem": "Na ordem em que o guia gravou. O jogo também destaca elas na árvore (P > Build Planner).",
  "b_arma": "Arma de ataque: copie também a sua para eu comparar o dano.", "p_princ": "Você já pode usar gema nível {g} nas suas habilidades principais.",
  "p_nova2": "Gema nível {g} liberada para suas habilidades principais!",
  "p_onde": "NÍVEL {n}  ·  ATO {a}", "p_fazer": "FAÇA AGORA", "p_nada": "Tudo feito neste ato. Siga a campanha!", "p_feito": "Feito ✓",
  "p_gema": "GEMAS", "p_gema_pode": "Você já pode usar gema nível {g}. Suba Dreno de Essência e Franco-atirador.",
  "p_prox": "Nível {n}: libera gema nível {g} (pede {i} de inteligência).", "p_int_ok": "Você tem {t}. Pronto.",
  "p_int": "Você tem {t}: faltam {f} de inteligência.", "p_rot": "COMO ATACAR",
  "p_subiu": "NÍVEL {n}", "p_ponto": "+1 ponto de passiva para gastar", "p_nova": "Gema nível {g} liberada! Suba Dreno de Essência e Franco-atirador.",
  "p_auto": "Nível e área vêm do registro do jogo.", "p_sem": "Não achei o registro do jogo: preencha o nível em Personagem.",
  "g_culpa": "{n} ({s}) tira {v} de resistência. Trocar já melhora.", "de": "a", "e": " e ",
  "d_usar": "Equipou? Ctrl+C de novo salva como sua.", "desfazer": "Desfazer", "ja_uso": "Esta já é a peça que você usa em {slot}.",
  "sem_antiga": "Não havia peça salva neste lugar: confira os números em Personagem.",
  "k_titulo": "ATALHOS NO JOGO", "k_item": "analisar o item sob o mouse", "k_item_fixo": "analisar e deixar a janela fixa", "k_painel": "abrir e fechar este painel",
  "k_refugio": "ir para o refúgio", "k_restam": "quantos monstros faltam no mapa", "h_nivel": "Nível {n}", "h_ha": "há {x}", "meu": "VOCÊ JÁ USA ESTA PEÇA", "h_perguntando": "Contando...", "h_nada": "O jogo não respondeu", "h_dica": "{k}: quantos faltam", "k_filtro": "recarregar o filtro de itens", "k_personagem": "ler seu personagem (tela C aberta)", "k_espaco": "Espaço",
  "k_ocupado": "em uso por outro programa", "k_segura": "Segure Ctrl para manter aberta. {k} deixa fixa.", "k_solta": "Janela fixa: feche no X ou com {k}.",
  "a_mais": "Mais", "a_pass": "PRÓXIMA PASSIVA", "a_rumo": "Depois siga até ★ {n} (em {q} pontos)", "a_todas": "ver todas", "a_bonus": "BÔNUS PARA SEMPRE",
  "a_faltam": "faltam {n}", "a_gema": "Use gema nível {g} nas principais", "a_prox": "A de nível {g} libera no seu nível {n}.",
  "agora": "Agora", "guia": "Equipamento", "cad": "Cadastrar peças", "cad_fim": "Terminar cadastro", "orcamento": "Gastar até (Exalted)",
  "g_fraco": "PONTO FRACO", "g_res": "{e}: {v}%  (meta agora: {m}%)", "g_ok": "Resistências na meta para o seu nível.",
  "g_neg": "Abaixo de zero você toma dano a mais desse tipo.",
  "g_comece": "COMECE POR AQUI", "g_resto": "DEPOIS", "g_falta": "procure: ", "g_boa": "tem o principal", "g_sem": "não cadastrada",
  "g_ver": "Ver no trade", "g_nota": "Baseado no nível {n} e nos números de Personagem. Mudou algo no jogo? Atualize lá.",
  "g_cad": "Faltam {n} peças. Cadastre para eu avaliar o que você usa.", "res_de": "resistência a {e}", "ou": " ou ",
  "c_ini": "CADASTRO RÁPIDO\n\nNo jogo, abra o inventário (I), passe o mouse em cada peça que você está usando e aperte Ctrl+C.\nCada uma é salva sozinha, sem clicar em nada.",
  "c_salvo": "Salvo: {slot}", "c_faltam": "Faltam: ", "c_tudo": "Tudo cadastrado!", "c_fora": "Salvo: {slot}. A build pede outro tipo, mas comparo com ela.",
  "c_nid": "Não salvei: identifique o item primeiro.", "c_rep": "Este anel já está salvo. Copie o outro.",
  "espera": "Pronto! Volte para o jogo, passe o mouse em um item\ne aperte Ctrl+C.\n\nA resposta aparece ao lado do mouse.\nO botãozinho NTZ na esquerda do jogo abre este painel.", "carregando": "Carregando...",
  "troca": "TROCA! É melhor", "empate": "QUASE IGUAL", "manter": "FIQUE COM O SEU", "bloqueado": "AINDA NÃO DÁ PARA USAR",
  "sem_base": "CADASTRE O SEU PRIMEIRO", "nao_ident": "IDENTIFIQUE PRIMEIRO", "fora": "NÃO É DA SUA BUILD",
  "d_sem_base": "Copie o item que você usa em {slot}\ne clique em \"É o que eu uso\".",
  "d_nao_ident": "Os atributos ainda estão escondidos.", "d_fora": "Este tipo de arma não entra na build escolhida.",
  "ganha": "Ganha", "perde": "Perde", "tem": "O que ele tem", "falta": "Falta", "pontos": "{v:+.0f} pontos (estimativa)",
  "uso": "É o que eu uso", "uso1": "Uso no anel 1", "uso2": "Uso no anel 2", "perso": "Personagem", "sair": "Encerrar o NTZ Oracle", "i_com": "Abrir com o Windows: {x}", "i_sim": "sim", "i_nao": "não",
  "i_erro": "O Windows não deixou mudar essa opção.", "hab": "Habilidades", "filtro": "Atualizar filtro e preços", "baixando": "Baixando preços...",
  "f_ok": "Filtro atualizado!\nNo jogo: Opções > Jogo > Filtro de Itens.\nEscolha \"NTZ Oracle\" ou clique em recarregar.\n\nJá está escolhido? Digite no chat do jogo: /reloaditemfilter",
  "f_copiar": "Copiar o comando", "f_mudou": "Filtro atualizado", "f_mudou_d": "Para valer, aperte F7 no jogo (ou digite no chat: /reloaditemfilter)",
  "liga_manual": "Liga (vazio = atual)", "v_nova": "Versão {v} disponível: baixar", "v_pronta": "Versão {v} pronta: instalo quando o jogo fechar",
  "u_com": "Atualizar sozinho: {x}", "v_build": "Escolher minha build",
  "v_ola": "BEM-VINDO AO NTZ ORACLE", "v_texto": "Eu mostro se um item é melhor que o seu, quanto ele vale e o que fazer no seu nível, seguindo a build que você escolher.\n\nPara eu conhecer seu personagem, sem digitar nada:\n1.  no jogo, abra a tela de personagem (C)\n2.  aperte {k}\n\nO que eu leio:\n•  a tela de personagem, uma vez a cada {k}\n•  o item sob o mouse, quando você aperta Ctrl+D (ou Ctrl+C)\n•  o registro do jogo (Client.txt): nível, área e passivas\n•  arquivos .build que chegam em Downloads\n\nNada disso sai do seu computador. Eu não clico, não jogo por você e não mexo no jogo.",
  "q_titulo": "MELHOR, MAS DERRUBA RESISTÊNCIA", "q_linha": "Resistência a {e}: {a}% → {d}%", "q_nome": {"fogo": "fogo", "gelo": "gelo", "raio": "raio", "caos": "caos"},
  "v_nota": "Copiar preço: {p}", "v_nota_d": "Para vender: ponha na aba de venda e cole esse preço na nota do item. É um pouco abaixo da média, para sair mais rápido.",
  "v_cambio": "Para vender: use o câmbio de moedas do jogo.", "g_vend": "Copiar busca para o vendedor", "g_vend_d": "O botão abaixo copia uma busca pronta: cole no vendedor ou no baú e o que falta para você acende.", "copiado": "Copiado ✓",
  "forca": ["Filtro: leve", "Filtro: normal", "Filtro: forte", "Filtro: mapas", "Filtro: uber"],
  "forca_d": ["Leve: mostra também, apagados, os raros de outras builds e os únicos baratos.", "Normal: só o que é da build ou vende.", "Forte: some também o equipamento mágico e o ouro miúdo.", "Mapas: para depois da campanha. Usa o Very Strict do NeverSink e, dos raros da sua build, só mostra arma e armadura de nível de item 75 ou mais. Durante a campanha, fique no Forte.", "Uber: para mapas altos. Usa o Uber Strict do NeverSink. Dos raros da sua build, só arma e armadura de nível de item 80 ou mais e anel, amuleto e cinto de 75 ou mais. Nos mapas, somem também pilhas pequenas de moeda barata e pedras-guia abaixo do nível 14."],
  "a_titulo": "QUALIDADE DOS ATRIBUTOS  (1 é o melhor)", "a_p": "prefixo", "a_s": "sufixo", "a_vaga": "Cabe mais: {p} prefixo e {s} sufixo", "a_cheio": "Não cabe mais atributo",
  "a_dica": "Para ver a qualidade dos atributos, copie com Ctrl+Alt+C.", "d_dps": "Dano por segundo: {n:.0f}  (físico {f:.0f}, elemental {e:.0f})", "d_antes": "A sua arma: {a:.0f}  ({v:+.0f}%)",
  "camp": "Campanha", "c_bonus": "BÔNUS PERMANENTES", "c_ato": "ATO {a}  ·  {f} de {n}", "c_tenho": "Tenho ✓", "c_tirar": "desmarcar", "c_mais": "e mais {n}. Veja tudo em Campanha.",
  "c_auto": "Os de pontos de passiva eu marco sozinho pelo registro do jogo. Os outros o jogo não registra: marque com um clique.",
  "c_aqui": "Tem bônus permanente aqui: {g}", "x_forte": "Área nível {a}: forte demais para você", "x_fraca": "Área nível {a}: fraca demais para você",
  "x_d": "Você ganha menos experiência aqui. O bom no seu nível é de {i} a {f}.",
  "m_monstros": "Monstros nível {m}, você nível {n}", "m_falta": "Os monstros estão {n} níveis acima de você", "m_res": "Sua resistência a {e} está em {v}% (o ideal é {i}%)", "m_perigoso": "MAPA PERIGOSO", "m_cuidado": "CUIDADO NESTE MAPA", "m_tranquilo": "MAPA TRANQUILO", "m_ident": "Identifique para eu avaliar.", "m_nada": "Nada nele costuma matar.",
  "m_nota": "Olho o seu nível, as suas resistências e o que mais mata. É um aviso, não garantia.",
  "e_precos": "Preços", "e_busca": "Digite o nome:", "e_top": "O QUE MAIS VALE", "e_achei": "ACHEI {n}", "e_nada": "Nada com esse nome.", "e_sem": "Ainda não tenho os preços. Clique em Atualizar filtro e preços.",
  "e_cambio": "1 Divine = {d:.0f} Exalted   ·   1 Chaos = {c:.0f} Exalted", "l_ler": "Ler meu personagem ({k})", "l_lendo": "Lendo...", "l_ok": "{n}, nível {v}", "l_nums": "Fogo {fogo}%   Gelo {gelo}%   Raio {raio}%   Caos {caos}%\nForça {str}   Destreza {dex}   Inteligência {int}   Espírito {espirito}",
  "l_falta": "Não consegui ler: {c}. Confira em Personagem.", "l_nao": "Não achei a tela de personagem", "l_nao_d": "Abra ela no jogo (C) e aperte {k} de novo.",
  "l_sem": "O Windows está sem o leitor de texto. Preencha em Personagem.", "l_pecas": "Falta só o equipamento: abra o painel, Cadastrar peças, e dê Ctrl+C em cada uma.",
  "m_robo": "Se o site pedir para confirmar que você é humano, marque a caixinha. Depois ele lembra de você.",
  "r_parecidos": "Ver quanto pedem por parecidos",
  "p_vale": "Vale perto de {v}", "p_faixa": "Metade dos parecidos está anunciada entre {a} e {b}.", "p_contando": "Calculando o valor...",
  "p_pesa": "O que mais pesa no preço: {x}", "p_vende": "Não melhora a sua build, mas dá para vender.", "p_pouco": "Vale pouco: não compensa anunciar.",
  "p_fora": "{n} atributo(s) desta peça não entram na conta do valor.", "p_fonte": "Estimativa pelos anúncios até {d} (StashSage). O preço de venda pode ser outro.",
  "p_rede": "Sem internet para calcular o valor.", "p_liga": "Ainda não há cálculo de valor para esta liga.", "p_formato": "O cálculo de valor está fora do ar agora.",
  "p_magico": "Por enquanto só calculo o valor de itens raros.", "p_tipo": "Este tipo de peça ainda não tem cálculo de valor.",
  "m_contando": "Calculando o dano real...", "m_igual": "igual", "m_dano": "Dano da build: {v}", "m_vida": "Vida efetiva: {v}",
  "m_fora": "Parte deste item não entrou na conta.", "m_mudou": "A conta do dano mudou o veredito da estimativa.", "p_log": "Passivas marcadas pelo registro do jogo.",
  "f_erro": "Não consegui atualizar agora.\nO filtro anterior continua valendo.\n({e})",
  "cada": "Cada um", "total": "Total ({q})", "sem_preco": "Sem preço conhecido.", "pouco": "Pouca gente negocia: preço incerto.",
  "fonte": "{f}, {d}. Preço médio, não garantido.", "ajuda": "Melhora", "piora": "Piora", "remover": "✕",
  "n_outro": "A build pede {b}. Comparei com o que você usa hoje ({a}).", "n_contra": "CONTRA O SEU: {v}",
  "n_perde": "Você perde: {h}", "n_mas": "MELHOR, MAS PERDE UMA HABILIDADE",
  "n_lacaio": "Os lacaios do cetro não entram na conta de dano. Se você usa eles, fique com o seu.", "v_troca": "melhor", "v_empate": "quase igual", "v_manter": "pior",
  "d_hab": "Marque só as que você usa. A nota muda com elas.", "uma": "Marque pelo menos uma.", "salvo": "Salvo em {slot}!",
  "erro_base": "Este item não é um equipamento conhecido.", "semp": "Não avaliado nesta build", "esp": "Espírito ficaria em {v:.0f}",
  "bg": "Dá a habilidade da base", "bp": "Perde a habilidade da base", "comp": "Comparado com: {n}", "salvar": "Salvar",
  "aviso_attr": "Use os valores da tela de personagem (C), com os itens equipados.", "itens": "Itens cadastrados",
  "rodape": "This product isn't affiliated with or endorsed by Grinding Gear Games in any way.\nNão oficial. Sem vínculo com a Grinding Gear Games.", "erro_num": "Use só números.",
  "nivel": "Nível", "str": "Força", "dex": "Destreza", "int": "Inteligência", "espirito": "Espírito", "fogo": "Resist. fogo %",
  "gelo": "Resist. gelo %", "raio": "Resist. raio %", "caos": "Resist. caos %", "nada": "(vazio)", "nome": "Nome"},
 "en": {
  "b_trocar": "Build: {n}  ▾", "b_titulo": "CHOOSE YOUR BUILD", "b_suas": "YOUR BUILDS", "b_usar": "Follow", "b_usando": "✓ following",
  "b_novas": "NEW IN DOWNLOADS", "b_sites": "FIND ONE ON THE SITES", "b_camp": "For leveling", "b_fim": "For the endgame",
  "b_como": "One click: I download the build, put it in the game and start following it.", "b_prontas": "ONE CLICK  ·  {c}",
  "b_fim_camp": "This file is not split by act: these are its final gems. Level II and III supports come later; use version I for now.",
  "b_comparar": "What changes?", "c_titulo": "WHAT CHANGES: {n}", "c_base_m": "Compared with the passives you marked.",
  "c_base_b": "Compared with the build I follow now ({n}, up to act {a}). Mark your passives in Now to make it exact.",
  "c_num": "{f} passives stay\n{s} go away (what you would pay gold to undo)\n{e} come in", "c_saem": "BIG ONES YOU LOSE", "c_entram": "BIG ONES YOU GET",
  "c_gs": "GEMS YOU DROP", "c_ge": "GEMS YOU ADD", "c_igual": "Nothing changes on the tree.", "c_voltar": "Back", "p_rumo": "Heading to ★ {n} (in {q} points)",
  "b_chegou": "New build: {n}", "b_chegou_d": "I'm already following it. To go back: Build ▾ in the panel.",
  "b_velhas": "NO BUILD READY FOR 1.0", "b_velhas_d": "Text only, or a planner from an old version. They open in the browser.",
  "b_baixando": "Downloading {n}...", "b_rede": "I could not download {n}.\nCheck your connection and try again.\n\n{e}",
  "b_vazio": "The guide {n} has no build ready for this game version. Pick another one or open the site.", "b_abrir": "Open the site",
  "b_espera": "I opened {n} in your browser.\n\nOn the site, export the build (Build File Export). When the file lands in Downloads I start following it by myself.",
  "b_outros": "OTHER SITES", "b_outros_d": "Open the site, pick a build and export its .build file. When it lands in Downloads I start following it by myself.", "b_nossa": "sample build, step by step", "b_ato": "acts {a}", "b_erro": "I could not read that build.",
  "b_ok": "Now following {n}.",
  "b_pass": "PASSIVES  {f} of {n}", "b_peguei": "Got it ✓", "b_ate": "I have up to here", "b_marcar": "Mark the ones I have",
  "b_marcar_d": "Click the last big passive you already have in this order. I mark it and the ones before.", "b_zero": "I have none yet",
  "b_todas": "All done for this stage!", "b_asc": "ASCENDANCY  {n}", "b_gemas": "GEMS IN THIS BUILD", "b_cedo": "needs a level {g} gem (your level: {n})",
  "b_pegue": "Take: {n}", "b_sem_ordem": "In the order the guide saved. The game highlights them on the tree too (P > Build Planner).",
  "b_arma": "Attack weapon: copy yours too so I can compare the damage.", "p_princ": "You can use level {g} gems in your main skills.",
  "p_nova2": "Level {g} gems unlocked for your main skills!",
  "p_onde": "LEVEL {n}  ·  ACT {a}", "p_fazer": "DO THIS NOW", "p_nada": "All done for this act. Keep going!", "p_feito": "Done ✓",
  "p_gema": "GEMS", "p_gema_pode": "You can use level {g} gems. Upgrade Essence Drain and Skeletal Sniper.",
  "p_prox": "Level {n}: unlocks level {g} gems (needs {i} intelligence).", "p_int_ok": "You have {t}. Ready.",
  "p_int": "You have {t}: {f} intelligence missing.", "p_rot": "HOW TO ATTACK",
  "p_subiu": "LEVEL {n}", "p_ponto": "+1 passive point to spend", "p_nova": "Level {g} gems unlocked! Upgrade Essence Drain and Skeletal Sniper.",
  "p_auto": "Level and area come from the game's log.", "p_sem": "Game log not found: set your level in Character.",
  "g_culpa": "{n} ({s}) takes away {v} resistance. Replacing it already helps.", "de": "to", "e": " and ",
  "d_usar": "Equipped it? Ctrl+C again saves it as yours.", "desfazer": "Undo", "ja_uso": "This is already what you wear in {slot}.",
  "sem_antiga": "No piece was saved in this slot: check the numbers in Character.",
  "k_titulo": "IN-GAME SHORTCUTS", "k_item": "check the item under the mouse", "k_item_fixo": "check it and pin the window", "k_painel": "open and close this panel",
  "k_refugio": "go to your hideout", "k_restam": "how many monsters are left in the map", "h_nivel": "Level {n}", "h_ha": "{x} ago", "meu": "YOU ALREADY USE THIS", "h_perguntando": "Counting...", "h_nada": "The game did not answer", "h_dica": "{k}: how many are left", "k_filtro": "reload the item filter", "k_personagem": "read your character (C screen open)", "k_espaco": "Space",
  "k_ocupado": "used by another program", "k_segura": "Hold Ctrl to keep it open. {k} pins it.", "k_solta": "Pinned: close with X or {k}.",
  "a_mais": "More", "a_pass": "NEXT PASSIVE", "a_rumo": "Then head for ★ {n} (in {q} points)", "a_todas": "see all", "a_bonus": "PERMANENT BONUS",
  "a_faltam": "{n} left", "a_gema": "Use level {g} gems on your main skills", "a_prox": "Level {g} unlocks at your level {n}.",
  "agora": "Now", "guia": "Gear", "cad": "Add my gear", "cad_fim": "Finish adding", "orcamento": "Spend up to (Exalted)",
  "g_fraco": "WEAK SPOT", "g_res": "{e}: {v}%  (goal for now: {m}%)", "g_ok": "Resistances are on target for your level.",
  "g_neg": "Below zero you take extra damage of that type.",
  "g_comece": "START HERE", "g_resto": "THEN", "g_falta": "look for: ", "g_boa": "has the main stats", "g_sem": "not added",
  "g_ver": "Open trade", "g_nota": "Based on level {n} and the numbers in Character. Something changed in game? Update it there.",
  "g_cad": "{n} pieces missing. Add them so I can rate what you wear.", "res_de": "{e} resistance", "ou": " or ",
  "c_ini": "QUICK ADD\n\nIn game, open your inventory (I), hover each piece you are wearing and press Ctrl+C.\nEach one is saved by itself, no clicking.",
  "c_salvo": "Saved: {slot}", "c_faltam": "Missing: ", "c_tudo": "All gear added!", "c_fora": "Saved: {slot}. The build wants another type, but I compare with it.",
  "c_nid": "Not saved: identify the item first.", "c_rep": "This ring is already saved. Copy the other one.",
  "espera": "Ready! Go back to the game, hover an item\nand press Ctrl+C.\n\nThe answer shows up next to your mouse.\nThe small NTZ button on the left of the game opens this panel.", "carregando": "Loading...",
  "troca": "SWAP! It's better", "empate": "ABOUT THE SAME", "manter": "KEEP YOURS", "bloqueado": "CAN'T EQUIP YET",
  "sem_base": "ADD YOURS FIRST", "nao_ident": "IDENTIFY IT FIRST", "fora": "NOT FOR YOUR BUILD",
  "d_sem_base": "Copy the item you wear in {slot}\nand click \"I'm using this\".",
  "d_nao_ident": "Its stats are still hidden.", "d_fora": "This weapon type isn't used by the selected build.",
  "ganha": "Gains", "perde": "Loses", "tem": "What it has", "falta": "Missing", "pontos": "{v:+.0f} points (estimate)",
  "uso": "I'm using this", "uso1": "Using as ring 1", "uso2": "Using as ring 2", "perso": "Character", "sair": "Quit NTZ Oracle", "i_com": "Start with Windows: {x}", "i_sim": "yes", "i_nao": "no", "i_erro": "Windows did not allow this change.", "hab": "Skills", "filtro": "Update filter and prices", "baixando": "Downloading prices...",
  "f_ok": "Filter updated!\nIn game: Options > Game > Item Filter.\nPick \"NTZ Oracle\" or hit reload.\n\nAlready picked? Type in the game chat: /reloaditemfilter",
  "f_copiar": "Copy the command", "f_mudou": "Filter updated", "f_mudou_d": "To apply it, press F7 in game (or type in chat: /reloaditemfilter)",
  "liga_manual": "League (empty = current)", "v_nova": "Version {v} is out: download", "v_pronta": "Version {v} is ready: installs when the game closes",
  "u_com": "Update by itself: {x}", "v_build": "Choose my build",
  "v_ola": "WELCOME TO NTZ ORACLE", "v_texto": "I tell you if an item is better than yours, what it sells for and what to do at your level, following the build you choose.\n\nTo let me know your character, without typing:\n1.  in game, open the character screen (C)\n2.  press {k}\n\nWhat I read:\n•  the character screen, once per {k} press\n•  the item under your mouse, when you press Ctrl+D (or Ctrl+C)\n•  the game log (Client.txt): level, area and passives\n•  .build files that land in Downloads\n\nNone of it leaves your computer. I don't click, play for you or touch the game.",
  "q_titulo": "BETTER, BUT COSTS RESISTANCE", "q_linha": "{e} resistance: {a}% → {d}%", "q_nome": {"fogo": "Fire", "gelo": "Cold", "raio": "Lightning", "caos": "Chaos"},
  "v_nota": "Copy price: {p}", "v_nota_d": "To sell: put it in a for-sale tab and paste this price in the item's note. It is a bit under the average, to sell faster.",
  "v_cambio": "To sell: use the in-game currency exchange.", "g_vend": "Copy vendor search", "g_vend_d": "The button below copies a ready search: paste it at a vendor or in your stash to light up what you are missing.", "copiado": "Copied ✓",
  "forca": ["Filter: light", "Filter: normal", "Filter: strict", "Filter: maps", "Filter: uber"],
  "forca_d": ["Light: also shows, dimmed, rares for other builds and cheap uniques.", "Normal: only what fits the build or sells.", "Strict: magic gear and small gold are hidden too.", "Maps: for after the campaign. Uses NeverSink's Very Strict and, from rares for your build, only shows weapons and armour of item level 75 or more. During the campaign, stay on Strict.", "Uber: for high maps. Uses NeverSink's Uber Strict. From rares for your build, only weapons and armour of item level 80 or more, and rings, amulets and belts of 75 or more. In maps, small stacks of cheap currency and waystones below tier 14 are hidden too."],
  "a_titulo": "MODIFIER TIERS  (1 is the best)", "a_p": "prefix", "a_s": "suffix", "a_vaga": "Room for: {p} prefix and {s} suffix", "a_cheio": "No room for more modifiers",
  "a_dica": "To see modifier tiers, copy with Ctrl+Alt+C.", "d_dps": "Damage per second: {n:.0f}  (physical {f:.0f}, elemental {e:.0f})", "d_antes": "Your weapon: {a:.0f}  ({v:+.0f}%)",
  "camp": "Campaign", "c_bonus": "PERMANENT BONUSES", "c_ato": "ACT {a}  ·  {f} of {n}", "c_tenho": "Got it ✓", "c_tirar": "untick", "c_mais": "and {n} more. See them all in Campaign.",
  "c_auto": "Passive points are ticked for you from the game's log. The game does not log the others: tick them with one click.",
  "c_aqui": "Permanent bonus here: {g}", "x_forte": "Level {a} area: too strong for you", "x_fraca": "Level {a} area: too weak for you",
  "x_d": "You gain less experience here. At your level, {i} to {f} is best.",
  "m_monstros": "Monsters level {m}, you level {n}", "m_falta": "Monsters are {n} levels above you", "m_res": "Your {e} resistance is {v}% (aim for {i}%)", "m_perigoso": "DANGEROUS MAP", "m_cuidado": "BE CAREFUL WITH THIS MAP", "m_tranquilo": "SAFE MAP", "m_ident": "Identify it so I can rate it.", "m_nada": "Nothing in it usually kills.",
  "m_nota": "I look at your level, your resistances and what kills most. It is a warning, not a guarantee.",
  "e_precos": "Prices", "e_busca": "Type a name:", "e_top": "MOST VALUABLE", "e_achei": "FOUND {n}", "e_nada": "Nothing with that name.", "e_sem": "I don't have prices yet. Click Update filter and prices.",
  "e_cambio": "1 Divine = {d:.0f} Exalted   ·   1 Chaos = {c:.0f} Exalted", "l_ler": "Read my character ({k})", "l_lendo": "Reading...", "l_ok": "{n}, level {v}", "l_nums": "Fire {fogo}%   Cold {gelo}%   Lightning {raio}%   Chaos {caos}%\nStrength {str}   Dexterity {dex}   Intelligence {int}   Spirit {espirito}",
  "l_falta": "Could not read: {c}. Check it in Character.", "l_nao": "Character screen not found", "l_nao_d": "Open it in game (C) and press {k} again.",
  "l_sem": "Windows has no text reader installed. Fill it in Character.", "l_pecas": "Only gear is left: open the panel, Add my gear, and press Ctrl+C on each piece.",
  "m_robo": "If the site asks you to confirm you are human, tick the box. It will remember you.",
  "r_parecidos": "See prices of similar items",
  "p_vale": "Worth about {v}", "p_faixa": "Half of similar items are listed between {a} and {b}.", "p_contando": "Working out the price...",
  "p_pesa": "What drives the price: {x}", "p_vende": "It doesn't improve your build, but it can sell.", "p_pouco": "Low value: not worth listing.",
  "p_fora": "{n} modifier(s) on this item are not part of the estimate.", "p_fonte": "Estimate from listings up to {d} (StashSage). The final price may differ.",
  "p_rede": "No internet to work out the price.", "p_liga": "No price estimates for this league yet.", "p_formato": "Price estimates are unavailable right now.",
  "p_magico": "For now I only price rare items.", "p_tipo": "This item type has no price estimate yet.",
  "m_contando": "Working out real damage...", "m_igual": "same", "m_dano": "Build damage: {v}", "m_vida": "Effective life: {v}",
  "m_fora": "Part of this item is not in the calculation.", "m_mudou": "The damage calculation overruled the estimate.", "p_log": "Passives marked from the game's log.",
  "f_erro": "Could not update right now.\nThe previous filter still works.\n({e})",
  "cada": "Each", "total": "Total ({q})", "sem_preco": "No known price.", "pouco": "Rarely traded: uncertain price.",
  "fonte": "{f}, {d}. Average price, not guaranteed.", "ajuda": "Improves", "piora": "Weakens", "remover": "✕",
  "n_outro": "The build wants: {b}. Compared with what you use now ({a}).", "n_contra": "AGAINST YOURS: {v}",
  "n_perde": "You lose: {h}", "n_mas": "BETTER, BUT YOU LOSE A SKILL",
  "n_lacaio": "The sceptre's minions are not part of the damage result. If you use them, keep yours.", "v_troca": "better", "v_empate": "about the same", "v_manter": "worse",
  "d_hab": "Tick only the ones you use. The score depends on them.", "uma": "Tick at least one.", "salvo": "Saved to {slot}!",
  "erro_base": "This isn't a known piece of equipment.", "semp": "Not rated for this build", "esp": "Spirit would be {v:.0f}",
  "bg": "Grants the base's skill", "bp": "Loses the base's skill", "comp": "Compared with: {n}", "salvar": "Save",
  "aviso_attr": "Use the values on the character screen (C), with your gear on.", "itens": "Saved items",
  "rodape": "This product isn't affiliated with or endorsed by Grinding Gear Games in any way.", "erro_num": "Numbers only.",
  "nivel": "Level", "str": "Strength", "dex": "Dexterity", "int": "Intelligence", "espirito": "Spirit", "fogo": "Fire res %",
  "gelo": "Cold res %", "raio": "Lightning res %", "caos": "Chaos res %", "nada": "(empty)", "nome": "Name"}}
SL = {"pt": dict(zip(av.SLOTS, ["mão principal", "mão secundária", "elmo", "peitoral", "luvas", "botas", "cinto", "amuleto",
                               "anel 1", "anel 2"])),
      "en": dict(zip(av.SLOTS, ["main hand", "off hand", "helmet", "body armour", "gloves", "boots", "belt", "amulet",
                               "ring 1", "ring 2"]))}
TIPO = {"pt": {"Wand": "Varinha", "Staff": "Cajado", "Warstaff": "Bastão", "Sceptre": "Cetro", "Focus": "Foco", "Shield": "Escudo", "Buckler": "Broquel",
               "Quiver": "Aljava", "Bow": "Arco", "Crossbow": "Besta", "Spear": "Lança"}, "en": {"Warstaff": "Quarterstaff"}}
COR = {"troca": VERDE, "empate": AMAR, "manter": VERM, "bloqueado": AMAR, "sem_base": OURO, "nao_ident": AMAR, "fora": DIM}

ELEM = {"pt": {"fogo": "fogo", "gelo": "gelo", "raio": "raio"}, "en": {"fogo": "fire", "gelo": "cold", "raio": "lightning"}}
CURTO = {"pt": {guia.VIDA: "vida", guia.MOV: "velocidade de movimento", guia.ESP: "espírito", guia.CAOS: "nível de magias de caos",
                guia.LAC: "nível de lacaios", guia.DANO_M: "dano mágico", guia.DANO_C: "dano de caos", guia.ALIADOS: "dano de aliados"},
         "en": {guia.VIDA: "life", guia.MOV: "movement speed", guia.ESP: "spirit", guia.CAOS: "chaos spell levels",
                guia.LAC: "minion levels", guia.DANO_M: "spell damage", guia.DANO_C: "chaos damage", guia.ALIADOS: "ally damage"}}


CLASSE = {"pt": {"Witch": "Bruxa", "Sorceress": "Feiticeira", "Warrior": "Guerreiro", "Ranger": "Patrulheira", "Huntress": "Caçadora",
                 "Monk": "Monge", "Mercenary": "Mercenário", "Druid": "Druida", "Duelist": "Duelista", "Shadow": "Sombra"}, "en": {}}


def fmt(ref, v, ui):
    """Escreve o atributo com o valor, usando o texto oficial do jogo no idioma da janela."""
    n = f"{abs(v):.1f}".rstrip("0").rstrip(".")
    t = leitor.rotulo(ref, ui)
    # Textos com número na frente ganham sinal; nos demais só o número entra.
    if t.count("#") != 1:
        return f"{'-' if v < 0 else '+'}{n}  {t}"
    if t.lstrip("+").startswith("#"):
        return ("-" if v < 0 else "+") + t.lstrip("+").replace("#", n, 1)
    return ("− " if v < 0 else "+ ") + t.replace("#", n, 1)


def fmt_preco(ex, precos):
    """Mostra na moeda mais natural: Divine, Chaos ou Exalted."""
    if ex >= precos["divino"]:
        return f"{ex / precos['divino']:.1f} Divine"
    if ex >= precos["caos"] * 3:
        return f"{ex / precos['caos']:.1f} Chaos  ({ex:.0f} Exalted)"
    return f"{ex:.2f} Exalted" if ex < 10 else f"{ex:.0f} Exalted"


def fmt_faixa(de, ate, precos):
    """(de, até) na mesma moeda, sem casas que a estimativa não garante."""
    un, nome = next((u, n) for u, n in ((precos["divino"], "Divine"), (precos["caos"], "Chaos"), (1, "Exalted")) if ate >= u * 3 or u == 1)
    f = lambda v: f"{v:.1f}" if v < 10 and un > 1 else f"{max(1, v):.0f}"
    return f(de / un), f"{f(ate / un)} {nome}"


class App:
    def __init__(self, raiz):
        self.r = raiz
        self.est = self.ler_estado()
        self.carregar_build()
        self.item, self.seq, self.pronto, self.sobre = None, None, False, False
        self.recado, self._tela = "", ""
        raiz.title("NTZ Oracle")
        raiz.withdraw()
        raiz.configure(bg=BG, highlightbackground=OURO, highlightthickness=1)
        raiz.overrideredirect(True)
        raiz.attributes("-topmost", True)
        op = max(0.4, min(1.0, float(self.est["opacidade"])))
        raiz.attributes("-alpha", op)
        self.sob = Sobreposicao(raiz, BG, OURO, max(op, 0.96))      # cobre o texto do item: mais transparente, os dois se misturam
        self.sob.txt.configure(fg=FG)
        self.sob.cabecalho("NTZ ORACLE", OURO, DIM, CARD)
        self.sob.segura = lambda: teclas.segurando(teclas.CTRL)
        self.aviso = Aviso(raiz, BG, OURO, op)
        self.mercado = Mercado()
        self.motor, self.reais, self.fim_real, self.pedindo = motor.Motor(), {}, None, None
        self.valores, self.fim_valor, self.pedindo_valor, self.joia = {}, None, None, None
        raiz.bind("<Destroy>", lambda e: e.widget is raiz and self.motor.fechar(), add="+")
        raiz.bind("<Destroy>", lambda e: e.widget is raiz and self.mercado.fechar(), add="+")
        self.log, self.avisados, self.nivel_area = None, set(), 0
        self.crono, self.restam, self.pediu_restam, self.contou = registro.Cronometro(), "", 0.0, 0.0
        self.pilula = Botaozinho(raiz, BG, OURO, self.alternar)
        self.fixar, self.seq_pedido = False, None
        self.aberto, self.jogo_visto, self.vivo = False, False, True
        self.volta = False                       # o jogo fechou e o jogador quer o programa pronto para a próxima vez
        self.baixando, self.fim_filtro, self.refiltrar, self.trocou_sozinho = False, None, False, False
        self.guia_b, self.fim_guia = None, None
        self.copia = ("", 0.0)                   # último item copiado e quando: repetir = "estou usando"
        self.antes, self.versao_nova, self.fim_versao, self.versao_pronta = None, "", "", False
        self.teclado = {**teclas.PADRAO, **{k: v for k, v in (self.est.get("atalhos") or {}).items() if k in teclas.PADRAO and teclas.ler(v)}}
        self.atalhos = teclas.Atalhos(self.teclado, jogo_na_frente)
        self.pediu_item = 0.0                    # quando o atalho de item foi apertado: não vale como "copiei de novo, estou usando"
        self.lendo, self.fim_leitura, self.escaneando, self.fim_historico, self.reler, self.nomes = False, None, False, None, False, []
        self.cadastro = None                     # peças salvas no cadastro rápido; None = desligado
        raiz.bind("<Destroy>", lambda e: setattr(self, "vivo", self.vivo and e.widget is not raiz))
        self.montar()
        self.mostrar_texto(self.t["carregando"])
        threading.Thread(target=self.carregar, daemon=True).start()
        ABRIR.unlink(missing_ok=True)
        if not area_jogo() or not self.conhece():     # sem o jogo aberto ou na primeira vez, mostra o painel
            self.abrir_painel()
        self.seguir_registro()
        self.vistos, self.chegando = self.em_downloads(), {}
        self.olhar_downloads()
        self.acompanhar_jogo()
        self.vigiar()
        self.ouvir_atalhos()
        self.renovar_precos()
        if AUTO:
            threading.Thread(target=self.ver_versao, daemon=True).start()

    t = property(lambda s: T[s.est["ui"]])

    def ler_estado(self):
        est = json.loads(json.dumps(PADRAO))
        if ARQ.exists():
            try:
                lido = json.loads(ARQ.read_text(encoding="utf8"))
                est["perso"].update(lido.pop("perso", {}))
                est.update(lido)
            except (ValueError, OSError):
                ARQ.replace(ARQ.with_suffix(".quebrado.json"))
        return est

    def ver_versao(self):
        """Pergunta ao GitHub qual é a última versão. No programa instalado, já baixa e confere; instalar é só com o jogo fechado."""
        try:
            novo = json.loads(filtro.baixar(f"https://api.github.com/repos/{REPO}/releases/latest"))
            v = novo["tag_name"].lstrip("v")
            num = lambda x: [int(n) for n in x.split(".")]
            if num(v) > num(VERSAO):
                try:
                    self.versao_pronta = atualizar.baixar(novo) == v
                except OSError:
                    self.versao_pronta = False
                self.fim_versao = v
        except (OSError, ValueError, KeyError, AttributeError):
            pass

    def gravar(self):
        ARQ.parent.mkdir(parents=True, exist_ok=True)
        tmp = ARQ.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.est, ensure_ascii=False, indent=1), encoding="utf8")
        tmp.replace(ARQ)

    def carregar(self):
        for lg in leitor.IDIOMAS:
            leitor.carregar(lg)
        self.pronto = True

    def botao(self, pai, texto, cmd, cor=CARD, fg=FG):
        return tk.Button(pai, text=texto, command=cmd, bg=cor, fg=fg, activebackground=OURO, activeforeground=BG,
                         relief="flat", bd=0, padx=10, pady=5, font=("Segoe UI", 9, "bold"), cursor="hand2")

    def montar(self):
        for w in self.r.winfo_children():
            if w not in (self.sob.j, self.pilula.j, self.aviso.j):
                w.destroy()
        topo = tk.Frame(self.r, bg=BG)
        topo.pack(fill="x", padx=12, pady=(10, 6))
        titulo = tk.Label(topo, text="NTZ ORACLE", bg=BG, fg=OURO, font=("Georgia", 12, "bold"), cursor="fleur")
        titulo.pack(side="left")
        titulo.bind("<Button-1>", lambda e: setattr(self, "pega", (e.x_root - self.r.winfo_x(), e.y_root - self.r.winfo_y())))
        titulo.bind("<B1-Motion>", lambda e: self.r.geometry(f"+{e.x_root - self.pega[0]}+{e.y_root - self.pega[1]}"))
        self.botao(topo, "✕", self.fechar_painel, BG, DIM).pack(side="right")
        barra = tk.Frame(self.r, bg=BG)
        barra.pack(fill="x", padx=12)
        self.abas = {}
        for nome, cmd in (("agora", self.mostrar_agora), ("guia", self.mostrar_guia), ("campanha", self.mostrar_campanha),
                          ("precos", self.mostrar_precos), ("mais", self.mostrar_mais)):
            b = self.botao(barra, self.t[{"campanha": "camp", "precos": "e_precos", "mais": "a_mais"}.get(nome, nome)], cmd, BG, DIM)
            b.configure(padx=4)
            b.pack(side="left", expand=True, fill="x")
            self.abas[nome] = b
        self.pintar_abas()
        tk.Label(self.r, text=self.t["rodape"].split("\n")[0], bg=BG, fg=DIM, font=("Segoe UI", 7)).pack(side="bottom", pady=4)
        if self.versao_nova:
            self.botao(self.r, self.t["v_pronta" if self.versao_pronta else "v_nova"].format(v=self.versao_nova), self.pegar_versao,
                       BG, VERDE).pack(side="bottom")
        self.acoes = tk.Frame(self.r, bg=BG)
        self.acoes.pack(side="bottom", fill="x", padx=12, pady=4)
        self.txt = tk.Text(self.r, bg=CARD, fg=FG, bd=0, padx=14, pady=12, wrap="word", font=("Segoe UI", 10),
                           cursor="arrow", highlightthickness=0, spacing1=2)
        self.txt.pack(fill="both", expand=True, padx=12, pady=8)
        for w in (self.txt, self.sob.txt):
            self.estilos(w)

    @property
    def tela(self):
        return self._tela

    @tela.setter
    def tela(self, nome):
        self._tela = nome
        self.pintar_abas()

    def pintar_abas(self):
        """A aba aberta fica dourada; telas de dentro (gemas, passivas) contam como a aba de onde vieram."""
        atual = {"passivas": "agora", "gemas": "agora", "marcar": "agora", "forca": "mais", "builds": "mais"}.get(self._tela, self._tela)
        for nome, b in getattr(self, "abas", {}).items():
            if b.winfo_exists():
                b.configure(bg=OURO if nome == atual else BG, fg=BG if nome == atual else DIM)

    def cartao(self, w, rotulo, titulo, detalhe="", feito=None, ver=None, cor=OURO):
        """Uma coisa só, fácil de bater o olho. feito e ver: (texto, ação)."""
        q = tk.Frame(w, bg=BG, highlightbackground="#3a3128", highlightthickness=1)
        tk.Frame(q, bg=cor, width=3).pack(side="left", fill="y")
        c = tk.Frame(q, bg=BG)
        c.pack(side="left", fill="both", expand=True, padx=10, pady=8)
        alto = tk.Frame(c, bg=BG)
        alto.pack(fill="x")
        tk.Label(alto, text=rotulo, bg=BG, fg=DIM, font=("Segoe UI", 8, "bold")).pack(side="left")
        if ver:
            b = self.botao(alto, ver[0] + " ›", ver[1], BG, DIM)
            b.configure(padx=2, pady=0, font=("Segoe UI", 8))
            b.pack(side="right")
        tk.Label(c, text=titulo, bg=BG, fg=FG, font=("Segoe UI", 12, "bold"), wraplength=340, justify="left", anchor="w").pack(fill="x", pady=(2, 0))
        if detalhe:
            tk.Label(c, text=detalhe, bg=BG, fg=DIM, font=("Segoe UI", 9), wraplength=340, justify="left", anchor="w").pack(fill="x")
        if feito:
            self.botao(c, feito[0], feito[1], CARD, VERDE).pack(anchor="w", pady=(6, 0))
        w.insert("end", "\n")
        w.window_create("end", window=q, pady=4, stretch=True)
        q.update_idletasks()
        q.configure(width=374, height=q.winfo_reqheight())
        q.pack_propagate(False)
        roda = lambda e: w.yview_scroll(-e.delta // 120 * 2, "units")
        for x in (q, c, alto, *c.winfo_children(), *alto.winfo_children()):
            x.bind("<MouseWheel>", roda)

    def mostrar_mais(self):
        """O que se usa de vez em quando mora aqui, para não disputar espaço com o jogo."""
        t = self.t
        w, par = self.abrir_tela("mais", t["a_mais"].upper()), False
        for texto, cmd, cor in ((t["b_trocar"].format(n=self.perfil["nome"][self.est["ui"]][:40]).replace("  ▾", ""), self.mostrar_builds, OURO),
                                (t["cad"], self.alternar_cadastro, FG), (t["perso"], self.janela_perso, FG), (t["hab"], self.janela_hab, FG),
                                (t["filtro"], self.atualizar_filtro, FG), (t["forca"][self.est["forca"]], self.trocar_forca, FG),
                                ("English" if self.est["ui"] == "pt" else "Português", self.trocar_ui, FG),
                                (t["i_com"].format(x=t["i_sim" if inicio.ligado() else "i_nao"]), self.trocar_inicio, FG),
                                *([(t["u_com"].format(x=t["i_sim" if self.est["atualizar"] else "i_nao"]), self.trocar_atualizar, FG)] if atualizar.pasta_instalada() else []),
                                (t["sair"], self.r.destroy, DIM)):
            largo = cmd in (self.mostrar_builds, self.r.destroy)
            q = tk.Frame(w, bg=CARD, width=374 if largo else 181, height=34)
            q.pack_propagate(False)
            b = self.botao(q, texto, cmd, BG, cor)
            b.configure(anchor="w", font=("Segoe UI", 10))
            b.pack(fill="both", expand=True)
            if largo or not par:
                w.insert("end", "\n")
            w.window_create("end", window=q, pady=2, padx=0 if largo or not par else 4)
            par = not largo and not par
        w.insert("end", "\n\n" + t["k_titulo"], "sec")
        for nome, tecla in self.teclado.items():
            w.insert("end", f"\n{tecla.replace('Space', t['k_espaco'])}   ", "peca")
            w.insert("end", t["k_" + nome], "dim")
            if nome in self.atalhos.ocupados:
                w.insert("end", "   " + t["k_ocupado"], "menos")
        w.configure(state="disabled")

    def pegar_versao(self):
        if not self.versao_pronta:
            webbrowser.open(f"https://github.com/{REPO}/releases/latest")
        elif not area_jogo() and atualizar.aplicar("normal"):
            self.r.destroy()

    def trocar_atualizar(self):
        self.est["atualizar"] = not self.est["atualizar"]
        self.gravar()
        self.mostrar_mais()

    def trocar_inicio(self):
        try:
            inicio.ligar(not inicio.ligado())
        except OSError:
            self.mostrar_texto(self.t["i_erro"])
            return
        self.mostrar_mais()

    def mostrar_passivas(self):
        w = self.abrir_tela("passivas", self.t["a_pass"])
        self.linhas_passivas(w)
        w.configure(state="disabled")

    def mostrar_gemas(self):
        w = self.abrir_tela("gemas", self.t["p_gema"])
        self.linhas_gemas(w)
        w.configure(state="disabled")

    def estilos(self, w):
        for nome, cor, f in (("nome", OURO, ("Georgia", 12, "bold")), ("dim", DIM, ("Segoe UI", 9)),
                             ("mais", VERDE, None), ("real_mais", VERDE, ("Segoe UI", 12, "bold")), ("valor", OURO, ("Segoe UI", 14, "bold")), ("real_menos", VERM, ("Segoe UI", 12, "bold")), ("perigo", VERM, ("Segoe UI", 11, "bold")), ("menos", VERM, None), ("aviso", AMAR, ("Segoe UI", 10, "bold")),
                             ("sec", FG, ("Segoe UI", 10, "bold")), ("peca", OURO, ("Segoe UI", 10, "bold"))):
            w.tag_configure(nome, foreground=cor, **({"font": f} if f else {}))

    def escrever(self, partes, w=None):
        w = w or self.txt
        w.configure(state="normal")
        w.delete("1.0", "end")
        for i, (texto, tag) in enumerate(partes):
            w.insert("end", ("\n" if i else "") + texto, tag)
        w.configure(state="disabled")

    def mostrar_texto(self, texto):
        self.escrever([(texto, "dim")])
        for w in self.acoes.winfo_children():
            w.destroy()

    def trocar_ui(self):
        self.sobre = False
        self.est["ui"] = "en" if self.est["ui"] == "pt" else "pt"
        self.gravar()
        self.montar()
        self.mostrar_item() if self.item else self.inicio()

    # --- painel dentro do jogo (o programa não tem janela comum)
    def alternar(self):
        self.fechar_painel() if self.aberto else self.abrir_painel()

    def abrir_painel(self):
        e, t, d, b = area_jogo() or (0, 0, self.r.winfo_screenwidth(), self.r.winfo_screenheight())
        self.r.geometry(f"430x600+{e + 60}+{max(t, t + (b - t - 600) // 2)}")
        self.aberto = True
        self.r.deiconify()
        self.r.lift()

    def abrir_site(self, url):
        """A página oficial, já pesquisada, por cima do jogo."""
        self.sob.esconder()
        if self.aberto and area_jogo():
            self.fechar_painel()
        if not self.est.get("viu_trade") and area_jogo():
            self.est["viu_trade"] = True
            self.gravar()
            self.aviso.mostrar([(self.t["m_robo"], OURO, ("Segoe UI", 11, "bold"))])
        self.mercado.abrir(url)              # depois do aviso, que só aparece com o jogo na frente

    def fechar_painel(self):
        self.aberto = False
        if getattr(self, "dlg", None) and self.dlg.winfo_exists():
            self.dlg.destroy()
        self.r.withdraw()

    def acompanhar_jogo(self):
        self.mercado.acompanhar()
        area = area_jogo()
        if area:
            self.jogo_visto = True
        elif self.jogo_visto:                    # o jogo fechou: fecha junto
            liga = inicio.ligado()
            self.volta = not atualizar.aplicar("quieto" if liga else "") and liga      # se atualizou, quem reabre é o instalador
            self.r.destroy()
            return
        if FECHAR.exists():                      # o instalador vai trocar os arquivos
            FECHAR.unlink(missing_ok=True)
            self.r.destroy()
            return
        if ABRIR.exists():                       # abriram o programa de novo
            ABRIR.unlink(missing_ok=True)
            self.abrir_painel()
        if self.fim_filtro:
            chave, erro, avisar, mudou = self.fim_filtro
            self.fim_filtro, self.baixando = None, False
            if avisar:
                self.mostrar_texto(self.t[chave].format(e=erro))
                if chave == "f_ok":
                    self.botao(self.acoes, self.t["f_copiar"], self.copiar_comando).pack(fill="x")
            if mudou and area and self.trocou_sozinho:     # no resto dos casos o painel já diz; por cima do jogo só atrapalha
                self.trocou_sozinho = False
                self.aviso.mostrar([(self.t["f_mudou"], OURO, ("Georgia", 14, "bold")), (self.t["f_mudou_d"], FG, ("Segoe UI", 11))], 5)
            if self.refiltrar:                   # trocaram de build no meio do download
                self.refiltrar = False
                self.atualizar_filtro(avisar=False)
        if self.fim_guia:
            self.receber_guia()
        if self.fim_leitura:
            self.receber_personagem()
        if self.fim_historico:
            self.receber_historico()
        if self.fim_versao:
            self.versao_nova, self.fim_versao = self.fim_versao, ""
            self.montar()
            self.inicio()
        self.pilula.atualizar(area, jogo_na_frente())
        if not self.acoes.winfo_children():      # sem botões, o Tk deixaria um vão no lugar deles
            self.acoes.configure(height=1)
        self.r.after(400, self.acompanhar_jogo)

    def copiar(self, texto, botao=None):
        self.r.clipboard_clear()
        self.r.clipboard_append(texto)
        if botao:
            botao.configure(text=self.t["copiado"])

    def copiar_comando(self):
        self.copiar(RECARREGAR)

    def trocar_forca(self):
        self.est["forca"] = (self.est["forca"] + 1) % len(self.t["forca"])
        self.gravar()
        self.montar()
        self.item, self.tela = None, "forca"
        self.mostrar_texto(self.t["forca_d"][self.est["forca"]] + "\n\n" + self.t["f_mudou_d"])
        self.botao(self.acoes, self.t["f_copiar"], self.copiar_comando).pack(fill="x")
        self.atualizar_filtro(avisar=False)

    def botao_nota(self, pai, ref):
        """Único com preço confiável: copia a nota de venda. É o jogador quem põe à venda."""
        pr = filtro.carregar_precos()
        v = pr and pr.get("unicos", {}).get(ref)
        if v and v["ok"]:
            nota = filtro.preco_de_venda(v["ex"], pr)
            b = self.botao(pai, self.t["v_nota"].format(p=nota.replace("~b/o ", "")), lambda: self.copiar(nota, b))
            b.pack(side="bottom", fill="x", padx=2, pady=(4, 0))

    def conhece(self):
        """Já leu (ou o jogador preencheu) os atributos deste personagem? Todo personagem tem pelo menos 7 em cada um."""
        return bool(self.est["perso"]["nome"] and self.est["perso"]["int"])

    def inicio(self):
        """Primeira tela: o de sempre ou, para quem nunca preencheu nada, as boas-vindas."""
        if self.conhece():
            self.mostrar_agora()
            return
        self.item, self.tela = None, "ola"
        self.mostrar_texto("")
        self.escrever([(self.t["v_ola"], "nome"), ("\n" + self.t["v_texto"].format(k=self.teclado["personagem"]), "")])
        self.botao(self.acoes, self.t["l_ler"].format(k=self.teclado["personagem"]), self.ler_personagem, OURO, BG).pack(fill="x", pady=(0, 4))
        self.botao(self.acoes, self.t["v_build"], self.mostrar_builds).pack(fill="x")

    # --- personagem sem digitar: tela (uma foto por aperto) e registro do jogo
    def ler_personagem(self):
        """Pedido pelo jogador (tecla ou botão): esconde o painel, tira uma foto da tela de personagem e lê em segundo plano."""
        if self.lendo:
            return
        self.lendo, volta = True, self.aberto
        self.sob.esconder()
        self.fechar_painel()
        self.r.update_idletasks()

        def trabalho():
            time.sleep(0.25)                     # tempo de o painel sumir da frente
            try:
                r = tela.ler_personagem() or {"erro": "l_nao"}
            except Exception as e:
                r = {"erro": "l_sem" if "sem-ocr" in str(e) else "l_nao"}
            self.fim_leitura = (r, volta)
        threading.Thread(target=trabalho, daemon=True).start()

    def receber_personagem(self):
        (r, volta), self.fim_leitura, self.lendo = self.fim_leitura, None, False
        t, normal = self.t, ("Segoe UI", 11)
        if "erro" in r:
            self.aviso.mostrar([(t[r["erro"]], VERM, ("Georgia", 14, "bold")), (t["l_nao_d"].format(k=self.teclado["personagem"]), FG, normal)], 6)
            if volta:
                self.abrir_painel()
            return
        lido = r.get("nome", "")
        nome = tela.parecido(lido, [*self.nomes, self.est["perso"]["nome"], *self.est.get("outros", {})]) or lido.capitalize() or self.est["perso"]["nome"]
        estreia = not self.est["itens"] and not self.est.get("build")
        self.trocar_personagem(nome)
        self.est["perso"].update({k: r[k] for k in ("nivel", "str", "dex", "int", "espirito", *tela.RES) if k in r})
        classe = r["classe"].casefold()
        for k, v in builds.dados()["asc"].items():
            c = re.sub(r"\d.*", "", k)
            if classe and classe in (v[0].casefold(), v[1].casefold(), CLASSE["pt"].get(c, c).casefold(), c.casefold()):
                self.est["classe"] = c
        self.est["liga_lida"] = r.get("liga", "")
        self.gravar()
        self.ler_historico()
        falta = [t[k] for k in ("str", "dex", "int", "espirito", *tela.RES) if k not in r]
        self.aviso.mostrar([(t["l_ok"].format(n=nome, v=self.est["perso"]["nivel"]), OURO, ("Georgia", 15, "bold")),
                            (t["l_nums"].format(**self.est["perso"]), FG, normal)]
                           + ([(t["l_falta"].format(c=", ".join(falta)), AMAR, normal)] if falta else [])
                           + ([(t["l_pecas"], DIM, normal)] if not self.est["itens"] else []), 9)
        self.montar()
        self.mostrar_builds() if estreia else self.mostrar_agora()
        if volta:
            self.abrir_painel()

    def trocar_personagem(self, nome):
        """Cada personagem guarda sua build, peças e passivas. O primeiro nome lido fica com o que já foi preenchido."""
        atual = self.est["perso"]["nome"]
        if atual and nome.casefold() != atual.casefold():
            outros = self.est.setdefault("outros", {})
            outros[atual] = {k: self.est.pop(k) for k in DO_PERSONAGEM if k in self.est}
            novo = outros.pop(nome, {})
            self.est.update({"perso": dict(PADRAO["perso"]), "itens": {}, **novo})
            self.avisados, self.antes, self.item = set(), None, None
            self.carregar_build()
            self.atualizar_filtro(avisar=False)
        self.est["perso"]["nome"] = nome
        if self.log:
            self.log.trocar_nome(nome)

    def ler_historico(self):
        """Relê o registro inteiro em segundo plano: nome (se ainda não sei), nível e passivas pegas."""
        if self.escaneando or not self.log:
            self.reler = self.escaneando
            return
        self.escaneando, arq, nome = True, self.log.arq, self.est["perso"]["nome"]

        def trabalho():
            self.fim_historico = registro.historico(arq, nome)
        threading.Thread(target=trabalho, daemon=True).start()

    def receber_historico(self):
        h, self.fim_historico, self.escaneando = self.fim_historico, None, False
        self.nomes = h["nomes"]
        if self.reler:
            self.reler = False
            self.ler_historico()
        perso, antes = self.est["perso"], json.dumps([self.est["perso"], self.est.get("pegas"), self.est.get("bonus", [])])
        if not h["nome"] or perso["nome"] and h["nome"].casefold() != perso["nome"].casefold():
            return                               # trocaram de personagem enquanto lia
        primeira = not perso["nome"]
        perso["nome"] = h["nome"]                # com maiúsculas e acentos certos
        perso["nivel"] = h["nivel"] or perso["nivel"]
        conhecidas = builds.dados()["passivas"]
        self.est["pegas"] = sorted(({*(self.est.get("pegas") or [])} - {*h["saiu"]}) | {i for i in h["tem"] if i in conhecidas})
        self.est["do_registro"] = bool(h["tem"])
        self.est["bonus"] = sorted({*self.est.get("bonus", []), *h["bonus"]})
        if primeira and self.log:
            self.log.trocar_nome(h["nome"])
        if json.dumps([perso, self.est.get("pegas"), self.est["bonus"]]) != antes:
            self.gravar()
            if self.tela == "agora" and not self.item and self.cadastro is None:
                self.mostrar_agora()

    # --- área de transferência: só lê quando muda e ignora tudo que não for item do jogo
    # --- atalhos dentro do jogo
    def ouvir_atalhos(self):
        try:
            if self.fim_real:
                self.receber_real()
            if self.fim_valor:
                self.receber_valor()
            while self.atalhos.fila:
                self.atalho(self.atalhos.fila.pop(0))
        finally:
            if self.vivo:
                self.r.after(30, self.ouvir_atalhos)

    def atalho(self, nome):
        if nome == "personagem":
            self.ler_personagem()
        elif nome == "painel":
            self.alternar()
        elif nome in ("item", "item_fixo"):
            if nome == "item_fixo" and self.sob.visivel and self.sob.fixa:
                self.sob.esconder()              # o mesmo atalho fecha
                return
            self.fixar, self.pediu_item = nome == "item_fixo", time.monotonic()
            self.seq_pedido = self.seq_clip()
            teclas.copiar_item(teclas.ler(self.teclado[nome])[1])
            self.esperar_copia()
        elif nome in ("refugio", "filtro", "restam") and jogo_na_frente():
            if nome == "restam" and time.monotonic() - self.pediu_restam < 0.4:
                return                           # o chat do aperto anterior ainda está abrindo
            if nome == "restam" and self.log:
                self.contou_antes = bool(self.contou)       # já tem um número na tela: ele fica até chegar o novo
                self.log.esperando, self.pediu_restam = True, time.monotonic()
                if not self.contou_antes:
                    self.restam = self.t["h_perguntando"]
                self.r.after_cancel(self.prox_registro)
                self.prox_registro = self.r.after(100, self.seguir_registro)       # lê a resposta assim que ela chegar
                if not self.contou_antes:
                    self.mostrar_lugar()
            self.copiar({"refugio": "/hideout", "restam": "/remaining"}.get(nome, RECARREGAR))
            self.seq = self.seq_clip()           # este texto é nosso: não é item copiado
            self.r.update_idletasks()
            teclas.abrir_chat()
            self.r.after(60, lambda: jogo_na_frente() and teclas.colar_e_enviar())

    @staticmethod
    def seq_clip():
        return ctypes.windll.user32.GetClipboardSequenceNumber() if sys.platform == "win32" else None

    def esperar_copia(self):
        """O jogo leva alguns milésimos para copiar. Sem item sob o mouse nada muda, e a janela não abre."""
        seq = self.seq_clip()
        if seq != self.seq_pedido:
            if seq != self.seq and jogo_na_frente():      # senão a vigia de sempre já leu esta cópia
                self.seq = seq
                self.ler_copia()
        elif time.monotonic() - self.pediu_item < 0.6:
            self.r.after(20, self.esperar_copia)

    def ler_copia(self):
        try:
            texto = self.r.clipboard_get()
        except tk.TclError:                      # vazio, imagem ou em uso
            texto = ""
        self.receber(texto)

    def vigiar(self):
        try:
            if self.pronto:
                seq = ctypes.windll.user32.GetClipboardSequenceNumber() if sys.platform == "win32" else None
                novo = seq is None or seq != self.seq
                primeira, self.seq = self.seq is None, seq if seq is not None else 0
                if primeira:
                    self.inicio()
                # Regra da GGG: ler só o que o jogador copiou, uma vez por tecla. O que é copiado fora do jogo não é lido.
                elif novo and jogo_na_frente():
                    self.ler_copia()
        finally:
            if self.vivo:
                self.r.after(250, self.vigiar)

    def receber(self, texto):
        por_atalho = time.monotonic() - self.pediu_item < 0.8
        self.sob.fixa = por_atalho and self.fixar
        pr = filtro.carregar_precos()
        self.joia = None
        self.sob.info.configure(text=f"1 Divine = {pr['divino']:.0f} Exalted" if pr else "")
        try:
            self.item = leitor.ler(texto)
            if self.est.get("idioma_jogo") != self.item.idioma:
                self.est["idioma_jogo"] = self.item.idioma
                self.gravar()
        except leitor.ErroItem as e:
            if str(e) == "base":
                self.item = None
                mapa = mapas.ler(texto)
                if mapa:
                    self.mostrar_mapa(mapa)
                    return
                self.joia = valor.joia(texto)
                if self.joia:
                    self.mostrar_joia()
                    return
                neg = leitor.ler_negociavel(texto)
                self.mostrar_preco(*neg) if neg else self.mostrar_texto(self.t["erro_base"])
            return
        self.sobre = jogo_na_frente()
        if self.cadastro is not None:
            self.cadastrar_item()
            return
        ultimo, quando = self.copia
        self.copia = ("", 0.0) if por_atalho else (texto, time.monotonic())
        if not por_atalho and texto == ultimo and time.monotonic() - quando < REPETIR and self.pode_usar():
            self.copia = ("", 0.0)
            self.usar(self.slot_da_troca())
        else:
            self.mostrar_item()

    def pode_usar(self):
        """Copiar de novo salva a peça. Só o que é da build ou do mesmo tipo que já usa, para não salvar por engano."""
        velha = self.equipados().get(av.slots_do_item(self.item)[0])
        return not self.item.nao_identificado and (av.da_build(self.item, self.perfil) or bool(velha and velha.categoria == self.item.categoria))

    def slot_salvo(self):
        return next((s for s in av.slots_do_item(self.item) if self.est["itens"].get(s) == self.item.texto), None)

    def slot_da_troca(self):
        """Anel: o lugar vazio ou, com os dois ocupados, o que a comparação disse que vale trocar."""
        slots = av.slots_do_item(self.item)
        vazio = [s for s in slots if s not in self.est["itens"]]
        if self.slot_salvo() or vazio or len(slots) == 1:
            return self.slot_salvo() or (vazio or slots)[0]
        return av.avaliar(self.item, self.equipados(), self.est["perso"], self.perfil, self.est.get("habilidades")).slot

    def linhas_preco(self, ref, qtd=1):
        t, pr = self.t, filtro.carregar_precos()
        unico = bool(pr and ref in pr.get("unicos", {}))
        v = pr and (pr["itens"].get(ref) or pr.get("unicos", {}).get(ref))
        if ref == "Exalted Orb" and pr:
            v = {"ex": 1, "ok": True}
        if not v:
            return [(t["sem_preco"], "dim")]
        p = [(f"{t['cada']}: {fmt_preco(v['ex'], pr)}", "sec")]
        if qtd > 1:
            p.append((f"{t['total'].format(q=qtd)}: {fmt_preco(v['ex'] * qtd, pr)}", "mais"))
        if not v["ok"]:
            p.append((t["pouco"], "aviso"))
        fontes = "poe.ninja + poe2scout" if v.get("fontes") == 2 else "poe.ninja" if v["ok"] else "poe.ninja / poe2scout"
        if v["ok"]:
            p.append((t["v_nota_d" if unico else "v_cambio"], "dim"))
        return p + [(t["fonte"].format(f=fontes, d=time.strftime("%d/%m %H:%M", time.localtime(pr["quando"]))), "dim")]

    # --- quanto vale um item raro
    def valor_de(self, it):
        """Estimativa pronta, "contando" enquanto calcula, ou o motivo de não ter ("rede", "liga"...)."""
        k = it.texto
        v = self.valores.get(k)
        if v and time.monotonic() - v[0] < (3600 if isinstance(v[1], dict) else 60):
            return v[1]
        if self.pedindo_valor != k:
            self.pedindo_valor, liga = k, self.liga()

            def trabalho():
                try:
                    r = valor.estimar(it, liga)
                except valor.ErroValor as e:
                    r = str(e)
                except Exception:                # arquivo de fora com algo inesperado não pode travar a janela
                    r = "formato"
                self.fim_valor = (k, r)
            threading.Thread(target=trabalho, daemon=True).start()
        return "contando"

    def receber_valor(self):
        (k, r), self.fim_valor = self.fim_valor, None
        if len(self.valores) > 200:
            self.valores.clear()
        self.valores[k] = (time.monotonic(), r)
        if k != self.pedindo_valor:
            return
        self.pedindo_valor = None
        if self.item and self.item.texto == k:
            self.mostrar_item(self.recado_item, chegou=True)
        elif self.joia and self.joia.texto == k:
            self.mostrar_joia(chegou=True)

    def linhas_valor(self, it, serve=False):
        """serve: a peça já melhora a build, então não sugere vender."""
        t, ui, pr = self.t, self.est["ui"], filtro.carregar_precos()
        if it.raridade not in ("raro", "magico") or it.nao_identificado or not pr:
            return []
        if it.raridade == "magico":
            return [(t["p_magico"], "dim")]
        r = self.valor_de(it)
        if not isinstance(r, dict):
            return [(t["p_" + r], "dim")]
        a, b = fmt_faixa(r["de"], r["ate"], pr)
        p = [(t["p_vale"].format(v=fmt_preco(r["ex"], pr)), "valor"), (t["p_faixa"].format(a=a, b=b), "dim")]
        if r["ex"] < pr["caos"]:
            p.append((t["p_pouco"], "dim"))
        elif not serve:
            p.append((t["p_vende"], "mais"))
        if r["pesam"] and r["ex"] >= pr["caos"]:
            nomes = [it.skill if ref == "skill" else re.sub(r"^(de|to|ao?) | em$", "", re.sub(r"\s+", " ", re.sub(r"[+]?#%?", "", leitor.rotulo(ref, ui))).strip()) for ref, _ in r["pesam"]]
            p.append((t["p_pesa"].format(x=", ".join(dict.fromkeys(nomes))), "sec"))
        n = len(r["fora"]) + len(it.desconhecidos)
        if n:
            p.append((t["p_fora"].format(n=n), "aviso"))
        d = r["quando"].split("-")
        return p + [(t["p_fonte"].format(d=f"{d[2]}/{d[1]}" if len(d) == 3 and ui == "pt" else r["quando"]), "dim")]

    def botao_valor(self, pai, it):
        """Raro que vale anunciar: copia a nota de venda. É o jogador quem põe à venda."""
        r, pr = self.valores.get(it.texto, (0, None))[1], filtro.carregar_precos()
        if isinstance(r, dict) and pr and r["ex"] >= pr["caos"]:
            nota = filtro.preco_de_venda(r["ex"], pr)
            b = self.botao(pai, self.t["v_nota"].format(p=nota.replace("~b/o ", "")), lambda: self.copiar(nota, b))
            b.pack(side="bottom", fill="x", padx=2, pady=(4, 0))

    def mostrar_joia(self, chegou=False):
        it = self.joia
        p = [(it.nome, "nome"), (it.base_local, "dim")] + self.linhas_valor(it, serve=True)
        self.escrever(p)
        for pai in (self.acoes, self.sob.acoes):
            for w in pai.winfo_children():
                w.destroy()
            self.botao_valor(pai, it)
        if self.sob.visivel if chegou else jogo_na_frente():
            self.escrever(p, self.sob.txt)
            self.sob.mostrar(manter_lugar=chegou)

    def mostrar_preco(self, nome, ref, qtd):
        p = [(nome, "nome")] + self.linhas_preco(ref, qtd)
        self.escrever(p)
        for w in self.acoes.winfo_children() + self.sob.acoes.winfo_children():
            w.destroy()
        for pai in (self.acoes, self.sob.acoes):
            self.botao_nota(pai, ref)
        if jogo_na_frente():
            self.escrever(p, self.sob.txt)
            self.sob.mostrar()

    # --- builds: a nossa ou um arquivo .build de qualquer site
    def carregar_build(self):
        """Prepara perfil, passivas e buscas. A nossa usa as passivas do guia sem a ascendência dele (vamos de Lich)."""
        ler = lambda n: json.loads((RAIZ / "perfis" / n).read_text(encoding="utf8"))
        base, passo = ler(f"{self.est['perfil']}.json"), ler(f"{self.est['perfil']}_passos.json")
        self.minhas = builds.grupos()
        g = self.est.get("build")
        if g and g not in self.minhas:           # apagaram o arquivo: volta para a nossa
            self.guardar_build()
            g = self.est["build"] = None
            self.recuperar_build()
        self.nossa = not g
        fases = self.minhas.get(g or base.get("build"))
        self.fase = builds.do_ato(fases, self.est.get("ato", 1)) if fases else None
        self.perfil = builds.perfil(self.fase, base) if g else base
        self.passos = passo if self.nossa else {"passos": [], "rotacao": None}
        guia.configurar(self.perfil.get("quer"))
        ligadas = self.est.get("habilidades")
        if ligadas and not set(ligadas) & set(self.perfil["habilidades"]):
            self.est["habilidades"] = None

    def guardar_build(self):
        self.est.setdefault("por_build", {})[self.est.get("build") or ""] = {
            "habilidades": self.est.get("habilidades")}

    def recuperar_build(self):
        x = self.est.get("por_build", {}).get(self.est.get("build") or "", {})
        self.est["habilidades"] = x.get("habilidades")   # as passivas pegas são do personagem: valem em qualquer build

    def baixar_guia(self, x):
        """Um clique: baixa a build do guia, grava na pasta do jogo e passa a seguir."""
        if self.guia_b:
            return
        self.guia_b, self.item, self.tela = x, None, "baixando"
        titulo = f"{x['nome']} {x['asc']}".strip()
        self.mostrar_texto(self.t["b_baixando"].format(n=titulo))

        def trabalho():
            try:
                r = ("ok", baixar.guardar(baixar.guia(x["url"], titulo), titulo))
            except baixar.SemBuild:
                r = ("b_vazio", "")
            except Exception as e:               # rede fora, site mudou, pasta sem permissão: avisa e segue
                r = ("b_rede", str(e)[:120])
            self.fim_guia = r
        threading.Thread(target=trabalho, daemon=True).start()

    def receber_guia(self):
        (chave, v), x = self.fim_guia, self.guia_b
        self.fim_guia = self.guia_b = None
        if chave == "ok":
            self.seguir_build(v)
            return
        self.tela = ""
        self.mostrar_texto(self.t[chave].format(n=x["nome"], e=v))
        self.botao(self.acoes, self.t["b_abrir"], lambda: self.abrir_guia(x)).pack(fill="x")

    def abrir_guia(self, x):
        """Site que não aceita programas: abre no navegador e segue sozinho o arquivo que o jogador exportar."""
        webbrowser.open(x["url"])
        self.item, self.tela = None, "espera"
        self.mostrar_texto(self.t["b_espera"].format(n=x["nome"]))

    def seguir_build(self, grupo):
        self.guardar_build()
        self.est["build"] = grupo
        self.recuperar_build()
        self.carregar_build()
        self.gravar()
        self.montar()
        self.atualizar_filtro(avisar=False)
        self.recado = self.t["b_ok"].format(n=self.perfil["nome"][self.est["ui"]])
        self.mostrar_agora()

    def proximas(self, asc=False):
        """Passivas da fase atual que faltam, na ordem do arquivo: [(id, nome, grande)]."""
        pegas, i = set(self.est.get("pegas") or []), 1 if self.est["ui"] == "pt" else 2
        return [(p[0], p[i], p[3]) for p in (self.fase or {}).get("passivas", []) if p[4] == asc and p[0] not in pegas]

    def pegar(self, ids):
        self.est["pegas"] = sorted({*(self.est.get("pegas") or []), *ids})
        self.gravar()
        self.mostrar_passivas() if self.tela == "passivas" else self.mostrar_agora()

    def botinho(self, w, texto, cmd, cor=VERDE):
        w.window_create("end", window=tk.Button(w, text=texto, command=cmd, bg=BG, fg=cor, relief="flat", bd=0, padx=6,
                                                font=("Segoe UI", 8, "bold"), cursor="hand2", activebackground=cor, activeforeground=BG))

    def abrir_tela(self, nome, titulo):
        self.parar_cadastro()
        self.item, self.tela = None, nome
        for x in self.acoes.winfo_children():
            x.destroy()
        self.escrever([(titulo, "nome")])
        self.txt.configure(state="normal")
        return self.txt

    def mostrar_builds(self, classe=None):
        t, ui = self.t, self.est["ui"]
        w = self.abrir_tela("builds", t["b_titulo"])
        self.minhas, novas = builds.grupos(), builds.novas()
        por = {}
        for b in novas:
            por.setdefault(b["grupo"], []).append(b)
        if por:
            w.insert("end", "\n" + t["b_novas"], "sec")
            for g, l in por.items():
                w.insert("end", "\n" + g + "  ", "peca")
                self.botinho(w, t["b_usar"], lambda g=g, l=l: self.receber_builds(g, l))
        w.insert("end", ("\n" if por else "") + "\n" + t["b_suas"], "sec")
        base = json.loads((RAIZ / "perfis" / f"{self.est['perfil']}.json").read_text(encoding="utf8"))
        for g, nome, extra in [(None, base["nome"][ui], t["b_nossa"])] + [
                (g, g, " ".join(filter(None, [(builds.dados()["asc"].get(l[0]["asc"]) or ["", ""])[ui != "pt"],
                                              t["b_ato"].format(a=", ".join(map(str, sorted({b["ato"] for b in l})))) if l[0]["ato"] else ""])))
                for g, l in self.minhas.items()]:
            w.insert("end", "\n" + nome + "  ", "peca")
            if g == self.est.get("build"):
                w.insert("end", t["b_usando"], "mais")
            else:
                self.botinho(w, t["b_usar"], lambda g=g: self.seguir_build(g))
                self.botinho(w, t["b_comparar"], lambda g=g: self.comparar_build(g), OURO)
            w.insert("end", "\n" + extra, "dim")
        w.insert("end", "\n\n" + t["b_sites"], "sec")
        w.insert("end", "\n" + t["b_como"] + "\n", "dim")
        cat = builds.catalogo()
        classes = sorted({x["classe"] for x in cat})
        classe = classe or self.est.get("classe") or re.sub(r"\d.*", "", (self.fase or {}).get("asc", "")) or "Witch"
        for c in classes:
            self.botinho(w, CLASSE[ui].get(c, c), lambda c=c: self.escolher_classe(c), OURO if c == classe else DIM)
        da = [x for x in cat if x["classe"] == classe]
        nome = CLASSE[ui].get(classe, classe).upper()
        for titulo, expl, l, um in (
                (t["b_prontas"].format(c=nome), "", [x for x in da if x.get("pronta")], True),
                (t["b_velhas"], t["b_velhas_d"], [x for x in da if not x.get("pronta")], False)):
            if not l:
                continue
            w.insert("end", "\n\n" + titulo, "sec")
            if expl:
                w.insert("end", "\n" + expl, "dim")
            for x in l:
                w.insert("end", "\n")
                self.botinho(w, x["nome"], lambda x=x, um=um: (self.baixar_guia if um else self.abrir_guia)(x), VERDE if um else OURO)
                w.insert("end", "  " + "  ·  ".join(filter(None, [x["asc"], t["b_camp" if x["campanha"] else "b_fim"], x["site"]])), "dim")
        w.insert("end", "\n\n" + t["b_outros"], "sec")
        w.insert("end", "\n" + t["b_outros_d"] + "\n", "dim")
        for n, u in (("Maxroll", "https://maxroll.gg/poe2/build-guides"), ("Mobalytics", "https://mobalytics.gg/poe-2/builds"),
                     ("poe.ninja", "https://poe.ninja/poe2/builds")):
            self.botinho(w, n, lambda n=n, u=u: self.abrir_guia({"nome": n, "url": u}), OURO)
        w.configure(state="disabled")

    def escolher_classe(self, c):
        self.est["classe"] = c
        self.gravar()
        y = self.txt.yview()[0]
        self.mostrar_builds(c)
        self.txt.yview_moveto(y)

    @staticmethod
    def em_downloads():
        r = {}
        try:
            for f in builds.downloads().glob("*.build"):
                x = f.stat()
                r[f] = (x.st_size, x.st_mtime_ns)
        except OSError:                          # sumiu no meio da leitura: vê na próxima volta
            pass
        return r

    def olhar_downloads(self):
        """O jogador exportou uma build em qualquer site: põe no jogo e segue. Só olha nomes *.build em Downloads."""
        if not self.vivo:
            return
        agora = self.em_downloads()
        novos = {f: v for f, v in agora.items() if self.vistos.get(f) != v}
        if novos and novos == self.chegando:     # nada mudou desde a última olhada: terminou de baixar
            self.vistos, self.chegando = agora, {}
            lista = [b for b in map(builds.ler, sorted(novos)) if b]
            if lista:
                g = builds.principal(lista)
                self.receber_builds(g, lista)
                self.aviso.mostrar([(self.t["b_chegou"].format(n=g), OURO, ("Georgia", 15, "bold")),
                                    (self.t["b_chegou_d"], FG, ("Segoe UI", 11))])
        else:
            self.chegando = novos
        self.r.after(2000, self.olhar_downloads)

    def comparar_build(self, g):
        t, ui = self.t, self.est["ui"]
        base = json.loads((RAIZ / "perfis" / f"{self.est['perfil']}.json").read_text(encoding="utf8"))
        fases = self.minhas.get(g or base.get("build"))
        if not fases:
            return
        ato, pegas = self.est.get("ato", 1), self.est.get("pegas") or []
        alvo = builds.do_ato(fases, ato)
        nv = self.est["perso"]["nivel"]
        de = pegas or [p[0] for p in builds.ate_nivel(self.fase, nv)] if self.fase else pegas
        r, pt, asc = builds.comparar(de, alvo, nv), ui != "pt", alvo["asc"]
        nome = g or base["nome"][ui]
        w = self.abrir_tela("comparar", t["c_titulo"].format(n=nome))
        w.insert("end", "\n" + (t["c_base_m"] if pegas else t["c_base_b"].format(n=self.perfil["nome"][ui], a=ato)), "dim")
        w.insert("end", "\n\n" + (t["c_num"].format(f=r["ficam"], s=len(r["saem"]), e=len(r["entram"]))
                                  if r["saem"] or r["entram"] else t["c_igual"]))
        gemas = lambda b: {i: builds.nome_gema(i, ui) for i, _ in (b or {}).get("gemas", []) if not self.cedo(i)}
        a, b = gemas(self.fase), gemas(alvo)
        for titulo, l, cor in (("c_saem", [x[pt] for x in builds.nomes(r["saem"], asc) if x[2]], "menos"),
                               ("c_entram", [p[1 + pt] for p in r["entram"] if p[3]], "mais"),
                               ("c_gs", [n for i, n in a.items() if i not in b], "menos"), ("c_ge", [n for i, n in b.items() if i not in a], "mais")):
            if l:
                w.insert("end", "\n\n" + t[titulo], "sec")
                w.insert("end", "\n" + "\n".join(l), cor)
        w.insert("end", "\n\n")
        self.botinho(w, t["b_usar"], lambda: self.seguir_build(g))
        self.botinho(w, t["c_voltar"], self.mostrar_builds, DIM)
        w.configure(state="disabled")

    def receber_builds(self, grupo, lista):
        try:
            for b in lista:
                builds.instalar(b)
        except OSError:
            self.mostrar_texto(self.t["b_erro"])
            return
        self.seguir_build(grupo)

    def marcar_passivas(self):
        t = self.t
        w = self.abrir_tela("marcar", t["b_marcar"])
        w.insert("end", "\n" + t["b_marcar_d"] + "\n", "dim")
        pt = 1 if self.est["ui"] == "pt" else 2
        ordem = [p for p in self.fase["passivas"] if not p[4]]
        resto = [i for i in self.est.get("pegas") or [] if i not in {p[0] for p in ordem}]

        def ate(n):
            self.est["pegas"] = resto
            self.pegar([p[0] for p in ordem[:n]])
        w.insert("end", "\n")
        self.botinho(w, t["b_zero"], lambda: ate(0), DIM)
        for n, p in enumerate(ordem, 1):
            if p[3]:
                w.insert("end", f"\n{n}. {p[pt]}  ", "peca")
                self.botinho(w, t["b_ate"], lambda n=n: ate(n))
        w.configure(state="disabled")

    def linhas_passivas(self, w):
        t = self.t
        if not self.fase:
            return
        for asc in (False, True):
            todas = [p for p in self.fase["passivas"] if p[4] == asc]
            if not todas or (asc and self.nossa):
                continue
            faltam = self.proximas(asc)
            nome_asc = (builds.dados()["asc"].get(self.fase["asc"]) or ["", ""])[self.est["ui"] != "pt"]
            w.insert("end", "\n\n" + (t["b_asc"].format(n=nome_asc) if asc else t["b_pass"].format(f=len(todas) - len(faltam), n=len(todas))), "sec")
            juntas = []                          # iguais em seguida viram uma linha só: "Dano Mágico x3"
            for i, nome, grande in faltam:
                if juntas and juntas[-1][1] == nome:
                    juntas[-1][3] += 1
                else:
                    juntas.append([i, nome, grande, 1])
            for k, (i, nome, grande, q) in enumerate(juntas[:3]):
                w.insert("end", "\n" + ("★ " if grande else "• ") + nome + (f" ×{q}" if q > 1 else "") + "  ", "peca" if grande else "")
                if k == 0:
                    self.botinho(w, t["b_peguei"], lambda i=i: self.pegar([i]))
            if juntas and not any(x[2] for x in juntas[:3]):
                rumo = next((n for n, x in enumerate(faltam, 1) if x[2]), 0)
                if rumo:
                    w.insert("end", "\n" + t["p_rumo"].format(n=faltam[rumo - 1][1], q=rumo), "dim")
            if not faltam:
                w.insert("end", "\n" + t["b_todas"], "mais")
            if not asc:
                w.insert("end", "\n")
                self.botinho(w, t["b_marcar"], self.marcar_passivas, OURO)
                w.insert("end", "\n" + (t["p_log"] + " " if self.est.get("do_registro") else "") + t["b_sem_ordem"], "dim")

    def cedo(self, i):
        """A gema ainda pede nível maior que o do personagem?"""
        return builds.dados()["gemas"][i][3] > max(2, passos.gema_atual(self.est["perso"]["nivel"]))

    def linhas_gemas(self, w):
        t, ui, n = self.t, self.est["ui"], self.est["perso"]["nivel"]
        w.insert("end", "\n\n" + t["b_gemas"], "sec")
        if not self.fase["ato"]:
            w.insert("end", "\n" + t["b_fim_camp"], "aviso")
        for i, sup in sorted(self.fase["gemas"], key=lambda x: self.cedo(x[0])):   # as que já dá para usar primeiro
            w.insert("end", "\n" + builds.nome_gema(i, ui), "peca")
            g = builds.dados()["gemas"][i][3]
            if self.cedo(i):
                w.insert("end", "  " + t["b_cedo"].format(g=g, n=n), "aviso")
            if sup:
                w.insert("end", "\n+ " + ", ".join(builds.nome_gema(x, ui) for x in sup), "dim")

    # --- agora: o que fazer neste nível e ato
    def seguir_registro(self):
        """Uma leitura por segundo do registro do jogo; a primeira só descobre onde o jogador está."""
        primeira = self.log is None
        if primeira:
            arq = registro.achar()
            self.log = registro.Registro(arq, self.est["perso"]["nome"]) if arq else None
        if primeira and self.log:
            self.ler_historico()
        mudou = False
        for tipo, v in self.log.ler() if self.log else []:
            if tipo == "nivel":
                mudou |= v != self.est["perso"]["nivel"]
                self.est["perso"]["nivel"] = v
                if not primeira:
                    self.avisar_nivel(v)
            elif tipo == "nivel_area":
                self.nivel_area, self.restam, self.contou = v, "", 0.0
            elif tipo == "restam":
                self.restam, self.contou = v, time.monotonic()
            elif tipo == "passiva":
                if not primeira:
                    self.ler_historico()
            else:
                a = registro.ato(v)
                if a and a != self.est.get("ato"):
                    self.est["ato"] = a
                    antes = self.fase
                    self.carregar_build()        # outra fase da build: gemas, passivas e armas podem mudar
                    if not primeira and not self.nossa and antes and self.fase["arq"] != antes["arq"]:
                        self.trocou_sozinho = True
                        self.atualizar_filtro(avisar=False)
                    mudou = True
                if not primeira:
                    self.avisar_area(v)
        if mudou:
            self.gravar()
            if not primeira and getattr(self, "tela", "") == "agora" and not self.item and self.cadastro is None:
                self.mostrar_agora()
        self.mostrar_lugar()
        if self.vivo:
            espera = 100 if self.log and self.log.esperando else 1000 if self.log else 15_000
            self.prox_registro = self.r.after(espera, self.seguir_registro)     # jogo ainda não instalado ou nunca aberto

    def mostrar_lugar(self):
        """Na etiqueta da borda: nome e nível do mapa, tempo dentro dele e quantos monstros o jogo disse que faltam."""
        t, g, agora = self.t, self.log, time.monotonic()
        luta = bool(g and g.area and not registro.SEM_LUTA.search(g.area))
        self.crono.entrar((g.area, g.semente) if luta else None, agora)
        if g and g.esperando and agora - self.pediu_restam > 5:
            g.esperando, self.restam, self.contou = False, t["h_nada"], 0.0
        if not luta:
            self.pilula.escrever("")
            return
        s, ha = self.crono.total(agora), int(agora - self.contou) if self.contou else 0
        # o número é do último F6: a regra da GGG proíbe perguntar por tempo, então a idade dele fica à vista
        idade = f"{t['h_ha'].format(x=f'{ha} s' if ha < 60 else f'{ha // 60} min')}  ·  {self.teclado['restam']}" if ha >= 10 else ""
        self.pilula.escrever("\n".join(x for x in (g.lugar, f"{t['h_nivel'].format(n=self.nivel_area)}  ·  {s // 60}:{s % 60:02d}",
                                                   self.restam or t["h_dica"].format(k=self.teclado["restam"]), idade) if x))

    def linha_int(self, precisa):
        tem = self.est["perso"]["int"]
        return (self.t["p_int_ok"].format(t=tem), VERDE) if tem >= precisa else (
            self.t["p_int"].format(t=tem, f=precisa - tem), VERM)

    def avisar_nivel(self, n):
        t, normal = self.t, ("Segoe UI", 11)
        l = [(t["p_subiu"].format(n=n), OURO, ("Georgia", 17, "bold")), (t["p_ponto"], FG, normal)]
        prox = self.proximas()
        if prox:
            l.append((t["b_pegue"].format(n=prox[0][1]), OURO, ("Segoe UI", 11, "bold")))
        g = passos.gema_atual(n)
        if g and passos.GEMA[g][0] == n:
            l.append((t["p_nova" if self.nossa else "p_nova2"].format(g=g), VERDE, ("Segoe UI", 11, "bold")))
            if self.nossa:
                l.append((*self.linha_int(passos.GEMA[g][1]), normal))
        novos = [p for p in self.passos["passos"] if p.get("nivel") == n and p["ato"] == self.est.get("ato")]
        l += [(p[self.est["ui"]][0], AMAR, ("Segoe UI", 11, "bold")) for p in novos if p["id"] not in self.est.get("feitos", [])]
        self.aviso.mostrar(l)

    def avisar_area(self, area):
        t, n, b = self.t, self.est["perso"]["nivel"], campanha.POR_ID.get(area)
        i = self.est["ui"] != "pt"
        if b and area not in self.est.get("bonus", []) and area not in self.avisados:
            self.avisados.add(area)
            self.aviso.mostrar([(t["c_aqui"].format(g=b[4][i]), OURO, ("Georgia", 14, "bold")), (b[3][i], FG, ("Segoe UI", 11))])
        lado = campanha.descompasso(n, self.nivel_area) if self.nivel_area and n > 1 and registro.ato(area) and not area.endswith("_town") else 0
        if lado and ("nivel", area) not in self.avisados:
            self.avisados.add(("nivel", area))
            f = campanha.folga(n)
            self.aviso.mostrar([(t["x_forte" if lado > 0 else "x_fraca"].format(a=self.nivel_area), AMAR, ("Georgia", 14, "bold")),
                                (t["x_d"].format(i=max(1, n - f), f=n + f), FG, ("Segoe UI", 11))], 8)
        for p in passos.da_area(self.passos["passos"], area, self.est.get("feitos", [])):
            if p["id"] not in self.avisados:
                self.avisados.add(p["id"])
                titulo, texto = p[self.est["ui"]]
                self.aviso.mostrar([(titulo, OURO, ("Georgia", 14, "bold")), (texto, FG, ("Segoe UI", 11))])

    def mostrar_agora(self):
        t, ui, perso, w = self.t, self.est["ui"], self.est["perso"], self.txt
        self.parar_cadastro()
        self.item, self.tela = None, "agora"
        for x in self.acoes.winfo_children():
            x.destroy()
        n, ato = perso["nivel"], self.est.get("ato", 1)
        self.escrever([(t["p_onde"].format(n=n, a=ato), "nome")] + ([(self.recado, "mais")] if self.recado else []))
        self.recado = ""
        w.configure(state="normal")
        lista = passos.agora(self.passos["passos"], n, ato, self.est.get("feitos", []))
        for p in lista[:2]:
            self.cartao(w, t["p_fazer"], p[ui][0], p[ui][1], (t["p_feito"], lambda i=p["id"]: self.marcar_feito(i)), cor=VERDE)
        if self.fase and (faltam := self.proximas(False)):
            i, nome, grande = faltam[0]
            igual = next((k for k, x in enumerate(faltam) if x[1] != nome), len(faltam))
            rumo = next((k for k, x in enumerate(faltam, 1) if x[2]), 0)
            self.cartao(w, t["a_pass"], nome + (f"  ×{igual}" if igual > 1 else ""),
                        t["a_rumo"].format(n=faltam[rumo - 1][1], q=rumo) if rumo > 1 else "", (t["b_peguei"], lambda: self.pegar([i])),
                        (t["a_todas"], self.mostrar_passivas))
        falta = campanha.pendentes(ato, self.est.get("bonus", []))
        if falta:
            b, k = falta[0], ui != "pt"
            self.cartao(w, t["a_bonus"], b[4][k], f"{b[2][k]}: {b[3][k][0].lower() + b[3][k][1:]}", (t["c_tenho"], lambda: self.marcar_bonus(b[0])),
                        (t["a_faltam"].format(n=len(falta)), self.mostrar_campanha), "#6fa8dc")
        g, px = passos.gema_atual(n), passos.proxima_gema(n)
        if g:
            falta_int = self.nossa and perso["int"] < passos.GEMA[g][1]
            self.cartao(w, t["p_gema"], t["a_gema"].format(g=g),
                        self.linha_int(passos.GEMA[g][1])[0] if falta_int else t["a_prox"].format(g=px[0], n=px[1]) if px else "",
                        ver=(t["a_todas"], self.mostrar_gemas) if self.fase else None, cor="#b48ad6")
        if self.passos["rotacao"]:
            self.cartao(w, t["p_rot"], self.passos["rotacao"][ui], cor=DIM)
        if not self.log:
            w.insert("end", "\n" + t["p_sem"], "dim")
        w.configure(state="disabled")

    # --- campanha: bônus que valem para sempre
    def linha_bonus(self, w, b):
        i = self.est["ui"] != "pt"
        w.insert("end", "\n" + b[4][i] + "  ", "peca")
        self.botinho(w, self.t["c_tenho"], lambda: self.marcar_bonus(b[0]))
        w.insert("end", f"\n{b[2][i]}: {b[3][i][0].lower() + b[3][i][1:]}", "dim")

    def marcar_bonus(self, k, tem=True):
        self.est["bonus"] = sorted({*self.est.get("bonus", [])} | {k} if tem else {*self.est.get("bonus", [])} - {k})
        self.gravar()
        y = self.txt.yview()[0]
        self.mostrar_campanha() if self.tela == "campanha" else self.mostrar_agora()
        self.txt.yview_moveto(y)

    def mostrar_campanha(self):
        t, i, tem = self.t, self.est["ui"] != "pt", {*self.est.get("bonus", [])}
        w = self.abrir_tela("campanha", t["c_bonus"])
        w.insert("end", "\n" + t["c_auto"], "dim")
        atual = self.est.get("ato", 1)
        for a in sorted({b[1] for b in campanha.BONUS}, key=lambda a: (a != atual, a)):
            l = [b for b in campanha.BONUS if b[1] == a]
            w.insert("end", "\n\n" + t["c_ato"].format(a=a, f=sum(b[0] in tem for b in l), n=len(l)), "sec")
            for b in sorted(l, key=lambda b: b[0] in tem):
                if b[0] in tem:
                    w.insert("end", f"\n✓ {b[4][i]}  ·  {b[2][i]}  ", "mais")
                    self.botinho(w, t["c_tirar"], lambda k=b[0]: self.marcar_bonus(k, False), DIM)
                else:
                    self.linha_bonus(w, b)
        w.configure(state="disabled")

    # --- preços: consulta sem precisar do item na mão
    def mostrar_precos(self):
        t, pr = self.t, filtro.carregar_precos()
        w = self.abrir_tela("precos", t["e_precos"])
        if not pr:
            w.insert("end", "\n" + t["e_sem"], "dim")
            w.configure(state="disabled")
            return
        w.insert("end", "\n" + t["e_cambio"].format(d=pr["divino"], c=pr["caos"]), "sec")
        w.insert("end", "\n" + t["e_busca"] + " ", "dim")
        self.busca = tk.StringVar(w)             # guardada: sem dono, o Tk apaga o texto
        campo = tk.Entry(w, textvariable=self.busca, bg=BG, fg=FG, insertbackground=FG, relief="flat", font=("Segoe UI", 10), width=26)
        w.window_create("end", window=campo)
        inicio = w.index("end-1c")
        campo.bind("<Button-1>", lambda e: campo.focus_force())
        self.busca.trace_add("write", lambda *_: self.listar_precos(w, inicio, self.busca.get(), pr))
        self.listar_precos(w, inicio, "", pr)

    def listar_precos(self, w, inicio, busca, pr):
        t, d, busca = self.t, leitor.carregar(self.est["ui"]), busca.strip().casefold()
        nome = {**{v: k for k, v in d["outros"].items()}, **{v: k for k, v in d["unicos"].items()}}
        tudo = [(nome.get(k, k), k, v) for g in ("itens", "unicos") for k, v in pr[g].items()]
        l = sorted((x for x in tudo if (busca in x[0].casefold() or busca in x[1].casefold() if busca else x[2]["ok"])), key=lambda x: -x[2]["ex"])
        w.configure(state="normal")
        w.delete(inicio, "end")
        w.insert("end", "\n\n" + (t["e_achei"].format(n=len(l)) if busca and l else t["e_nada"] if busca else t["e_top"]), "sec")
        for n, _, v in l[:40]:
            w.insert("end", f"\n{n}  ", "peca")
            w.insert("end", fmt_preco(v["ex"], pr) + ("" if v["ok"] else "  ·  " + t["pouco"]), "" if v["ok"] else "dim")
        w.configure(state="disabled")

    def mostrar_mapa(self, m):
        t = self.t
        v, riscos = mapas.julgar(m, self.est["perso"])
        cor = {"perigoso": VERM, "cuidado": AMAR, "tranquilo": VERDE}[v]
        for w in (self.txt, self.sob.txt):
            w.tag_configure("ver", foreground=cor if m["ident"] else DIM, font=("Segoe UI", 15, "bold"))
        p = [(t["m_" + v] if m["ident"] else t["nao_ident"], "ver"), (m["nome"], "nome")]
        if self.est["perso"].get("nivel"):
            p.append((t["m_monstros"].format(m=mapas.nivel_dos_monstros(m), n=self.est["perso"]["nivel"]), "sec"))
        if not m["ident"]:
            p.append((t["m_ident"], "aviso"))

        def texto(l):
            if isinstance(l, str):
                return l
            e = l[1].get("e")
            return t[l[0]].format(**{**l[1], "e": t["q_nome"].get(e, e), "i": 0 if e == "caos" else 75})
        p += [(texto(l), "menos" if peso == mapas.ALTO else "aviso") for peso, l in riscos]
        if m["ident"]:
            if not riscos:
                p.append((t["m_nada"], "mais"))
            p.append(("\n" + t["m_nota"], "dim"))
        self.escrever(p)
        for w in self.acoes.winfo_children() + self.sob.acoes.winfo_children():
            w.destroy()
        if jogo_na_frente():
            self.escrever(p, self.sob.txt)
            self.sob.mostrar()

    def linhas_afixos(self, it):
        """Nível de cada atributo e quanto espaço sobra. Só com o texto detalhado do jogo."""
        t = self.t
        if not it.afixos:
            return [("\n" + t["a_dica"], "dim")] if it.raridade and not it.nao_identificado else []
        p = [("\n" + t["a_titulo"], "sec")]
        for tipo, n, linhas in sorted(it.afixos, key=lambda a: a[0]):
            p.append((f"{n or '?'}  {t['a_' + tipo]}: {', '.join(linhas) or '?'}", "mais" if 0 < n <= 3 else "" if n <= 6 else "dim"))
        v = leitor.vagas(it)
        if v:
            p.append((t["a_vaga"].format(p=v[0], s=v[1]) if any(v) else t["a_cheio"], "aviso" if any(v) else "dim"))
        return p

    def marcar_feito(self, i):
        self.est["feitos"] = sorted({*self.est.get("feitos", []), i})
        self.gravar()
        self.mostrar_agora()

    # --- guia: o que está fraco e o que procurar
    def nome_falta(self, q):
        t, ui = self.t, self.est["ui"]
        if q == guia.RES:
            return t["res_de"].format(e=t["ou"].join(ELEM[ui][e] for e in guia.res_fracas(self.est["perso"])[:2]))
        if q in CURTO[ui]:
            return CURTO[ui][q]
        return re.sub(r"^\W*#%?\s*", "", leitor.carregar(ui)["rotulo"].get(q, q)).strip()

    def mostrar_guia(self):
        t, ui, perso, w = self.t, self.est["ui"], self.est["perso"], self.txt
        self.parar_cadastro()
        self.item, self.tela = None, "guia"
        eq = {s: x for s, x in self.equipados().items() if av.da_build(x, self.perfil)}
        for x in self.acoes.winfo_children():
            x.destroy()
        fracas, m = guia.res_fracas(perso), guia.meta_res(perso["nivel"])
        p = [(t["g_fraco"], "sec")]
        p += [(t["g_res"].format(e=ELEM[ui][e].capitalize(), v=perso[e], m=m), "menos" if perso[e] < 0 else "aviso") for e in fracas]
        if not fracas:
            p.append((t["g_ok"], "mais"))
        elif perso[fracas[0]] < 0:
            p.append((t["g_neg"], "dim"))
        for s, it, neg in guia.culpados(eq):
            v = t["e"].join(f"{-x:.0f}% {t['de']} {ELEM[ui][e]}" for e, x in neg.items()) if len(set(neg.values())) > 1 or len(neg) < 3 \
                else f"{-next(iter(neg.values())):.0f}%" + (" de cada" if ui == "pt" else " of each")
            p.append((t["g_culpa"].format(n=it.nome, s=SL[ui][s], v=v), "menos"))
        if len(eq) < len(av.SLOTS):
            p.append((t["g_cad"].format(n=len(av.SLOTS) - len(eq)), "aviso"))
        self.escrever(p)
        w.configure(state="normal")
        idioma = self.est.get("idioma_jogo") or next((x.idioma for x in eq.values()), ui)
        busca = guia.busca_vendedor(perso, idioma)
        if busca:
            b = self.botao(self.acoes, t["g_vend"], lambda: self.copiar(busca, b))
            b.pack(fill="x")
            w.insert("end", "\n\n" + t["g_vend_d"], "dim")
        for i, (s, faltas, tem) in enumerate(guia.prioridade(perso, eq)):
            if i in (0, 3):
                w.insert("end", "\n\n" + t["g_comece" if i == 0 else "g_resto"], "sec")
            w.insert("end", "\n" + SL[ui][s].capitalize() + "  ", "peca")
            b = tk.Button(w, text=t["g_ver"], command=lambda s=s: self.abrir_trade(s), bg=BG, fg=OURO, relief="flat", bd=0,
                          padx=6, font=("Segoe UI", 8, "bold"), cursor="hand2", activebackground=OURO, activeforeground=BG)
            w.window_create("end", window=b)
            w.insert("end", "\n" + ("" if tem else t["g_sem"] + "; ")
                     + (t["g_falta"] + ", ".join(self.nome_falta(q) for q in faltas) if faltas else t["g_boa"]), "dim")
        if self.perfil.get("arma_ataque"):
            w.insert("end", "\n\n" + t["b_arma"], "aviso")
        w.insert("end", "\n\n" + t["g_nota"].format(n=perso["nivel"]), "dim")
        w.configure(state="disabled")

    def liga_pedida(self):
        """A liga digitada ou a lida na tela de personagem, se o poe.ninja conhecer. Vazio = a liga atual."""
        if self.est["liga_manual"]:
            return self.est["liga_manual"]
        lida = self.est.get("liga_lida", "")
        for x in (lida, lida.partition(":")[2]):
            n = x and tela.parecido(x, (filtro.carregar_precos() or {}).get("ligas", []), 0.8)
            if n:
                return n
        return ""

    def liga(self):
        return self.liga_pedida() or (filtro.carregar_precos() or {}).get("liga") or "Standard"

    def abrir_trade(self, slot):
        self.abrir_site(guia.busca(slot, self.equipados().get(slot), self.est["perso"], self.liga(), self.est["orcamento"]))

    # --- cadastro rápido: cada Ctrl+C salva a peça no lugar certo
    def alternar_cadastro(self):
        if self.cadastro is not None:
            self.mostrar_guia()
            return
        self.cadastro, self.item = [], None
        self.progresso()

    def parar_cadastro(self):
        self.cadastro = None

    def progresso(self, recado="", tag="mais"):
        t, ui = self.t, self.est["ui"]
        eq = self.equipados()
        falta = [SL[ui][s] for s in av.SLOTS if s not in eq]
        fim = (t["c_faltam"] + ", ".join(falta), "dim") if falta else (t["c_tudo"], "mais")
        self.mostrar_texto(t["c_ini"])
        self.botao(self.acoes, t["cad_fim"], self.alternar_cadastro).pack(fill="x")
        self.escrever([(t["c_ini"], "dim"), ("", "dim")] + ([(recado, tag)] if recado else []) + [fim])
        if recado and self.sobre:
            for x in self.sob.acoes.winfo_children():
                x.destroy()
            self.escrever([(recado, tag), fim], self.sob.txt)
            self.sob.mostrar()

    def cadastrar_item(self):
        it, t = self.item, self.t
        self.item = None
        if it.nao_identificado:
            return self.progresso(t["c_nid"], "aviso")
        slots = av.slots_do_item(it)
        if len(slots) == 2:
            if any(self.est["itens"].get(s) == it.texto for s in slots):
                return self.progresso(t["c_rep"], "aviso")
            livre = [s for s in slots if s not in self.est["itens"]] or [s for s in slots if s not in self.cadastro]
            slot = (livre or slots)[0]
        else:
            slot = slots[0]
        self.est["itens"][slot] = it.texto
        self.cadastro.append(slot)
        self.gravar()
        self.progresso(t["c_salvo" if av.da_build(it, self.perfil) else "c_fora"].format(slot=f"{SL[self.est['ui']][slot]} ({it.nome})"))

    # --- filtro de itens: baixa em segundo plano; a janela só é mexida pela thread principal
    def renovar_precos(self):
        """Ao abrir e de hora em hora: preços com mais de 6 horas são buscados de novo."""
        if not AUTO or not self.vivo:
            return
        pr = filtro.carregar_precos()
        if not pr or time.time() - pr["quando"] > 6 * 3600:
            self.atualizar_filtro(avisar=False)
        self.r.after(3600_000, self.renovar_precos)

    def atualizar_filtro(self, avisar=True):
        if self.baixando:
            self.refiltrar = True
            return
        self.baixando = True
        if avisar:
            self.item = None
            self.mostrar_texto(self.t["baixando"])

        liga, forca = self.liga_pedida(), self.est["forca"]

        def trabalho():
            try:
                _, n = filtro.atualizar(liga, build=self.perfil.get("filtro"), validade=600 if avisar else 6 * 3600, forca=forca)
                r = ("f_ok", "", avisar, n["mudou"])
            except Exception as e:               # rede fora, site mudou, pasta ausente: avisa e segue
                r = ("f_erro", str(e)[:80], avisar, False)
            self.fim_filtro = r
        threading.Thread(target=trabalho, daemon=True).start()

    def equipados(self):
        r = {}
        for s, texto in self.est["itens"].items():
            try:
                r[s] = leitor.ler(texto)
            except leitor.ErroItem:
                pass
        return r

    def chave_real(self, slot):
        """Muda junto com tudo que entra na conta: outro item, outra peça, outra passiva, outro nível."""
        e = self.est
        return json.dumps([self.item.texto, slot, e["perso"], e["itens"], e["pegas"], e.get("bonus"), e.get("ato"), (self.fase or {}).get("grupo"),
                           (self.fase or {}).get("ato")], sort_keys=True)

    def dano_real(self, res):
        """Resposta do Path of Building para esta troca, "contando" enquanto calcula, ou None quando não dá para calcular."""
        if not (self.fase and self.fase["gemas"] and self.est.get("pegas") and self.est["perso"].get("nivel") and motor.existe()):
            return None
        if not res.contra or self.item.nao_identificado or res.slot not in motor.SLOT:
            return None
        k = self.chave_real(res.slot)
        if k in self.reais:
            return self.reais[k]
        if self.pedindo != k:
            self.pedindo = k
            est, fase, item, itens, slot = json.loads(json.dumps(self.est)), self.fase, self.item, self.equipados(), res.slot

            def trabalho():
                try:
                    texto, gemas, nivel, _ = self.motor.personagem(est, fase, itens)
                    r = self.motor.trocar(texto, gemas, nivel, slot, item)
                    d, v, habs = motor.comparar(r)
                    r = {"dano": d, "vida": v, "habs": habs, "fora": r["nao_entendi"]} if d is not None else None
                except (motor.ErroMotor, OSError, ValueError, KeyError):
                    r = None                     # sem conta, a estimativa continua valendo
                self.fim_real = (k, r)
            threading.Thread(target=trabalho, daemon=True).start()
        return "contando"

    def receber_real(self):
        (k, r), self.fim_real = self.fim_real, None
        if len(self.reais) > 200:
            self.reais.clear()
        self.reais[k] = r
        if k != self.pedindo:
            return                               # já é outro item na tela
        self.pedindo = None
        if self.item:
            self.mostrar_item(self.recado_item, chegou=True)

    def linhas_reais(self, real):
        t, ui = self.t, self.est["ui"]
        if real == "contando":
            return [(t["m_contando"], "dim")]
        cor = lambda v: "mais" if v >= 0.5 else "menos" if v <= -0.5 else "dim"
        grande = lambda v: {"mais": "real_mais", "menos": "real_menos"}.get(cor(v), "sec")
        num = lambda v: f"{v:+.0f}%" if abs(v) >= 0.5 else t["m_igual"]
        p = [(t["m_dano"].format(v=num(real["dano"])), grande(real["dano"]))]
        if real["vida"] is not None:
            p.append((t["m_vida"].format(v=num(real["vida"])), grande(real["vida"])))
        en = {self.nome_gema_en(i): builds.nome_gema(i, ui) for i, _ in self.fase["gemas"]}
        muda = [(en[n], v) for n, v in real["habs"] if n in en and abs(v) >= 0.5]
        if len({round(v) for _, v in muda}) > 1:                   # se tudo muda igual, a linha do total já diz
            p += [(f"   {n}: {v:+.0f}%", cor(v)) for n, v in muda[:4]]
        if real["fora"]:
            p.append((t["m_fora"], "dim"))
        return p

    @staticmethod
    def nome_gema_en(i):
        return builds.nome_gema(i, "en")

    def mostrar_item(self, recado="", chegou=False):
        self.recado_item, self.tela = recado, "item"
        it, t, ui = self.item, self.t, self.est["ui"]
        eq = self.equipados()
        res = av.avaliar(it, eq, self.est["perso"], self.perfil, self.est.get("habilidades"))
        meu = bool(self.slot_salvo())
        real, estimado = None if meu else self.dano_real(res), res.veredito
        if isinstance(real, dict):
            res.veredito = motor.veredito(res.veredito, real["dano"], real["vida"])
            res.contra = motor.veredito(res.contra, real["dano"], real["vida"])
        for w in (self.txt, self.sob.txt):
            w.tag_configure("ver", foreground=COR[res.veredito], font=("Segoe UI", 17, "bold"))
        p, cai = [(t["meu"] if meu else t[res.veredito], "ver")], []
        if not meu and res.veredito in ("troca", "empate", "bloqueado"):
            cai = av.quedas(res, self.est["perso"], guia.meta_res(self.est["perso"]["nivel"]))
            if cai and res.veredito == "troca":
                p = [(t["q_titulo"], "ver")]
                for w in (self.txt, self.sob.txt):
                    w.tag_configure("ver", foreground=AMAR, font=("Segoe UI", 14, "bold"))
            p += [(t["q_linha"].format(e=t["q_nome"][e], a=x, d=y), "perigo") for e, x, y in cai]
        if not meu and res.veredito == "troca" and res.perde_hab and res.usa:
            p[0] = (t["n_mas"], "ver")
            for w in (self.txt, self.sob.txt):
                w.tag_configure("ver", foreground=AMAR, font=("Segoe UI", 13, "bold"))
        contra = {"bloqueado": "troca"}.get(res.contra, res.contra)
        if not meu and res.veredito == "fora" and contra:
            p.append((t["n_contra"].format(v=t["v_" + contra]), {"troca": "real_mais", "manter": "real_menos"}.get(contra, "sec")))
        if recado:
            p.append((recado, "mais"))
        p.append((it.nome, "nome"))
        p.append((it.base_local if it.base_local != it.nome else SL[ui][res.slot], "dim"))
        if it.unico:
            p += self.linhas_preco(it.unico)
        p += self.linhas_valor(it, serve=meu or res.veredito in ("troca", "bloqueado", "sem_base"))
        if not meu and res.usa and res.veredito not in ("fora", "nao_ident"):
            tipo = lambda c: TIPO[ui].get(c, c)
            p.append((t["n_outro"].format(a=tipo(res.usa), b=" / ".join(map(tipo, self.perfil["slots_esperados"].get(res.slot, []))) or "-"), "aviso"))
        if not meu and "d_" + res.veredito in t:
            p.append((t["d_" + res.veredito].format(slot=SL[ui][res.slot]), "aviso"))
        if it.dps:
            p.append((t["d_dps"].format(n=it.dps["total"], f=it.dps["fisico"], e=it.dps["elemental"]), "sec"))
            velha = eq[res.slot].dps if res.slot in eq and not meu else None
            if velha:
                v = (it.dps["total"] / velha["total"] - 1) * 100
                p.append((t["d_antes"].format(a=velha["total"], v=v), "mais" if v > 0 else "menos"))
        if res.faltam:
            p.append((t["falta"] + ": " + ", ".join(f"{v:.0f} {t[k]}" for k, v in res.faltam.items()), "aviso"))
        if not meu and res.contra and res.veredito != "nao_ident":
            p.append((t["comp"].format(n=eq[res.slot].nome), "dim"))
            if self.perfil.get("arma_ataque") and res.slot == "principal" and not res.dps:
                p.append((t["b_arma"], "aviso"))
            if real:
                p += self.linhas_reais(real)
            if not isinstance(real, dict):
                p.append((t["pontos"].format(v=res.diferenca), "sec"))
            elif res.veredito != estimado:
                p.append((t["m_mudou"], "aviso"))
            nomes = lambda ks: ", ".join(self.perfil["habilidades"][k]["nome"][ui] for k in ks)
            if res.ajuda and not isinstance(real, dict):       # com a conta feita, ela é que diz o que melhora
                p.append((t["ajuda"] + ": " + nomes(res.ajuda), "mais"))
            if res.piora and not isinstance(real, dict):
                p.append((t["piora"] + ": " + nomes(res.piora), "menos"))
            if res.perde_hab and (res.usa or res.veredito == "fora"):
                p.append((t["n_perde"].format(h=res.perde_hab), "menos"))
                if res.usa == "Sceptre":
                    p.append((t["n_lacaio"], "aviso"))
            if res.espirito:
                p.append((t["esp"].format(v=self.est["perso"]["espirito"] + res.espirito), "aviso"))
        if res.veredito != "nao_ident":
            comparado = res.veredito != "sem_base"
            if res.ganhos or res.base_ganha:
                p.append(("\n" + t["ganha" if comparado else "tem"], "sec"))
                p += [(fmt(ref, d, ui), "mais") for ref, d, _ in res.ganhos]
                if res.base_ganha:
                    p.append((f"{t['bg']}: {it.skill or it.base_local}", "mais"))
            if res.perdas or res.base_perdida:
                p.append(("\n" + t["perde"], "sec"))
                p += [(fmt(ref, d, ui), "menos") for ref, d, _ in res.perdas]
                if res.base_perdida:
                    p.append((t["bp"], "menos"))
            sobra = [fmt(ref, v, ui) for ref, v in res.sem_peso] + it.desconhecidos
            if sobra:
                p.append(("\n" + t["semp"], "dim"))
                p += [(x, "dim") for x in sobra]
        p += self.linhas_afixos(it)
        if self.pode_usar() and not self.slot_salvo():
            p.append(("\n" + t["d_usar"], "aviso"))
        self.escrever(p)
        self.botoes_uso(self.acoes)
        if self.sobre and not (chegou and not self.sob.visivel):      # a conta chegou depois de o jogador fechar: não reabre
            dica = t["k_solta" if self.sob.fixa else "k_segura"].format(k=self.teclado["item_fixo"])
            self.escrever(p + [("\n" + dica, "dim")], self.sob.txt)
            self.botoes_uso(self.sob.acoes)
            self.sob.mostrar(manter_lugar=(bool(recado) or chegou) and self.sob.visivel)

    def botoes_uso(self, pai):
        for w in pai.winfo_children():
            w.destroy()
        link = None if self.item.unico or self.item.nao_identificado else guia.parecidos(self.item, self.liga())
        if self.item.unico:
            self.botao_nota(pai, self.item.unico)
        self.botao_valor(pai, self.item)
        if link:
            self.botao(pai, self.t["r_parecidos"], lambda: self.abrir_site(link)).pack(side="bottom", fill="x", padx=2, pady=(4, 0))
        if self.item.nao_identificado or self.slot_salvo():
            return
        slots = av.slots_do_item(self.item)
        for n, s in enumerate(slots, 1):
            self.botao(pai, self.t["uso"] if len(slots) == 1 else self.t[f"uso{n}"], lambda s=s: self.usar(s),
                       OURO, BG).pack(side="left", expand=True, fill="x", padx=2)

    def usar(self, slot):
        t, ui = self.t, self.est["ui"]
        if self.slot_salvo():
            self.mostrar_item(t["ja_uso"].format(slot=SL[ui][self.slot_salvo()]))
            return
        self.pedindo = self.pedindo_valor = None # a tela agora é a de "salvo"; conta atrasada não passa por cima
        antigo, velho = self.equipados().get(slot), self.est["perso"]
        self.antes = json.loads(json.dumps({"itens": self.est["itens"], "perso": velho}))
        self.est["perso"] = novo = av.trocar_peca(velho, antigo, self.item)
        self.est["itens"][slot] = self.item.texto
        if self.item.categoria in av.DUAS_MAOS:
            self.est["itens"].pop("secundaria", None)
        self.gravar()
        p = [(t["salvo"].format(slot=SL[ui][slot]), "mais"), (self.item.nome, "nome")]
        p += [(f"{t[k]}: {velho.get(k, 0)} → {novo[k]}", "mais" if novo[k] > velho.get(k, 0) else "menos")
              for k in ("nivel", "fogo", "gelo", "raio", "caos", "str", "dex", "int", "espirito") if novo[k] != velho.get(k, 0)]
        if not antigo:
            p.append((t["sem_antiga"], "aviso"))
        self.escrever(p)
        if self.sobre:
            self.escrever(p, self.sob.txt)
        for pai in (self.acoes, self.sob.acoes):
            for w in pai.winfo_children():
                w.destroy()
            self.botao(pai, t["desfazer"], self.desfazer).pack(side="left", expand=True, fill="x", padx=2)
        if self.sobre:
            self.sob.mostrar(manter_lugar=self.sob.visivel)

    def desfazer(self):
        if self.antes:
            self.est.update(self.antes)
            self.antes = None
            self.gravar()
        self.mostrar_item()

    def dialogo(self, titulo):
        if getattr(self, "dlg", None) and self.dlg.winfo_exists():
            self.dlg.destroy()
        j = self.dlg = tk.Toplevel(self.r, bg=BG, padx=16, pady=12, highlightbackground=OURO, highlightthickness=1)
        j.title(titulo)
        j.attributes("-topmost", True)
        j.overrideredirect(True)
        j.geometry(f"+{self.r.winfo_x() + self.r.winfo_width() + 8}+{self.r.winfo_y()}")
        self.botao(j, "✕", j.destroy).grid(row=0, column=2, sticky="ne")
        return j

    def atualizar_item(self):
        self.sobre = False
        self.mostrar_item() if self.item else self.inicio()

    def janela_hab(self):
        t, ui, hab = self.t, self.est["ui"], self.perfil["habilidades"]
        j = self.dialogo(t["hab"])
        tk.Label(j, text=t["d_hab"], bg=BG, fg=DIM, wraplength=260, justify="left").grid(row=0, column=0, sticky="w")
        lig = self.est.get("habilidades") or list(hab)
        v = {}
        for i, (k, x) in enumerate(hab.items(), 1):
            v[k] = tk.BooleanVar(j, k in lig)
            tk.Checkbutton(j, text=x["nome"][ui], variable=v[k], bg=BG, fg=FG, selectcolor=CARD, activebackground=BG,
                           activeforeground=OURO, anchor="w").grid(row=i, column=0, columnspan=2, sticky="w")
        erro = tk.Label(j, bg=BG, fg=VERM)
        erro.grid(row=40, column=0)

        def salvar():
            novo = [k for k in hab if v[k].get()]
            if not novo:
                erro.configure(text=t["uma"])
                return
            self.est["habilidades"] = novo
            self.gravar()
            j.destroy()
            self.atualizar_item()
        self.botao(j, t["salvar"], salvar, OURO, BG).grid(row=41, column=0, columnspan=3, sticky="ew", pady=8)

    def remover(self, slot):
        self.est["itens"].pop(slot, None)
        self.gravar()
        self.atualizar_item()
        self.janela_perso()

    def janela_perso(self):
        t, ui = self.t, self.est["ui"]
        j = self.dialogo(t["perso"])
        campos = {}
        for i, k in enumerate(["nome", "nivel", "str", "dex", "int", "espirito", "fogo", "gelo", "raio", "caos", "orcamento", "liga_manual"]):
            tk.Label(j, text=t[k], bg=BG, fg=FG).grid(row=i, column=0, sticky="w", pady=2)
            e = tk.Entry(j, bg=CARD, fg=FG, insertbackground=FG, relief="flat", width=16)
            e.insert(0, self.est[k] if k in self.est else self.est["perso"].get(k, ""))
            e.grid(row=i, column=1, padx=8, pady=2)
            campos[k] = e
        self.botao(j, t["l_ler"].format(k=self.teclado["personagem"]), self.ler_personagem, CARD, OURO).grid(row=19, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        tk.Label(j, text=t["aviso_attr"], bg=BG, fg=DIM, wraplength=260, justify="left").grid(
            row=20, column=0, columnspan=2, sticky="w", pady=6)
        eq = self.equipados()
        cx = tk.Frame(j, bg=BG)
        cx.grid(row=21, column=0, columnspan=3, sticky="w")
        tk.Label(cx, text=t["itens"], bg=BG, fg=FG, font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        for i, sl in enumerate(av.SLOTS, 1):
            ok = sl in eq and av.da_build(eq[sl], self.perfil)
            nome = eq[sl].nome if sl in eq else t["nada"]
            tk.Label(cx, text=f"{SL[ui][sl]}: {nome}", bg=BG, fg=VERDE if ok else VERM if sl in eq else DIM).grid(
                row=i, column=0, sticky="w")
            if sl in eq:
                tk.Button(cx, text="✕", command=lambda x=sl: self.remover(x), bg=BG, fg=VERM, relief="flat", bd=0,
                          cursor="hand2").grid(row=i, column=1, padx=6)
        erro = tk.Label(j, bg=BG, fg=VERM)
        erro.grid(row=22, column=0, columnspan=2)

        def salvar():
            try:
                novo = {k: e.get().strip() if k in ("nome", "liga_manual") else int(e.get()) for k, e in campos.items()}
            except ValueError:
                erro.configure(text=t["erro_num"])
                return
            estreia = novo["nome"] and not self.est["perso"]["nome"]
            liga, self.est["liga_manual"] = self.est["liga_manual"], novo.pop("liga_manual")
            self.est["orcamento"] = max(1, novo.pop("orcamento"))
            self.est["perso"].update(novo)
            self.gravar()
            if self.log:
                self.log.trocar_nome(novo["nome"])
                self.ler_historico()
            if liga != self.est["liga_manual"]:
                self.atualizar_filtro(avisar=False)
            j.destroy()
            self.mostrar_builds() if estreia else self.atualizar_item()
        self.botao(j, t["salvar"], salvar, OURO, BG).grid(row=23, column=0, columnspan=2, sticky="ew", pady=8)
        campos["nivel" if self.est["perso"]["nome"] else "nome"].focus_force()            # precisa do teclado para digitar os números


def autoteste(saida, imagem=None):
    """Confere o programa pronto sem abrir janela: dados, idiomas, janela do Tk e, com uma imagem, o leitor de texto."""
    r = {"versao": VERSAO, "idiomas": [len(leitor.carregar(lg)["bases"]) for lg in leitor.IDIOMAS], "passivas": len(builds.dados()["passivas"]),
         "guias": len(builds.catalogo()), "roteiro": tela.ROTEIRO.exists(), "tk": tk.Tcl().eval("info patchlevel")}
    if motor.existe():                           # o cálculo de dano roda dentro do programa pronto?
        m = motor.Motor()
        try:
            gema = next(i for i, g in builds.dados()["gemas"].items() if g[1] == "Essence Drain")
            r["dano"] = m.personagem({"perso": {"nivel": 27}, "ato": 1}, {"asc": "Witch3", "gemas": [(gema, [])]}, {})[3]["base"]["total"]
        except motor.ErroMotor as e:
            r["dano_erro"] = str(e)[:300]
        finally:
            m.fechar()
    if imagem:
        r["tela"] = tela.ler_imagem(imagem, 1080)
    with open(saida, "w", encoding="utf8") as f:
        json.dump(r, f, ensure_ascii=False)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--autoteste":
        return autoteste(*sys.argv[2:4])
    quieto, trava = inicio.QUIETO in sys.argv, None
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except OSError:
            pass
        # Uma cópia só: abrir de novo apenas mostra o painel da que já está rodando.
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype, k.CloseHandle.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
        trava = k.CreateMutexW(None, False, "NTZOracleUnico" + ("Teste" if "NTZ_ORACLE_DADOS" in os.environ else ""))
        if trava and ctypes.get_last_error() == 183:
            if not quieto:
                ABRIR.parent.mkdir(parents=True, exist_ok=True)
                ABRIR.touch()
            return
    FECHAR.unlink(missing_ok=True)
    if not area_jogo() and atualizar.aplicar("quieto" if quieto else "normal"):
        return
    if quieto and not inicio.esperar(area_jogo):
        return
    raiz = tk.Tk()
    app = App(raiz)
    raiz.mainloop()
    if app.volta:
        if trava:
            k.CloseHandle(trava)                 # sem isto o processo novo acharia que já existe um aberto
        inicio.recomecar()
