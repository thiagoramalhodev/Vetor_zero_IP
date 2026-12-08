"""
meio que a nossa engine (ferramenta que faz o jogo rodar).
o run do jogo vai acontecer nessa pasta .py, aqui tudo o que foi
customizado/feito nas outras será organizado e executado.
"""

# IMPORTS DE OUTRAS PASTAS OU DE BIBLIOTECAS PYTHON.
import pygame as pg
import sys
from settings import (LARGURA, ALTURA, FPS, COR_FUNDO, MODO_DEV, COR_VOO, ARMADURA_DURABILIDADE, COR_ARMADURA, MSG_ARMADURA_QUEBROU)
from player import Player
from levels import (AreaInicial, Level1, SalaEsquerda, SalaDireita, SalaEsquerdaCima,
                    SalaEsquerdaBaixo, SalaDireitaCima, SalaDireitaBaixo, Galeria, Terracos,
                    Posto, Mirante, Passarela, Relicario, SalaMercador, TorreCentral,
                    salas_subsolo, CorredorGancho, Recanto, Poco, Arena)
from mapa import Mapa, OPOSTO
from menu import MenuPrincipal
from colecionaveis import Sucata, Cura, Armadura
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
    "antecamara": AreaInicial(),
    "inicial": Level1(),
    "torre_central": TorreCentral(),
    "esquerda": SalaEsquerda(),
    "direita": SalaDireita(),
    "esquerda_cima": SalaEsquerdaCima(),
    "posto": Posto(),
    "mirante": Mirante(),
    "passarela": Passarela(),
    "relicario": Relicario(),
    # ramo esquerdo: esquerda_cima -> corredor oeste -> recanto
    "corredor_oeste": CorredorGancho({"direita": "esquerda_cima", "esquerda": "recanto"}),
    "recanto": Recanto(),
    "esquerda_baixo": SalaEsquerdaBaixo(),
    "mercador": SalaMercador(),
    "direita_cima": SalaDireitaCima(),
    # ramo superior direito: direita_cima -> corredor leste -> poço -> arena
    "corredor_leste": CorredorGancho({"esquerda": "direita_cima", "direita": "poco"}),
    "poco": Poco(),
    "arena": Arena(),
    "direita_baixo": SalaDireitaBaixo(),
    "galeria": Galeria(),
    "terracos": Terracos(),
    **salas_subsolo(),
}
sala_atual = sala_spawn = "antecamara"
levels = salas[sala_atual]  # sala onde o player está agora
mapa = Mapa(salas, sala_atual)
superficies = {
    nome: pg.Surface((sala.largura, sala.altura)).convert()
    for nome, sala in salas.items()
}
player = Player(56, 215)
menu = MenuPrincipal("Vetor Zero", ["Jogar", "Sair"])  # cria o menu
menu_pausa = MenuPrincipal("PAUSA", ["Continuar Jogando", "Sair"])
estado = "menu"  # começa no menu

# itens de teste na tela inicial (antecâmara), tudo no chão perto de onde o player nasce.
# depois a gente espalha cada um pelas salas certas
# Sucata (moeda de troca)
sucatas_por_sala = {nome: [] for nome in salas}
sucatas_por_sala["antecamara"] = [
    Sucata(210, 242),
    Sucata(230, 242),  # coladinha na outra, pra testar os textos empilhando
    Sucata(260, 242),
]
lista_sucatas = sucatas_por_sala[sala_atual]

# cura (só é pega quando a vida não está cheia)
curas_por_sala = {nome: [] for nome in salas}
curas_por_sala["antecamara"] = [Cura(160, 242)]
lista_curas = curas_por_sala[sala_atual]

# armadura (só é pega quando o player está sem armadura).
# ela é mais alta (14 px), então o y sobe pra ela ficar em cima do chão (250)
armaduras_por_sala = {nome: [] for nome in salas}
armaduras_por_sala["antecamara"] = [Armadura(110, 236)]
lista_armaduras = armaduras_por_sala[sala_atual]

# Contador de sucata que o jogador já pegou. Começa em 0.
# (Por enquanto coloquei aqui no main.py pra não mexer no player.py no momento.)
sucata_total = 0
lista_textos = []

hud = HUD()  # cria o objeto HUD (a fonte é criada aqui dentro, uma vez só)
# minimapa montado a partir das salas (posições, plataformas e saídas reais)
minimapa = Minimapa(mapa)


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
    dt = relogio.tick(FPS) / 1000

    # sequencia lógica da run do jogo: eventos -> atualização das lógicas -> desenhamento -> disposição do que foi desenhado.

    # dt é o delta time, extremamente importante: é o tempo que passou desde o último frame

    # origin/criacao-de-inimigos-base
    # importante para calcular quantidade de px / s, seja velocidade ou até mesmo aceleração
    # o relogio.tick(FPS) basicamente faz uma sincronização do jogo com os frames por segundo. Ele da um valor em ms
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
            # voo de desenvolvimento: só existe quando o jogo foi iniciado com --dev
            if (MODO_DEV and evento.type == pg.KEYDOWN
                    and evento.key in (pg.K_0, pg.K_KP0)):
                player.alternar_voo()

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

    # so atualiza os eventos do jogo enquanto o jogador estiver jogando de fato.
    if not pausado and estado == "jogando":
        limite_esq, limite_dir = levels.limites_x()
        solidos, plataformas = mapa.colisoes(sala_atual)
        player.update(dt, solidos, plataformas, limite_esq, limite_dir,
                      inimigos=levels.inimigos)  # inimigos: para as balas do player acertarem

        # faixa de dano da barra de vida
        hud.update(dt, player.vida)

        # TESTE TEMPORÁRIO: aperta K pra tomar dano (apagar depois)
        if pg.key.get_pressed()[pg.K_k]:
            player.receber_dano(10)

        # quando a armadura quebra, o player avisa e a gente mostra o texto em cima dele
        if player.armadura_quebrou:
            player.armadura_quebrou = False
            lista_textos.append(TextoFlutuante(
                player.rect.centerx, player.rect.top - 8,
                MSG_ARMADURA_QUEBROU, COR_ARMADURA, hud.fonte, levels.largura))
            
        # --- TRANSIÇÃO ENTRE SALAS ---
        lado = levels.saida_cruzada(player.rect)
        if lado is not None:
            anterior = sala_atual
            sala_atual = levels.saidas[lado]
            levels = salas[sala_atual]
            lista_textos.clear()
            if lado in ("cima", "baixo"):
                player.transladar(*mapa.deslocamento(anterior, sala_atual))
            else:
                sala_spawn = sala_atual
                player.spawn.update(levels.posicao_entrada(
                    OPOSTO[lado], player.rect.width, player.rect.height))
                player.respawn()

    # --- ATUALIZAÇÃO (só roda enquanto está jogando) ---
    if estado == "jogando":
        # gerenciador do ciclo de vida dos inimigos
        for inimigo in levels.inimigos[:]:
            inimigo.update(dt, levels.solidos, levels.plataformas,
                           player, levels.projeteis_inimigos)
            if not inimigo.vivo:
                # remove inimigo morto da lista de inimigos
                levels.inimigos.remove(inimigo)

        if player.respawn_pendente or player.rect.top > levels.altura + 200:
            if sala_atual != sala_spawn:
                lista_textos.clear()
            sala_atual = sala_spawn
            levels = salas[sala_atual]
            player.respawn()
        lista_sucatas = sucatas_por_sala[sala_atual]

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

        lista_armaduras = armaduras_por_sala[sala_atual]
        # --- COLETA DE ARMADURA ---
        for armadura in lista_armaduras:
            # só pega quando encostar, com o player vivo e sem a durabilidade cheia.
            # se já tá com armadura o item fica lá esperando
            if (player.rect.colliderect(armadura.rect) and player.vivo
                    and player.armadura < armadura.valor):
                armadura.coletar()
                player.equipar_armadura(armadura.valor)
                criar_texto_flutuante(
                    lista_textos, armadura, hud.fonte, levels.largura)

        # lista nova só com as armaduras que não foram pegas
        nova_lista_armaduras = []
        for armadura in lista_armaduras:
            if not armadura.coletado:
                nova_lista_armaduras.append(armadura)
        lista_armaduras = nova_lista_armaduras
        armaduras_por_sala[sala_atual] = lista_armaduras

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
        camera = mapa.camera(sala_atual, player.rect)

    # --- DESENHO ---
    canvas.fill(COR_FUNDO)  # desenha essa cor base para toda a tela

    if estado == "menu":
        menu.draw(canvas)
    elif estado == "jogando":
        visiveis = [sala_atual, *(nome for _, nome in mapa.vizinhas_verticais(sala_atual))]
        for nome in visiveis:
            limites = mapa.limites_salas[nome]
            if limites.colliderect(camera):
                mundo = superficies[nome]
                mundo.fill(COR_FUNDO)
                salas[nome].draw(mundo)
                for sucata in sucatas_por_sala[nome]:
                    sucata.draw(mundo)
                for cura in curas_por_sala[nome]:
                    cura.draw(mundo)
                for armadura in armaduras_por_sala[nome]:
                    armadura.draw(mundo)
                canvas.blit(mundo, (limites.x - camera.x, limites.y - camera.y))
        ox, oy = mapa.origens[sala_atual]
        deslocamento = (ox - camera.x, oy - camera.y)
        player.draw(canvas, deslocamento)
        for texto in lista_textos:
            texto.draw(canvas, deslocamento)
        # HUD direto no canvas = fica fixo na tela, por cima do mundo
        hud.draw(canvas, sucata_total, player.vida, player.vida_maxima, player.armadura, ARMADURA_DURABILIDADE)
        # minimapa no canto superior direito; segurando Tab ele expande.
        # só muda o desenho: o jogo continua rodando e respondendo aos controles.
        mapa_expandido = pg.key.get_pressed()[pg.K_TAB]
        minimapa.draw(canvas, sala_atual, player.rect, mapa_expandido)
        if player.voando:
            aviso = hud.fonte.render("VOO (0)", False, COR_VOO)
            canvas.blit(aviso, (6, ALTURA - 6 - aviso.get_height()))
    elif estado == "pausa":
        menu_pausa.draw(canvas)
    jw, jh = janela.get_size()
    esc = max(1, min(jw // LARGURA, jh // ALTURA))
    w, h = LARGURA * esc, ALTURA * esc
    janela.fill((0, 0, 0))   # faixas pretas se sobrar espaço
    janela.blit(pg.transform.scale(canvas, (w, h)),
                ((jw - w) // 2, (jh - h) // 2))
    pg.display.flip()
