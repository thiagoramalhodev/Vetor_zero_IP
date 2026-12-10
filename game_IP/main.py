"""
meio que a nossa engine (ferramenta que faz o jogo rodar).
o run do jogo vai acontecer nessa pasta .py, aqui tudo o que foi
customizado/feito nas outras será organizado e executado.
"""

# IMPORTS DE OUTRAS PASTAS OU DE BIBLIOTECAS PYTHON.
from minimapa import Minimapa
from settings import (COR_TEXTO_DANO, TEMPO_TEXTO_DANO, VEL_TEXTO_DANO,
                      COR_TEXTO_CRITICO, TEMPO_TEXTO_CRITICO, VEL_TEXTO_CRITICO)
from inimigos import eventos_dano
from hud import HUD, TextoFlutuante, AvisoHabilidade
from colecionaveis import Sucata, Cura, Armadura, criar_gancho, criar_garras
from menu import MenuPrincipal
from mapa import Mapa, OPOSTO
from levels import (AreaInicial, Level1, SalaEsquerda, SalaDireita, SalaEsquerdaCima,
                    SalaEsquerdaBaixo, SalaDireitaCima, SalaDireitaBaixo, Galeria, Terracos,
                    Posto, Mirante, Passarela, Relicario, SalaMercador, TorreCentral,
                    salas_subsolo, CorredorGancho, Recanto, Poco, Arena)
from player import Player
from settings import (LARGURA, ALTURA, FPS, COR_FUNDO, MODO_DEV, COR_VOO,
                      ARMADURA_DURABILIDADE, COR_ARMADURA, MSG_ARMADURA_QUEBROU, HITSTOP_ESCALA)
import random
import pygame as pg
import os
import sys
from tela_slots import TelaSlots
import save
# no Windows com escala de tela (ex.: 125%), usa os pixels reais do monitor;
# sem isso o sistema amplia a janela de novo e a imagem fica borrada.
# (é só uma dica para o SDL; nos outros sistemas é ignorada)
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
# ===================================================

pg.init()  # inicializa a biblioteca pygame.
larg_monitor, alt_monitor = pg.display.get_desktop_sizes()[0]
escala_inicial = max(1, min(int(larg_monitor * 0.9) //
                     LARGURA, int(alt_monitor * 0.85) // ALTURA))
tamanho_janela = (LARGURA * escala_inicial, ALTURA *
                  escala_inicial)  # usado no modo janela (F11)


# tela cheia (padrão) ou janela redimensionável. F11 alterna entre as duas.
def abrir_janela(cheia):
    if cheia:
        return pg.display.set_mode((0, 0), pg.FULLSCREEN)
    return pg.display.set_mode(tamanho_janela, pg.RESIZABLE)


tela_cheia = True
janela = abrir_janela(tela_cheia)
# jogo vai rolar visualmente aqui (480 x 270)
canvas = pg.Surface((LARGURA, ALTURA))
# superfícies reaproveitadas na ampliação (uma por tamanho)
_quadros_escala = {}


pg.mixer.init()
PASTA_JOGO = os.path.dirname(os.path.abspath(__file__))


def caminho_som(nome):
    return os.path.join(PASTA_JOGO, "assets", "sons", nome)


som_navegar = pg.mixer.Sound(caminho_som("navegar.mp3"))
som_selecionar = pg.mixer.Sound(caminho_som("selecionar.mp3"))
som_tiro = pg.mixer.Sound(caminho_som("tiro.mp3"))
som_lamina = pg.mixer.Sound(caminho_som("lamina.mp3"))
musica_atual = None


def tocar_musica(caminho, volume=0.5):
    global musica_atual
    if musica_atual == caminho:
        return
    pg.mixer.music.load(caminho)
    pg.mixer.music.set_volume(volume)
    pg.mixer.music.play(-1)
    musica_atual = caminho

# amplia o canvas lógico para ocupar o máximo da janela sem distorcer (16:9).
# primeiro amplia por um número inteiro (pixels nítidos) e só o resto é
# suavizado; o que sobrar vira barra preta, centralizando a imagem.
# é a mesma apresentação para menu, jogo e pausa.


def apresentar(janela, canvas):
    jw, jh = janela.get_size()
    esc = min(jw / LARGURA, jh / ALTURA)
    w, h = max(1, round(LARGURA * esc)), max(1, round(ALTURA * esc))
    inteira = max(1, int(esc))
    tam_inteiro = (LARGURA * inteira, ALTURA * inteira)
    if tam_inteiro not in _quadros_escala:
        _quadros_escala[tam_inteiro] = pg.Surface(tam_inteiro, 0, canvas)
    imagem = pg.transform.scale(
        canvas, tam_inteiro, _quadros_escala[tam_inteiro])
    if (w, h) != tam_inteiro:
        if (w, h) not in _quadros_escala:
            _quadros_escala[w, h] = pg.Surface((w, h), 0, canvas)
        imagem = pg.transform.smoothscale(
            imagem, (w, h), _quadros_escala[w, h])
    janela.fill((0, 0, 0))  # barras pretas só no espaço que sobrar
    janela.blit(imagem, ((jw - w) // 2, (jh - h) // 2))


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

NOMES_SALAS = {
    "antecamara": "Antecâmara",
    "inicial": "Entrada da Masmorra",
    "torre_central": "Torre Central",
    "esquerda": "Ala Oeste",
    "direita": "Ala Leste",
    "esquerda_cima": "Ala Superior Oeste",
    "posto": "Posto",
    "mirante": "Mirante",
    "passarela": "Passarela",
    "relicario": "Relicário",
    "corredor_oeste": "Corredor Oeste",
    "recanto": "Recanto",
    "esquerda_baixo": "Ala Inferior Oeste",
    "mercador": "Sala do Mercador",
    "direita_cima": "Ala Superior Leste",
    "corredor_leste": "Corredor Leste",
    "poco": "Poço",
    "arena": "Arena",
    "direita_baixo": "Ala Inferior Leste",
    "galeria": "Galeria",
    "terracos": "Terraços",
    "cisterna": "Cisterna",
    "fenda": "Fenda",
    "abobada": "Abóbada",
    "santuario": "Santuário",
}

sala_atual = sala_spawn = "antecamara"
levels = salas[sala_atual]  # sala onde o player está agora
mapa = Mapa(salas, sala_atual)
superficies = {
    nome: pg.Surface((sala.largura, sala.altura)).convert()
    for nome, sala in salas.items()
}
player = Player(
    56, 215,
    som_tiro=som_tiro,
    som_lamina=som_lamina
)
menu = MenuPrincipal(
    "Vetor Zero", ["Jogar", "Sair"],
    logo="logo_vetor_zero.png")  # cria o menu
menu_pausa = MenuPrincipal(
    "PAUSA", ["Continuar Jogando", "Voltar ao menu principal", "Sair"],
    y_inicial=150, espaco=40, tamanho_opcao=40)  # sem logo  # sem logo
estado = "menu"  # começa no menu
tela_slots = TelaSlots(menu, NOMES_SALAS)
slot_atual = None  # qual save (1, 2 ou 3) está em uso # sem logo
estado = "menu"  # começa no menu
# itens de teste na tela inicial (antecâmara), tudo no chão perto de onde o player nasce.
# depois a gente espalha cada um pelas salas certas
# Sucata (moeda de troca)
sucatas_por_sala = {nome: [] for nome in salas}
sucatas_por_sala["antecamara"] = [
    Sucata(210, 234),
    Sucata(230, 234),  # coladinha na outra, pra testar os textos empilhando
    Sucata(260, 234),
]
lista_sucatas = sucatas_por_sala[sala_atual]

# cura (só é pega quando a vida não está cheia)
curas_por_sala = {nome: [] for nome in salas}
curas_por_sala["antecamara"] = [Cura(160, 234)]
lista_curas = curas_por_sala[sala_atual]

# armadura (só é pega quando o player está sem armadura).
# ela é mais alta (14 px), então o y sobe pra ela ficar em cima do chão (250)
armaduras_por_sala = {nome: [] for nome in salas}
armaduras_por_sala["antecamara"] = [Armadura(110, 234)]
lista_armaduras = armaduras_por_sala[sala_atual]

# itens de habilidade: cada um existe uma vez por partida (ao pegar, sai da lista;
# reabrir o jogo cria tudo de novo). A habilidade fica no player.
itens_por_sala = {nome: [] for nome in salas}
# gancho no tampo do pedestal do Relicário
pedestal = salas["relicario"].tampo
itens_por_sala["relicario"].append(
    criar_gancho(pedestal.centerx - 6, pedestal.top - 14))
# garras no tampo do pedestal do Santuário, no fim do subsolo
pedestal_garras = salas["santuario"].tampo
itens_por_sala["santuario"].append(
    criar_garras(pedestal_garras.centerx - 6, pedestal_garras.top - 14))
aviso_habilidade = None  # caixa com a instrução depois de pegar um item

# Contador de sucata que o jogador já pegou. Começa em 0.
# (Por enquanto coloquei aqui no main.py pra não mexer no player.py no momento.)
sucata_total = 0
tempo_jogado = 0.0  # segundos jogados no save atual
lista_textos = []
textos_dano = []

hud = HUD()  # cria o objeto HUD (a fonte é criada aqui dentro, uma vez só)
# minimapa montado a partir das salas (posições, plataformas e saídas reais)
minimapa = Minimapa(mapa)
tempo_hitstop = 0  # tempo restante da travada curta ao acertar golpe corpo a corpo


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


def salvar_jogo():
    if slot_atual is None:  # nenhum save escolhido, não há onde gravar
        return
    dados = {
        "sala": sala_spawn,
        "spawn_x": int(player.spawn.x),
        "spawn_y": int(player.spawn.y),
        "sucata": sucata_total,
        "vida": player.vida,
        "armadura": player.armadura,
        "tem_gancho": player.tem_gancho,
        "tem_garras": player.tem_garras,
        "tempo": tempo_jogado,
    }
    save.salvar(slot_atual, dados)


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
            janela = abrir_janela(tela_cheia)

        if estado == "menu":
            indice_antes = menu.indice
            acao = menu.processar_evento(evento)
            if menu.indice != indice_antes:
                som_navegar.play()
            if acao is not None:
                som_selecionar.play()
            if acao == "Jogar":
                tela_slots.atualizar()
                tela_slots.indice = 0
                estado = "slots"

            elif acao == "Sair":
                pg.quit()
                sys.exit()

        elif estado == "slots":
            indice_antes = tela_slots.indice
            resultado = tela_slots.processar_evento(evento)
            if tela_slots.indice != indice_antes:
                som_navegar.play()
            if resultado is not None:
                som_selecionar.play()
            if resultado == "voltar":
                estado = "menu"
            elif resultado is not None:
                slot_atual = resultado
                dados = save.carregar(slot_atual)
                if dados is not None:
                    # slot com save: restaura o progresso.
                    # .get(campo, padrão) usa o padrão se o campo não existir no arquivo
                    nome_sala = dados.get("sala", "antecamara")
                    if nome_sala not in salas:  # sala que não existe mais
                        nome_sala = "antecamara"
                    sala_spawn = sala_atual = nome_sala
                    levels = salas[sala_atual]
                    player.spawn.x = dados.get("spawn_x", player.spawn.x)
                    player.spawn.y = dados.get("spawn_y", player.spawn.y)
                    player.respawn()
                    sucata_total = dados.get("sucata", 0)
                    tempo_jogado = dados.get("tempo", 0.0)
                    player.vida = dados.get("vida", player.vida_maxima)
                    player.armadura = dados.get("armadura", 0)
                    player.tem_gancho = dados.get("tem_gancho", False)
                    player.tem_garras = dados.get("tem_garras", False)
                else:
                    # slot vazio: começa um jogo novo
                    sucata_total = 0
                    tempo_jogado = 0.0
                estado = "jogando"
        elif estado == "jogando":
            if evento.type == pg.KEYDOWN and evento.key == pg.K_ESCAPE:
                estado = "pausa"
                menu_pausa.indice = 0
            if evento.type == pg.MOUSEBUTTONDOWN and evento.button == 3:
                # garante clique direito rápido/toque de 2 dedos no touchpad
                player.lamina_clique_evento = True
            # voo de desenvolvimento: só existe quando o jogo foi iniciado com --dev
            if (MODO_DEV and evento.type == pg.KEYDOWN
                    and evento.key in (pg.K_0, pg.K_KP0)):
                player.alternar_voo()

        elif estado == "pausa":
            # CORRIGIDO: era "evento == pg.K_ESCAPE", o certo é "evento.key"
            if evento.type == pg.KEYDOWN and evento.key == pg.K_ESCAPE:
                estado = "jogando"
            indice_antes = menu_pausa.indice
            acao = menu_pausa.processar_evento(evento)
            if menu_pausa.indice != indice_antes:
                som_navegar.play()
            if acao is not None:
                som_selecionar.play()
            if acao == "Continuar Jogando":
                estado = "jogando"
            elif acao == "Voltar ao menu principal":
                salvar_jogo()
                slot_atual = None
                estado = "menu"
                menu.indice = 0
            elif acao == "Sair":
                salvar_jogo()
                pg.quit()
                sys.exit()
            elif acao == "Sair":
                pg.quit()
                sys.exit()

        # --- TRILHA SONORA: escolhe a música pelo estado atual ---
    if estado in ("menu", "slots", "pausa"):
        tocar_musica(caminho_som("menu.mp3"))
    elif estado == "jogando":
        if sala_atual == "arena":
            tocar_musica(caminho_som("arena.mp3"))
        else:
            tocar_musica(caminho_som("mapa.mp3"))

    # so atualiza os eventos do jogo enquanto o jogador estiver jogando de fato.
    dt_jogo = dt
    if not pausado and estado == "jogando":
        tempo_jogado += dt
        if tempo_hitstop > 0:
            dt_jogo = dt * HITSTOP_ESCALA  # cena quase congelada durante o hit stop
            tempo_hitstop = max(0, tempo_hitstop - dt)

        limite_esq, limite_dir = levels.limites_x()
        solidos, plataformas = mapa.colisoes(sala_atual)
        player.update(dt_jogo, solidos, plataformas, limite_esq, limite_dir,
                      ancoragens=levels.pontos_ancoragem(),
                      agarres=mapa.agarres(sala_atual), inimigos=levels.inimigos)

        if player.pedido_hitstop > 0:
            tempo_hitstop = max(tempo_hitstop, player.pedido_hitstop)
            player.pedido_hitstop = 0
            dt_jogo = dt * HITSTOP_ESCALA  # já aplica a travada no frame do impacto

        # faixa de dano da barra de vida
        hud.update(dt, player.vida)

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
            textos_dano.clear()
            eventos_dano.clear()
            player.soltar_gancho()  # a corda não atravessa para outra sala
            player.e_usado = True
            if lado in ("cima", "baixo"):
                player.transladar(*mapa.deslocamento(anterior, sala_atual))
            else:
                sala_spawn = sala_atual
                player.spawn.update(levels.posicao_entrada(
                    OPOSTO[lado], player.rect.width, player.rect.height))
                player.respawn()
            salvar_jogo()
    # --- ATUALIZAÇÃO (só roda enquanto está jogando) ---
    if estado == "jogando":
        # gerenciador do ciclo de vida dos inimigos
        for inimigo in levels.inimigos[:]:
            inimigo.update(dt_jogo, levels.solidos, levels.plataformas,
                           player, levels.projeteis_inimigos)
            if not inimigo.vivo:
                # remove inimigo morto da lista de inimigos
                levels.inimigos.remove(inimigo)
        for proj in levels.projeteis_inimigos:
            proj.update(dt_jogo, levels.solidos, player,
                        levels.largura, levels.altura)
        levels.projeteis_inimigos[:] = [
            p for p in levels.projeteis_inimigos if p.ativo]

        if player.respawn_pendente or player.rect.top > levels.altura + 200:
            if sala_atual != sala_spawn:
                lista_textos.clear()
                textos_dano.clear()
                eventos_dano.clear()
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
                # o curar() do player já não passa da vida máxima
                player.curar(cura.valor)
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

        # --- COLETA DOS ITENS DE HABILIDADE (gancho e garras) ---
        for item in itens_por_sala[sala_atual]:
            item.update(dt)
            if player.vivo and player.rect.colliderect(item.rect):
                item.coletar()
                if item.habilidade == "gancho":
                    player.tem_gancho = True
                else:
                    player.tem_garras = True
                # confirmação + instrução numa caixa fixa (sem texto flutuante repetido)
                aviso_habilidade = AvisoHabilidade(
                    hud.fonte, item.mensagem, item.dica, item.cor)
        itens_por_sala[sala_atual] = [
            i for i in itens_por_sala[sala_atual] if not i.coletado]
        if aviso_habilidade is not None:
            aviso_habilidade.update(dt)
            if aviso_habilidade.acabou:
                aviso_habilidade = None

        # --- TEXTOS FLUTUANTES ---
        for texto in lista_textos:
            texto.update(dt)

        # lista nova só com os textos que ainda não acabaram
        nova_lista_textos = []
        for texto in lista_textos:
            if not texto.acabou:
                nova_lista_textos.append(texto)
        lista_textos = nova_lista_textos

 # --- NÚMEROS DE DANO ---
        # transforma os eventos que os inimigos registraram em textos flutuantes
        for x, y, valor, critico in eventos_dano:
            if critico:
                textos_dano.append(TextoFlutuante(
                    x + random.randint(-6, 6), y -
                    6, f"{valor}!", COR_TEXTO_CRITICO,
                    hud.fonte_critico, levels.largura,
                    TEMPO_TEXTO_CRITICO, VEL_TEXTO_CRITICO))
            else:
                textos_dano.append(TextoFlutuante(
                    x + random.randint(-6, 6), y, str(valor), COR_TEXTO_DANO,
                    hud.fonte, levels.largura,
                    TEMPO_TEXTO_DANO, VEL_TEXTO_DANO))
        eventos_dano.clear()

        for texto in textos_dano:
            texto.update(dt)
        textos_dano[:] = [t for t in textos_dano if not t.acabou]

        # --- CÂMERA ---
        camera = mapa.camera(sala_atual, player.rect)

    # --- DESENHO ---
    canvas.fill(COR_FUNDO)  # desenha essa cor base para toda a tela

    if estado == "menu":
        menu.draw(canvas)
    elif estado == "slots":
        tela_slots.draw(canvas)
    elif estado == "jogando":
        visiveis = [sala_atual, *
                    (nome for _, nome in mapa.vizinhas_verticais(sala_atual))]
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
                for item in itens_por_sala[nome]:
                    item.draw(mundo)
                canvas.blit(
                    mundo, (limites.x - camera.x, limites.y - camera.y))
        ox, oy = mapa.origens[sala_atual]
        deslocamento = (ox - camera.x, oy - camera.y)
        player.draw(canvas, deslocamento)
        for texto in lista_textos:
            texto.draw(canvas, deslocamento)
        for texto in textos_dano:
            texto.draw(canvas, deslocamento)
        # HUD direto no canvas = fica fixo na tela, por cima do mundo
        hud.draw(canvas, sucata_total, player.vida, player.vida_maxima,
                 player.armadura, ARMADURA_DURABILIDADE)
        nome_sala = NOMES_SALAS.get(
            sala_atual, sala_atual.replace("_", " ").title())
        hud.desenhar_nome_sala(canvas, nome_sala)
        # minimapa no canto superior direito; segurando Tab ele expande.
        # só muda o desenho: o jogo continua rodando e respondendo aos controles.
        mapa_expandido = pg.key.get_pressed()[pg.K_TAB]
        minimapa.draw(canvas, sala_atual, player.rect, mapa_expandido)
        if player.voando:
            aviso = hud.fonte.render("VOO (0)", False, COR_VOO)
            canvas.blit(aviso, (6, ALTURA - 6 - aviso.get_height()))
        if aviso_habilidade is not None:
            aviso_habilidade.draw(canvas)
    elif estado == "pausa":
        menu_pausa.draw(canvas)
    apresentar(janela, canvas)
    pg.display.flip()
