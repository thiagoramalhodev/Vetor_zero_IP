"""
meio que a nossa engine (ferramenta que faz o jogo rodar).
o run do jogo vai acontecer nessa pasta .py, aqui tudo o que foi
customizado/feito nas outras será organizado e executado.
"""

# IMPORTS DE OUTRAS PASTAS OU DE BIBLIOTECAS PYTHON.
import pygame as pg
import sys
from settings import LARGURA, ALTURA, FPS, COR_FUNDO
from player import Player
from levels import (Level1, SalaEsquerda, SalaDireita, SalaEsquerdaCima,
                    SalaEsquerdaBaixo, SalaDireitaCima, SalaDireitaBaixo)
from menu import MenuPrincipal
from colecionaveis import Sucata, Cura
from hud import HUD, TextoFlutuante
from minimapa import Minimapa
# ===================================================

pg.init()  # inicializa a biblioteca pygame.
larg_monitor, alt_monitor = pg.display.get_desktop_sizes()[0]
escala_inicial = max(1, min(int(larg_monitor * 0.9) //
                     LARGURA, int(alt_monitor * 0.85) // ALTURA))
tamanho_janela = (LARGURA * escala_inicial, ALTURA * escala_inicial)
janela = pg.display.set_mode(tamanho_janela, pg.RESIZABLE)
canvas = pg.Surface((LARGURA, ALTURA))  # jogo vai rolar visualmente aqui
tela_cheia = False
relogio = pg.time.Clock()  # relogio pra contar o tempo
pausado = False  # utilizado para freezar o jogo quando for minizado, pra n ficar rodando em segunda instância

# todas as salas do mapa, criadas uma vez só (assim cada sala guarda o seu estado,
# ex: inimigos derrotados continuam derrotados ao voltar).
salas = {
    "inicial": Level1(),
    "esquerda": SalaEsquerda(),
    "direita": SalaDireita(),
    "esquerda_cima": SalaEsquerdaCima(),
    "esquerda_baixo": SalaEsquerdaBaixo(),
    "direita_cima": SalaDireitaCima(),
    "direita_baixo": SalaDireitaBaixo(),
}
# minimapa montado a partir das salas (posições, plataformas e saídas reais)
# (precisa ficar DEPOIS do dicionário "salas", porque recebe ele como argumento)
minimapa = Minimapa(salas)
# lado por onde o player entra na sala nova, dado o lado por onde saiu da antiga
# (saiu pela esquerda -> entra pela direita; subiu pelo teto -> entra pelo chão)
LADO_OPOSTO = {"esquerda": "direita", "direita": "esquerda",
               "cima": "baixo", "baixo": "cima"}
sala_atual = "inicial"
levels = salas[sala_atual]  # sala onde o player está agora
# superfície do tamanho da sala: o mundo é desenhado aqui e depois a câmera
# recorta o pedaço visível para o canvas.
mundo = pg.Surface((levels.largura, levels.altura))
# posição da câmera dentro da sala (canto superior esquerdo da tela)
camera_x = 0
camera_y = 0
# cria um objeto da classe Player da pasta de player.py.
player = Player(50, 150)
menu = MenuPrincipal("Vetor Zero", ["Jogar", "Sair"])  # cria o menu
menu_pausa = MenuPrincipal("PAUSA", ["Continuar Jogando", "Sair"])
estado = "menu"  # começa no menu

# Lista com todas as sucatas que existem na fase agora.
# Cada Sucata(x, y) é um objeto novo, com seu próprio rect.
lista_sucatas = [
    Sucata(80, 180),    # em cima da plataforma 1
    Sucata(180, 130),   # em cima da plataforma 2
    Sucata(280, 80),    # em cima da plataforma 3 (a mais alta)
    Sucata(390, 145),   # em cima da plataforma 5
    Sucata(300, 238),   # no chão
]
# sucatas de cada sala (por enquanto só a sala inicial tem sucata)
sucatas_por_sala = {nome: [] for nome in salas}
sucatas_por_sala["inicial"] = lista_sucatas

# curas da fase, mesma ideia das sucatas (uma lista por sala)
lista_curas = [
    Cura(440, 242),  # fica no chão, perto da borda direita da sala inicial
]
curas_por_sala = {nome: [] for nome in salas}
curas_por_sala["inicial"] = lista_curas

# Contador de sucata que o jogador já pegou. Começa em 0.
# (Por enquanto coloquei aqui no main.py pra não mexer no player.py no momento.)
sucata_total = 0

lista_textos = []   # textos flutuantes que estão na tela agora

hud = HUD()  # cria o objeto HUD (a fonte é criada aqui dentro, uma vez só)


# cria o texto flutuante em cima do item que foi pego.
# se já tiver outro texto no mesmo lugar (ex: duas sucatas coladas),
# o novo texto sobe até não bater mais em ninguém
def criar_texto_flutuante(lista, item, fonte, largura_sala):
    novo_texto = TextoFlutuante(item.rect.centerx, item.rect.top - 8,
                                item.mensagem, item.cor, fonte, largura_sala)

    bater_texto = True
    while bater_texto:
        bater_texto = False
        for outro_texto in lista:
            if novo_texto.retangulo().colliderect(outro_texto.retangulo()):
                novo_texto.pos.y -= novo_texto.imagem.get_height()  # sobe uma linha
                bater_texto = True  # confere de novo, pode ter batido em outro

    lista.append(novo_texto)


# sequencia lógica da run do jogo: eventos -> atualização das lógicas -> desenhamento -> disposição do que foi desenhado.
while True:

    # dt é o delta time, extremamente importante: é o tempo que passou desde o último frame
    # importante para calcular quantidade de px / s, seja velocidade ou até mesmo aceleração
    # o relogio.tick(FPS) basicamente faz uma sincronização do jogo com os frames por segundo. Ele da um valor em ms
    # (ATENÇÃO: o tick só pode aparecer UMA vez por frame, senão o jogo fica lento)
    dt = relogio.tick(FPS) / 1000
    # evita que o retangulo bugue para fora da tela ao minimizar a janela ou sair da tela.
    dt = min(dt, 1 / 30)

    # pega todo tipo de evento que estiver rolando na tela. seja fechar, aperta tecla, clicar...
    for evento in pg.event.get():
        if evento.type == pg.QUIT:
            pg.quit()
            sys.exit()  # fecha a tela e a instância do jogo
        if evento.type == pg.WINDOWFOCUSLOST:
            pausado = True
        if evento.type == pg.WINDOWFOCUSGAINED:
            pausado = False
        if evento.type == pg.KEYDOWN and evento.key == pg.K_F11:
            tela_cheia = not tela_cheia
            if tela_cheia:
                janela = pg.display.set_mode((0, 0), pg.FULLSCREEN)
            else:
                janela = pg.display.set_mode(tamanho_janela, pg.RESIZABLE)

        if estado == "menu":
            acao = menu.processar_evento(evento)
            if acao == "Jogar":
                estado = "jogando"
            elif acao == "Sair":
                pg.quit()
                sys.exit()
        elif estado == "jogando":
            if evento.type == pg.KEYDOWN and evento.key == pg.K_ESCAPE:
                estado = "pausa"
                menu_pausa.indice = 0

        elif estado == "pausa":
            # CORRIGIDO: era "evento == pg.K_ESCAPE", o certo é "evento.key"
            if evento.type == pg.KEYDOWN and evento.key == pg.K_ESCAPE:
                estado = "jogando"
            acao = menu_pausa.processar_evento(evento)
            if acao == "Continuar Jogando":
                estado = "jogando"
            elif acao == "Sair":
                pg.quit()
                sys.exit()

    # --- ATUALIZAÇÃO ---
    # so atualiza os eventos do jogo enquanto o jogador estiver jogando de fato
    # (inimigos, sucatas e câmera também param quando a janela perde o foco)
    if not pausado and estado == "jogando":

        # --- PLAYER ---
        limite_esq, limite_dir = levels.limites_x()
        player.update(dt, levels.solidos, levels.plataformas,
                      limite_esq, limite_dir, levels.altura)
        
        # faixa de dano da barra de vida
        hud.update(dt, player.vida)

        # --- TRANSIÇÃO ENTRE SALAS ---
        lado = levels.saida_cruzada(player.rect)
        if lado is not None:
            sala_atual = levels.saidas[lado]
            levels = salas[sala_atual]
            lista_sucatas = sucatas_por_sala[sala_atual]
            lista_textos = []  # texto da sala antiga não vai para a nova
            mundo = pg.Surface((levels.largura, levels.altura))
            lado_entrada = LADO_OPOSTO[lado]
            x, y = levels.posicao_entrada(
                lado_entrada, player.rect.width, player.rect.height)
            player.spawn.update(x, y)  # respawn passa a ser a entrada da sala
            player.respawn()  # coloca o player na entrada, parado

        # --- INIMIGOS ---
        # gerenciador do ciclo de vida dos inimigos
        for inimigo in levels.inimigos[:]:
            inimigo.update(dt, levels.solidos, levels.plataformas,
                           player, levels.projeteis_inimigos)
            if not inimigo.vivo:
                # remove inimigo morto da lista de inimigos
                levels.inimigos.remove(inimigo)

        # --- COLETA DE SUCATA ---
        # Passa por cada sucata da lista, uma de cada vez.
        for sucata in lista_sucatas:
            # verifica se o jogador encostou no retângulo da sucata
            if player.rect.colliderect(sucata.rect):
                sucata.coletar()  # diz que a sucata foi coletada
                sucata_total += sucata.valor  # soma o valor da sucata ao contador
                # cria a mensagem flutuante um pouco acima do item
                criar_texto_flutuante(
                    lista_textos, sucata, hud.fonte, levels.largura)

        # lista nova das sucatas que ainda não foram coletadas
        nova_lista_sucatas = []
        for sucata in lista_sucatas:
            if not sucata.coletado:
                nova_lista_sucatas.append(sucata)
        lista_sucatas = nova_lista_sucatas
        sucatas_por_sala[sala_atual] = lista_sucatas

        lista_curas = curas_por_sala[sala_atual]
        # --- COLETA DE CURA ---
        for cura in lista_curas:
            # só pega o item de cura quando encostar, quando o player tá vivo e com a vida incompleta.
            # se a vida tá cheia o item fica lá esperando
            if (player.rect.colliderect(cura.rect) and player.vivo
                    and player.vida < player.vida_maxima):
                cura.coletar()
                player.curar(cura.valor)  # o curar() do player já não passa da vida máxima
                criar_texto_flutuante(
                    lista_textos, cura, hud.fonte, levels.largura)

        # lista nova só com as curas que não foram pegas
        nova_lista_curas = []
        for cura in lista_curas:
            if not cura.coletado:
                nova_lista_curas.append(cura)
        lista_curas = nova_lista_curas
        curas_por_sala[sala_atual] = lista_curas

        # --- TEXTOS FLUTUANTES ---
        for texto in lista_textos:
            texto.update(dt)

        # lista nova só com os textos que ainda não acabaram
        nova_lista_textos = []
        for texto in lista_textos:
            if not texto.acabou:
                nova_lista_textos.append(texto)
        lista_textos = nova_lista_textos

        # --- CÂMERA ---
        # centraliza no player e para nas bordas da sala (sem mostrar fora do mapa)
        camera_x = player.rect.centerx - LARGURA // 2
        camera_x = max(0, min(camera_x, levels.largura - LARGURA))
        camera_y = player.rect.centery - ALTURA // 2
        camera_y = max(0, min(camera_y, levels.altura - ALTURA))

    # --- DESENHO ---
    canvas.fill(COR_FUNDO)  # desenha essa cor base para toda a tela

    if estado == "menu":
        menu.draw(canvas)

    elif estado == "jogando":
        # o jogo é desenhado UMA vez só: tudo do mundo vai para a superfície da sala,
        # em coordenadas da sala
        mundo.fill(COR_FUNDO)
        levels.draw(mundo)  # criação do level na tela
        for sucata in lista_sucatas:  # desenha cada sucata que ainda não foi coletada
            sucata.draw(mundo)
        player.draw(mundo)  # criação do player na tela

        for cura in lista_curas:  # desenha as curas que ainda estão na sala
            cura.draw(mundo)
        for texto in lista_textos:  # texto por cima do player, ainda no mundo
            texto.draw(mundo)
        # a câmera recorta o pedaço visível da sala e cola no canvas
        canvas.blit(mundo, (-camera_x, -camera_y))
        # HUD por último, direto no canvas = fica fixo na tela, por cima de tudo
        hud.draw(canvas, sucata_total, player.vida, player.vida_maxima)
        # minimapa no canto superior direito; segurando Tab ele expande.
        mapa_expandido = pg.key.get_pressed()[pg.K_TAB]
        minimapa.draw(canvas, sala_atual, player.rect, mapa_expandido)

    elif estado == "pausa":
        menu_pausa.draw(canvas)

    # --- DISPOSIÇÃO NA TELA ---
    # escala o canvas para o tamanho da janela, mantendo a proporção
    jw, jh = janela.get_size()
    esc = max(1, min(jw // LARGURA, jh // ALTURA))
    w, h = LARGURA * esc, ALTURA * esc
    janela.fill((0, 0, 0))   # faixas pretas se sobrar espaço
    janela.blit(pg.transform.scale(canvas, (w, h)),
                ((jw - w) // 2, (jh - h) // 2))
    # o flip é o ÚLTIMO comando do loop, depois de copiar o canvas para a janela
    pg.display.flip()
