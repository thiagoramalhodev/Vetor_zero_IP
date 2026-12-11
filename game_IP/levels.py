import pygame as pg
import tema
from settings import (LARGURA, ALTURA, COR_CHAO, COR_PLATAFORMA,
                      LARGURA_SALA_LATERAL, MARGEM_ENTRADA, ALTURA_CHAO,
                      ESPESSURA_PAREDE, ALTURA_PORTA, COR_ANCORAGEM, COR_AGARRE)
from inimigos import Patrulheiro, Atirador, Bombardeiro, Cacador, Kamikaze, Chefao

P = ESPESSURA_PAREDE  # apelido curto, usado muito nos layouts abaixo
ABERTURA_TORRE_CENTRAL = (LARGURA // 2 - 48, LARGURA // 2 + 48)


# Classe base de todas as salas do mapa.
# Cada sala tem a sua largura e altura (podem ser maiores que a tela, e aí a
# câmera rola), seus sólidos, plataformas, inimigos e as saídas para outras salas.
class Sala:
    # paredes marcadas onde as garras prendem (as salas que têm sobrescrevem)
    paredes_agarre = ()

    def __init__(self, largura, solidos, plataformas, inimigos, saidas,
                 altura=ALTURA):
        self.largura = largura
        self.altura = altura
        self.solidos = solidos  # estruturas que não são possíveis de atravessar
        self.plataformas = plataformas  # atravessáveis de lado e por baixo
        self.inimigos = inimigos
        self.projeteis_inimigos = []  # util para inimigos atiradores futuramente
        # saidas: {"esquerda"/"direita"/"cima"/"baixo": nome_da_sala}
        # um lado que não está no dicionário é fechado.
        self.saidas = saidas
        # os inimigos ficam presos dentro da largura da sala (e não da tela)
        for inimigo in self.inimigos:
            inimigo.largura_mapa = self.largura
            inimigo.altura_mapa = self.altura  # o laser do atirador usa a altura real da sala

    # limites horizontais do player nesta sala.
    # se o lado tem saída, o player pode passar da borda para atravessá-la.
    def limites_x(self):
        esq = -MARGEM_ENTRADA if "esquerda" in self.saidas else 0
        dir = self.largura + MARGEM_ENTRADA if "direita" in self.saidas else self.largura
        return esq, dir

    # retorna o lado da saída que o player cruzou ou None.
    # O centro cruza a mesma divisa na subida e na descida.
    def saida_cruzada(self, rect):
        if "esquerda" in self.saidas and rect.centerx < 0:
            return "esquerda"
        if "direita" in self.saidas and rect.centerx >= self.largura:
            return "direita"
        if "cima" in self.saidas and rect.centery < 0:
            return "cima"
        if "baixo" in self.saidas and rect.centery >= self.altura:
            return "baixo"
        return None

    # posição (x, y) do player ao entrar pelo lado indicado.
    def posicao_entrada(self, lado, larg_player, alt_player):
        y = self.altura - ALTURA_CHAO - alt_player  # em pé no chão da borda
        if lado == "esquerda":
            return MARGEM_ENTRADA, y
        return self.largura - MARGEM_ENTRADA - larg_player, y

    # pontos (x, y) onde o gancho pode prender nesta sala
    def pontos_ancoragem(self):
        return []

    def draw(self, tela):
        tema.desenhar_fundo(tela, self)
        tema.desenhar_solidos(tela, self)
        for p in self.plataformas:
            tema.desenhar_plataforma(tela, p)
        for inimigo in self.inimigos:
            inimigo.draw(tela)
        for proj in self.projeteis_inimigos:
            proj.draw(tela)

    # faixa com ranhuras na face interna de cada parede marcada (escalável)
    def desenhar_agarres(self, tela):
        for parede in self.paredes_agarre:
            interna_direita = parede.centerx < self.largura / 2
            x = parede.right - 3 if interna_direita else parede.left
            pg.draw.rect(tela, COR_AGARRE, (x, parede.top, 3, parede.height))
            ranhura_x = parede.right - 6 if interna_direita else parede.left + 3
            for y in range(parede.top + 6, parede.bottom - 2, 12):
                pg.draw.line(tela, COR_AGARRE, (ranhura_x, y), (ranhura_x + 2, y + 3))


class AreaInicial(Sala):
    def __init__(self):
        chao = ALTURA - ALTURA_CHAO
        super().__init__(
            largura=LARGURA,
            solidos=[
                pg.Rect(0, 0, LARGURA, P),
                pg.Rect(0, 0, P, chao),
                pg.Rect(0, chao, LARGURA, ALTURA_CHAO),
                pg.Rect(310, 0, LARGURA - 310, chao - ALTURA_PORTA),
                pg.Rect(286, chao - ALTURA_PORTA - 20, 24, 20),
            ],
            plataformas=[],
            inimigos=[],
            saidas={"direita": "esquerda"},
        )


# Sala central, com saídas para os dois lados.
class Level1(Sala):
    def __init__(self):
        inicio, fim = ABERTURA_TORRE_CENTRAL
        # Prolonga a parede esquerda da torre até os apoios da sala central.
        parede_escalavel = pg.Rect(inicio - P, 0, P, 104)
        self.paredes_agarre = [parede_escalavel]
        super().__init__(
            largura=LARGURA,
            solidos=[
                pg.Rect(0, ALTURA - ALTURA_CHAO, LARGURA, ALTURA_CHAO),
                pg.Rect(0, 0, P, ALTURA - ALTURA_CHAO - ALTURA_PORTA),
                pg.Rect(LARGURA - P, 0, P, ALTURA - ALTURA_CHAO - ALTURA_PORTA),
                pg.Rect(0, 0, inicio, P),
                pg.Rect(fim, 0, LARGURA - fim, P),
                parede_escalavel,
            ],
            plataformas=[  # apoios para alcançar as sucatas existentes
                pg.Rect(50, 200, 175, 8),
                pg.Rect(150, 150, 285, 8),
                pg.Rect(250, 100, 75, 8),
                pg.Rect(223, 52, 47, 8),  # apoio de salto sob a abertura
            ],
            inimigos=[
                Patrulheiro(195, 170),
                Patrulheiro(300, 220),
                Bombardeiro(380, 60),
                ],
            saidas={"esquerda": "esquerda", "direita": "direita", "cima": "torre_central"},
        )

    def draw(self, tela):
        super().draw(tela)
        self.desenhar_agarres(tela)


class TorreCentral(Sala):
    def __init__(self):
        inicio, fim = ABERTURA_TORRE_CENTRAL
        largura, altura = fim - inicio + 2 * P, 400
        parede_esq = pg.Rect(0, 0, P, altura)
        parede_dir = pg.Rect(largura - P, 0, P, altura)
        # as faces internas das duas paredes são escaláveis com as garras
        self.paredes_agarre = [parede_esq, parede_dir]
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, 0, largura, P),
                parede_esq,
                parede_dir,
            ],
            plataformas=[pg.Rect(P, 68, largura - 2 * P - 26, 8)],
            inimigos=[Bombardeiro(52, 220)],  # pressão durante a escalada
            saidas={"baixo": "inicial"},
        )

    def draw(self, tela):
        super().draw(tela)
        self.desenhar_agarres(tela)


# ============================================================================
# SALA GRANDE DA ESQUERDA (1440 x 540)
# Porta para a sala inicial embaixo, à direita. Buraco no chão no meio da sala.
# No canto esquerdo, uma torre de plataformas em zigue-zague sobe até a
# abertura do teto (x 205..265).
# ============================================================================
class SalaEsquerda(Sala):
    def __init__(self):
        L, H = LARGURA_SALA_LATERAL, 2 * ALTURA
        chao = H - ALTURA_CHAO  # y do topo do chão (520)
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, 900, ALTURA_CHAO),  # chão (buraco em x 900..960)
                pg.Rect(960, chao, L - 960, ALTURA_CHAO),
                pg.Rect(0, 0, 205, P),  # teto (abertura em x 205..265)
                pg.Rect(265, 0, L - 265, P),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),
                pg.Rect(P, chao - ALTURA_PORTA - 24, 56, 24),
                pg.Rect(L - P, 0, P, chao - ALTURA_PORTA),  # parede direita com porta embaixo
                pg.Rect(1200, chao - 30, 40, 30),  # obstáculo baixo no chão
            ],
            plataformas=[
                pg.Rect(560, 470, 80, 8),
                pg.Rect(450, 420, 80, 8),
                pg.Rect(560, 370, 80, 8),
                pg.Rect(450, 320, 80, 8),
                pg.Rect(340, 270, 80, 8),
                pg.Rect(230, 220, 80, 8),
                pg.Rect(230, 170, 100, 8),
                pg.Rect(320, 120, 80, 8),
                pg.Rect(190, 72, 185, 8),
                pg.Rect(227, 24, 16, 8),  # deixa espaço para sair pelas bordas
            ],
            inimigos=[
                Cacador(420, chao - 30),
                Bombardeiro(700, 330),
                Patrulheiro(1050, chao - 30),
                Atirador(1210, chao - 60, alcance=220),  # em cima do obstáculo baixo
                Kamikaze(650, chao - 14),   # logo na base da torre de plataformas
                Kamikaze(1130, chao - 14),  # entre o patrulheiro e o atirador
                Bombardeiro(260, 130),      # sobrevoa o topo da torre em zigue-zague
            ],
            saidas={"esquerda": "antecamara", "direita": "inicial", "cima": "esquerda_cima",
                    "baixo": "esquerda_baixo"},
        )


# Sala acima da sala esquerda (960 x 270): só rolagem horizontal.
# O buraco no chão volta à sala esquerda. A porta à direita leva ao posto
# e a porta à esquerda leva ao corredor oeste.
class SalaEsquerdaCima(Sala):
    def __init__(self):
        L, H = 2 * LARGURA, ALTURA
        chao = H - ALTURA_CHAO
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, 300, ALTURA_CHAO),  # chão (buraco em x 300..360)
                pg.Rect(360, chao, L - 360, ALTURA_CHAO),
                pg.Rect(0, 0, L, P),  # teto
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),  # paredes (porta para o corredor oeste)
                pg.Rect(L - P, 0, P, chao - ALTURA_PORTA),
            ],
            plataformas=[],
            inimigos=[
                Patrulheiro(450, chao - 30),
                Atirador(650, 130, alcance=260),
                Bombardeiro(820, 100),
                Kamikaze(200, chao - 14),  # antes do buraco, de olho em quem vem do corredor oeste
                Kamikaze(760, chao - 14),  # combina com o bombardeiro perto da porta do posto
            ],
            saidas={"baixo": "esquerda", "direita": "posto", "esquerda": "corredor_oeste"},
        )


class Posto(Sala):
    def __init__(self):
        largura, altura = 630, ALTURA
        chao = altura - ALTURA_CHAO
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, chao, largura, ALTURA_CHAO),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, 0, 450, P),
                pg.Rect(522, 0, largura - 522, P),
            ],
            plataformas=[
                pg.Rect(70, 210, 115, 8),
                pg.Rect(248, 202, 150, 8),
                pg.Rect(330, 154, 122, 8),
                pg.Rect(405, 106, 119, 8),
                pg.Rect(433, 60, 118, 8),
                pg.Rect(472, 24, 28, 8),
            ],
            inimigos=[], saidas={"esquerda": "esquerda_cima", "cima": "mirante"},
        )


class Mirante(Sala):
    def __init__(self):
        largura, altura = 620, ALTURA
        chao = altura - ALTURA_CHAO
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, chao, 410, ALTURA_CHAO),
                pg.Rect(482, chao, largura - 482, ALTURA_CHAO),
                pg.Rect(0, 0, largura, P),
                pg.Rect(0, 0, P, chao),
                pg.Rect(largura - P, 0, P, chao - ALTURA_PORTA),
            ],
            plataformas=[pg.Rect(100, 208, 150, 8), pg.Rect(235, 162, 105, 8)],
            inimigos=[Patrulheiro(130, 178), Bombardeiro(300, 110),
                      Kamikaze(550, chao - 14)],  # espera do outro lado do buraco
            saidas={"baixo": "posto", "direita": "passarela"},
        )


class Passarela(Sala):
    def __init__(self):
        largura, altura = 860, 300
        chao = altura - ALTURA_CHAO
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, chao, largura, ALTURA_CHAO),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, 0, 680, P),
                pg.Rect(752, 0, largura - 752, P),
            ],
            plataformas=[
                pg.Rect(130, 235, 170, 8),
                pg.Rect(315, 192, 145, 8),
                pg.Rect(475, 148, 125, 8),
                pg.Rect(555, 232, 135, 8),
                pg.Rect(610, 184, 125, 8),
                pg.Rect(638, 136, 120, 8),
                pg.Rect(665, 88, 115, 8),
                pg.Rect(660, 54, 120, 8),
                pg.Rect(702, 24, 28, 8),
            ],
            inimigos=[
                Patrulheiro(220, chao - 30),
                Atirador(420, chao - 30),
                Bombardeiro(540, 90),
                Kamikaze(620, chao - 14),  # sob as plataformas da subida
                Cacador(780, chao - 30),   # guarda a base da subida final
                ], 
            saidas={"esquerda": "mirante", "cima": "relicario"},
        )


class Relicario(Sala):
    def __init__(self):
        largura, altura = 840, ALTURA
        chao = altura - ALTURA_CHAO
        self.tampo = pg.Rect(278, chao - 38, 124, 9)
        corpo = pg.Rect(304, chao - 29, 72, 17)
        self.base = pg.Rect(288, chao - 12, 104, 12)
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, chao, 580, ALTURA_CHAO),
                pg.Rect(652, chao, largura - 652, ALTURA_CHAO),
                pg.Rect(0, 0, largura, P),
                pg.Rect(0, 0, P, chao),
                pg.Rect(largura - P, 0, P, chao),
                self.tampo, corpo, self.base,
            ],
            plataformas=[pg.Rect(713, 206, 83, 8)],
            inimigos=[
                Cacador(430, chao - 30),   # guardião do relicário
                Kamikaze(780, chao - 14),  # do outro lado do buraco
            ],
            saidas={"baixo": "passarela"},
        )

    def draw(self, tela):
        super().draw(tela)
        pg.draw.rect(tela, COR_PLATAFORMA, self.tampo)
        pg.draw.rect(tela, COR_PLATAFORMA, self.base, 2)


# Sala abaixo da sala esquerda (480 x 540): só rolagem vertical.
# Chega-se pela abertura do teto (x 200..260) e volta-se subindo pelas
# plataformas alternadas em duas colunas.
class SalaEsquerdaBaixo(Sala):
    def __init__(self):
        L, H = LARGURA, 2 * ALTURA
        chao = H - ALTURA_CHAO
        A, B = 100, 240  # x das duas colunas de plataformas
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, L, ALTURA_CHAO),  # chão
                pg.Rect(0, 0, 200, P),  # teto (abertura em x 200..260)
                pg.Rect(260, 0, L - 260, P),
                pg.Rect(0, 0, P, chao),  # paredes
                pg.Rect(L - P, 0, P, chao - ALTURA_PORTA),
            ],
            plataformas=[
                pg.Rect(B, 470, 100, 8),
                pg.Rect(A, 420, 120, 8),
                pg.Rect(B, 370, 100, 8),
                pg.Rect(A, 320, 120, 8),
                pg.Rect(B, 270, 100, 8),
                pg.Rect(A, 220, 120, 8),
                pg.Rect(B, 170, 100, 8),
                pg.Rect(A, 120, 145, 8),
                pg.Rect(190, 72, 115, 8),
                pg.Rect(222, 24, 16, 8),
            ],
            inimigos=[Patrulheiro(150, chao - 30), Bombardeiro(380, 330),
                      Kamikaze(300, chao - 14),  # no chão, a caminho do mercador
                      Patrulheiro(130, 290)],    # em cima da plataforma, atrapalhando a subida
            saidas={"cima": "esquerda", "direita": "mercador"},
        )


class SalaMercador(Sala):
    def __init__(self):
        largura = 320
        chao = ALTURA - ALTURA_CHAO
        self.nicho = pg.Rect(178, chao - 125, 92, 79)
        self.balcao = pg.Rect(162, chao - 46, 124, 46)
        super().__init__(
            largura=largura,
            solidos=[
                pg.Rect(0, 0, largura, P),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, chao, largura, ALTURA_CHAO),
            ],
            plataformas=[], inimigos=[], saidas={"esquerda": "esquerda_baixo"},
        )

    def draw(self, tela):
        super().draw(tela)


# ============================================================================
# SALA GRANDE DA DIREITA (1440 x 405)
# Porta para a sala inicial embaixo, à esquerda. Buraco no chão perto da porta.
# O corredor passa sob a escada que sobe até a abertura no teto (x 1240..1300).
# ============================================================================
class SalaDireita(Sala):
    def __init__(self):
        L, H = LARGURA_SALA_LATERAL, ALTURA + ALTURA // 2
        chao = H - ALTURA_CHAO  # y do topo do chão (385)
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, 380, ALTURA_CHAO),  # chão (buraco em x 380..450)
                pg.Rect(450, chao, L - 450, ALTURA_CHAO),
                pg.Rect(0, 0, 1240, P),  # teto (abertura em x 1240..1300)
                pg.Rect(1300, 0, L - 1300, P),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),  # parede esquerda com porta embaixo
                pg.Rect(L - P, 0, P, chao - ALTURA_PORTA),
            ],
            plataformas=[
                pg.Rect(560, 339, 140, 8),
                pg.Rect(740, 293, 120, 8),
                pg.Rect(885, 247, 115, 8),
                pg.Rect(1020, 201, 100, 8),
                pg.Rect(1160, 155, 100, 8),
                pg.Rect(1060, 109, 80, 8),
                pg.Rect(1150, 67, 150, 8),
                pg.Rect(1262, 24, 16, 8),
            ],
            inimigos=[
                Cacador(620, chao - 30),
                Atirador(1000, chao - 30, cadencia=1.5),
                Bombardeiro(850, 140),
                Patrulheiro(1170, 37),  # na plataforma (1150, 67), guardando a subida
                Kamikaze(300, chao - 14),   # antes do buraco da entrada
                Kamikaze(1130, chao - 14),  # sob a escada, perto do atirador
            ],
            saidas={"esquerda": "inicial", "direita": "galeria", "cima": "direita_cima",
                    "baixo": "direita_baixo"},
        )


# Sala acima da sala direita (720 x 405): rolagem nos dois eixos.
# A volta é pelo buraco no chão (x 500..560). A porta à direita leva ao corredor leste.
class SalaDireitaCima(Sala):
    def __init__(self):
        L, H = LARGURA + LARGURA // 2, ALTURA + ALTURA // 2
        chao = H - ALTURA_CHAO
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, 500, ALTURA_CHAO),  # chão (buraco em x 500..560)
                pg.Rect(560, chao, L - 560, ALTURA_CHAO),
                pg.Rect(0, 0, L, P),  # teto
                pg.Rect(0, 0, P, chao),  # paredes
                pg.Rect(L - P, 0, P, chao - ALTURA_PORTA),  # porta para o corredor leste
            ],
            plataformas=[],
            inimigos=[Patrulheiro(300, chao - 30), Bombardeiro(600, 160),
                      Kamikaze(180, chao - 14),  # lado esquerdo do buraco
                      Cacador(650, chao - 30)],  # guarda a porta do corredor leste
            saidas={"baixo": "direita", "direita": "corredor_leste"},
        )


# Sala abaixo da sala direita (960 x 270): só rolagem horizontal.
# Chega-se pela abertura do teto (x 595..665) e volta-se por uma escadinha.
class SalaDireitaBaixo(Sala):
    def __init__(self):
        L, H = 2 * LARGURA, ALTURA
        chao = H - ALTURA_CHAO
        super().__init__(
            largura=L,
            altura=H,
            solidos=[
                pg.Rect(0, chao, L, ALTURA_CHAO),  # chão
                pg.Rect(0, 0, 595, P),
                pg.Rect(665, 0, L - 665, P),
                pg.Rect(0, 0, P, chao),  # paredes
                pg.Rect(L - P, 0, P, chao),
                pg.Rect(150, chao - 40, 60, 40),  # bloco no chão
            ],
            plataformas=[
                pg.Rect(440, 202, 80, 8),
                pg.Rect(350, 154, 85, 8),
                pg.Rect(430, 106, 110, 8),
                pg.Rect(550, 60, 130, 8),
                pg.Rect(617, 24, 26, 8),
            ],
            inimigos=[
                Atirador(170, chao - 70),  # em cima do bloco, cobre a escadinha
                Bombardeiro(450, 80),
                Patrulheiro(820, chao - 30),
                Kamikaze(300, chao - 14),  # pinça: um de cada lado de quem desce pela abertura
                Kamikaze(740, chao - 14),
            ],
            saidas={"cima": "direita"},
        )


class Galeria(Sala):
    def __init__(self):
        largura, altura = 1740, 340
        chao = altura - ALTURA_CHAO
        super().__init__(
            largura=largura,
            altura=altura,
            solidos=[
                pg.Rect(0, 0, largura, P),
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, chao, 1460, ALTURA_CHAO),
                pg.Rect(1532, chao, largura - 1532, ALTURA_CHAO),
                pg.Rect(560, chao - 26, 176, 26),
                pg.Rect(1050, chao - 32, 146, 32),
            ],
            plataformas=[],
            inimigos=[
                Patrulheiro(330, chao - 30),
                Atirador(640, chao - 56),   # em cima do 1º bloco
                Bombardeiro(900, 160),
                Atirador(1110, chao - 62),  # em cima do 2º bloco
                Cacador(1300, chao - 30),
                Bombardeiro(1380, 150),
                Kamikaze(880, chao - 14),   # entre os dois blocos, junto com o bombardeiro
                Kamikaze(1420, chao - 14),  # logo antes do buraco que leva aos terraços
            ],
            saidas={"esquerda": "direita", "baixo": "terracos"},
        )


class Terracos(Sala):
    def __init__(self):
        largura, altura = 1220, 620
        chao = altura - ALTURA_CHAO
        super().__init__(
            largura=largura,
            altura=altura,
            solidos=[
                pg.Rect(0, 0, 260, P),
                pg.Rect(332, 0, largura - 332, P),
                pg.Rect(0, 0, P, chao),
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, chao, 1050, ALTURA_CHAO),
                pg.Rect(1122, chao, largura - 1122, ALTURA_CHAO),
            ],
            plataformas=[
                pg.Rect(282, 24, 28, 8),
                pg.Rect(278, 72, 167, 8),
                pg.Rect(430, 120, 150, 8),
                pg.Rect(597, 168, 120, 8),
                pg.Rect(730, 216, 158, 8),
                pg.Rect(911, 264, 215, 8),
                pg.Rect(895, 312, 175, 8),
                pg.Rect(710, 360, 168, 8),
                pg.Rect(530, 408, 160, 8),
                pg.Rect(350, 456, 160, 8),
                pg.Rect(195, 504, 142, 8),
                pg.Rect(80, 552, 153, 8),
            ],
            inimigos=[
                Patrulheiro(930, 234),
                Patrulheiro(760, 330),
                Bombardeiro(500, 250),
                Bombardeiro(250, 380),
                Atirador(650, chao - 30),
                Cacador(900, chao - 30),
                Kamikaze(350, chao - 14),   # recebe quem termina a descida em zigue-zague
                Kamikaze(1000, chao - 14),  # antes do buraco que leva à cisterna
            ],
            saidas={"cima": "galeria", "baixo": "cisterna"},
        )


class SalaSubsolo(Sala):
    def __init__(self, largura, altura, abertura_cima, saidas, degraus,
                 abertura_baixo=None, estruturas=(), inimigos=()):
        chao = altura - ALTURA_CHAO
        inicio, fim = abertura_cima
        solidos = [
            pg.Rect(0, 0, inicio, P),
            pg.Rect(fim, 0, largura - fim, P),
            pg.Rect(0, 0, P, chao),
            pg.Rect(largura - P, 0, P, chao),
        ]
        if abertura_baixo is None:
            solidos.append(pg.Rect(0, chao, largura, ALTURA_CHAO))
        else:
            inicio, fim = abertura_baixo
            solidos.extend([
                pg.Rect(0, chao, inicio, ALTURA_CHAO),
                pg.Rect(fim, chao, largura - fim, ALTURA_CHAO),
            ])
        super().__init__(
            largura=largura, altura=altura, solidos=solidos + list(estruturas),
            plataformas=[pg.Rect(x, y, comprimento, 8) for x, y, comprimento in degraus],
            inimigos=list(inimigos), saidas=saidas,
        )


class Santuario(SalaSubsolo):
    def __init__(self):
        self.tampo = pg.Rect(683, 214, 114, 8)
        self.coluna = pg.Rect(708, 222, 64, 17)
        self.base = pg.Rect(694, 239, 92, 11)
        super().__init__(
            largura=990, altura=270, abertura_cima=(175, 247),
            saidas={"cima": "abobada"},
            degraus=[(238, 202, 114), (200, 154, 120), (175, 106, 108),
                     (165, 60, 124), (197, 24, 28)],
            estruturas=(self.tampo, self.coluna, self.base),
            inimigos=[
                Patrulheiro(420, 220),
                Bombardeiro(520, 100),
                Atirador(900, 220),  # guarda o relicário, atrás dele
                Cacador(350, 220),   # recepção para quem chega pela abertura
                Kamikaze(600, 236),  # a caminho do relicário
            ],
        )

    def draw(self, tela):
        super().draw(tela)
        pg.draw.rect(tela, COR_PLATAFORMA, self.tampo)
        pg.draw.rect(tela, COR_PLATAFORMA, self.base, 2)
        pg.draw.rect(tela, COR_PLATAFORMA, self.coluna.inflate(-24, -8), 1)


def salas_subsolo():
    return {
        "cisterna": SalaSubsolo(
            largura=1040, altura=270, abertura_cima=(330, 402),
            saidas={"cima": "terracos", "baixo": "fenda"},
            abertura_baixo=(850, 922),
            degraus=[(410, 202, 120), (370, 154, 130), (340, 106, 122),
                     (322, 60, 130), (352, 24, 28)],
            estruturas=(pg.Rect(580, 224, 155, 26),),
            inimigos=[Patrulheiro(120, 220), Atirador(640, 194), Bombardeiro(820, 110),
                      Cacador(220, 220), Kamikaze(780, 236)],
        ),
        "fenda": SalaSubsolo(
            largura=920, altura=310, abertura_cima=(665, 737),
            saidas={"cima": "cisterna", "baixo": "abobada"},
            abertura_baixo=(104, 176),
            degraus=[(535, 242, 112), (587, 194, 118), (633, 146, 132),
                     (655, 98, 135), (650, 60, 135), (687, 24, 28)],
            estruturas=(pg.Rect(250, 253, 174, 37), pg.Rect(424, 271, 70, 19)),
            inimigos=[Patrulheiro(560, 260), Atirador(330, 223), Bombardeiro(300, 110),
                      Kamikaze(820, 276), Kamikaze(50, 276)],  # o 2º guarda o buraco da descida
        ),
        "abobada": SalaSubsolo(
            largura=1180, altura=290, abertura_cima=(395, 467),
            saidas={"cima": "fenda", "baixo": "santuario"},
            abertura_baixo=(870, 942),
            degraus=[(175, 221, 200), (310, 172, 142), (395, 123, 150),
                     (387, 74, 124), (417, 24, 28)],
            estruturas=(pg.Rect(570, 248, 136, 22), pg.Rect(730, 229, 100, 41)),
            inimigos=[Cacador(250, 240), Patrulheiro(600, 218), Atirador(770, 199), Bombardeiro(620, 110),
                      Bombardeiro(905, 140), Kamikaze(1050, 256)],  # o bombardeiro sobrevoa o buraco da descida
        ),
        "santuario": Santuario(),
    }


# ============================================================================
# EXPANSÃO: RAMO ESQUERDO (corredor oeste -> recanto)
#           RAMO SUPERIOR DIREITO (corredor leste -> poço -> arena)
# ============================================================================

# Corredor do gancho (960 x 270). Portas nas duas pontas, ligadas por três
# trechos de chão separados por dois vãos de 240 px sem fundo.
# O pulo normal alcança ~108 px na horizontal (e ~58 px de altura), então
# nenhum vão é atravessável sem o gancho. Cair no vão leva ao respawn na entrada.
# Os pontos de ancoragem ficam presos no teto, sobre o meio de cada vão.
# Com o gancho, segurar E prende a corda na argola (ponto em pontos_ancoragem).
class CorredorGancho(Sala):
    VAO = 240  # largura de cada vão (bem acima do alcance do pulo normal)
    PILAR = 80  # trecho de chão entre os dois vãos

    def __init__(self, saidas):
        largura, altura = 960, ALTURA
        chao = altura - ALTURA_CHAO
        borda = (largura - 2 * self.VAO - self.PILAR) // 2  # chão de cada ponta (200)
        vao1 = (borda, borda + self.VAO)
        vao2 = (largura - borda - self.VAO, largura - borda)
        # ancoragens: argolas penduradas no teto, centradas sobre cada vão.
        # o gancho prende no centro da argola (veja pontos_ancoragem).
        self.ancoragens = [pg.Rect((a + b) // 2 - 6, P, 12, 10) for a, b in (vao1, vao2)]
        self.vaos = [pg.Rect(a, chao, b - a, ALTURA_CHAO) for a, b in (vao1, vao2)]
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, 0, largura, P),  # teto
                pg.Rect(0, 0, P, chao - ALTURA_PORTA),  # paredes com porta embaixo
                pg.Rect(largura - P, 0, P, chao - ALTURA_PORTA),
                pg.Rect(0, chao, vao1[0], ALTURA_CHAO),  # chão da ponta esquerda
                pg.Rect(vao1[1], chao, vao2[0] - vao1[1], ALTURA_CHAO),  # pilar central
                pg.Rect(vao2[1], chao, largura - vao2[1], ALTURA_CHAO),  # chão da ponta direita
                *self.ancoragens,
            ],
            plataformas=[], inimigos=[], saidas=saidas,
        )

    def pontos_ancoragem(self):
        return [(a.centerx, a.bottom + 4) for a in self.ancoragens]

    def draw(self, tela):
        super().draw(tela)
        for a in self.ancoragens:
            pg.draw.rect(tela, COR_ANCORAGEM, a)
            pg.draw.circle(tela, COR_ANCORAGEM, (a.centerx, a.bottom + 4), 4, 1)


# Sala pequena no fim do ramo esquerdo (360 x 270). Porta à direita.
# À esquerda há um bolsão fechado (self.espaco_segredo) reservado para o
# segredo, que ainda será definido. Por enquanto ele é inacessível e é
# desenhado com a cor da parede.
class Recanto(Sala):
    def __init__(self):
        largura, altura = 360, ALTURA
        chao = altura - ALTURA_CHAO
        self.espaco_segredo = pg.Rect(P, 120, 80, chao - 120)
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, 0, largura, P),  # teto
                pg.Rect(0, chao, largura, ALTURA_CHAO),  # chão
                pg.Rect(0, 0, P, chao),  # parede esquerda
                pg.Rect(largura - P, 0, P, chao - ALTURA_PORTA),  # porta à direita
                pg.Rect(P, P, 96, 120 - P),  # tampa do bolsão do segredo
                pg.Rect(P + 80, 120, 16, chao - 120),  # parede interna do bolsão
            ],
            plataformas=[pg.Rect(200, 196, 90, 8)],
            inimigos=[], saidas={"direita": "corredor_oeste"},
        )

    def draw(self, tela):
        super().draw(tela)
        tema.desenhar_painel(tela, self.espaco_segredo)


# Poço vertical (128 x 810) depois do corredor leste. Porta embaixo à esquerda
# e abertura no teto para a arena. Sem plataformas: as paredes internas lisas
# (self.paredes_agarre) são a única subida, escalada com as garras.
class Poco(Sala):
    def __init__(self):
        largura, altura = 128, 3 * ALTURA
        chao = altura - ALTURA_CHAO
        parede_esq = pg.Rect(0, 0, P, chao - ALTURA_PORTA)
        parede_dir = pg.Rect(largura - P, 0, P, chao)
        self.paredes_agarre = [parede_esq, parede_dir]
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                parede_esq, parede_dir,
                pg.Rect(0, chao, largura, ALTURA_CHAO),  # chão
            ],
            plataformas=[], inimigos=[Bombardeiro(52, 420), Bombardeiro(52, 170)],
            saidas={"esquerda": "corredor_leste", "cima": "arena"},
        )

    def draw(self, tela):
        super().draw(tela)
        # faixas nas faces internas indicam onde as garras agarram
        self.desenhar_agarres(tela)


# Arena (960 x 540) no topo do poço. Chão com abertura central (x 432..528)
# que desce para o poço, e plataformas baixas para movimentação em combate.
class Arena(Sala):
    def __init__(self):
        largura, altura = 960, 2 * ALTURA
        chao = altura - ALTURA_CHAO
        inicio, fim = largura // 2 - 48, largura // 2 + 48  # mesma largura do poço
        super().__init__(
            largura=largura, altura=altura,
            solidos=[
                pg.Rect(0, 0, largura, P),  # teto
                pg.Rect(0, 0, P, chao),  # paredes
                pg.Rect(largura - P, 0, P, chao),
                pg.Rect(0, chao, inicio, ALTURA_CHAO),  # chão (abertura para o poço)
                pg.Rect(fim, chao, largura - fim, ALTURA_CHAO),
                pg.Rect(P, chao - 40, 60, 40),  # degraus nos cantos
                pg.Rect(largura - P - 60, chao - 40, 60, 40),
            ],
            plataformas=[
                pg.Rect(150, 470, 150, 8),
                pg.Rect(660, 470, 150, 8),
                pg.Rect(290, 420, 120, 8),
                pg.Rect(550, 420, 120, 8),
                pg.Rect(400, 370, 160, 8),
                pg.Rect(90, 380, 110, 8),
                pg.Rect(760, 380, 110, 8),
                # "tampa" da abertura: o player sobe por baixo e atravessa, mas o chefe
                # pisa nela como se fosse chão (assim ele nunca cai no poço)
                pg.Rect(inicio, chao, fim - inicio, 8),
            ],
            inimigos=[
                Chefao(700, chao - 38),
            ],
            saidas={"baixo": "poco"},
        )
        self.chao_y = chao
        self.tampa_buraco = pg.Rect(inicio, chao, fim - inicio, ALTURA_CHAO)
        self.buraco_fechado = False

    def atualizar_arena(self, player):
        """Fecha o buraco central da arena quando o jogador entra enquanto o chefe está vivo,
        evitando que o boss ou o player caiam no poço durante a luta; reabre ao derrotar o chefe.
        Retorna True se o estado do buraco mudou (para o mapa atualizar o cache de colisões)."""
        tem_chefe = any(isinstance(i, Chefao) and i.vivo for i in self.inimigos)
        if tem_chefe and not self.buraco_fechado and player.rect.bottom <= self.chao_y:
            self.solidos.append(self.tampa_buraco)
            self.buraco_fechado = True
            return True
        elif not tem_chefe and self.buraco_fechado:
            if self.tampa_buraco in self.solidos:
                self.solidos.remove(self.tampa_buraco)
            self.buraco_fechado = False
            return True
        return False

    def draw(self, tela):
        super().draw(tela)
        if self.buraco_fechado:
            pg.draw.rect(tela, (45, 50, 65), self.tampa_buraco)
            pg.draw.rect(tela, (220, 45, 55), (self.tampa_buraco.x, self.tampa_buraco.y, self.tampa_buraco.width, 3))
            pg.draw.rect(tela, (110, 120, 145), self.tampa_buraco, 1)
