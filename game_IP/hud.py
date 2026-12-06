import pygame as pg
from settings import (COR_HUD_TEXTO, TAM_FONTE_HUD, MARGEM_HUD,
                      COR_SUCATA, TAM_COLETAVEL, TEMPO_TEXTO, VEL_TEXTO,
                      TAM_RETRATO, COR_RETRATO, COR_HUD_BORDA, COR_HUD_FUNDO,
                      LARGURA_BARRA, ALTURA_BARRA, ESPACO_HUD,
                      COR_BARRA_VIDA, COR_BARRA_ARMADURA)

# ============================================================
# HUD: as informações fixas na tela
# (retrato, vida, armadura e sucata).
# ============================================================
class HUD:
    def __init__(self):
        # a fonte é criada uma vez só aqui, o draw roda 60x por segundo
        # e criar fonte todo frame deixaria o jogo pesado
        self.fonte = pg.font.Font(None, TAM_FONTE_HUD)

    # desenha uma barra (vida ou armadura) e o numerozinho do lado.
    # x, y = canto superior esquerdo da barra
    # atual / maximo = quanto tem e quanto cabe
    def _desenhar_barra(self, tela, x, y, atual, maximo, cor):
        fundo = pg.Rect(x, y, LARGURA_BARRA, ALTURA_BARRA)

        # a conta da proporção: largura total * (atual / maximo)
        # o max/min segura o valor entre 0 e a largura total, pra barra
        # nunca ficar negativa nem passar do fundo
        proporcao = max(0, min(atual / maximo, 1))
        largura_cheia = int(LARGURA_BARRA * proporcao)
        preenchimento = pg.Rect(x, y, largura_cheia, ALTURA_BARRA)

        # ordem importa: fundo, depois o preenchimento, depois a borda por cima
        pg.draw.rect(tela, COR_HUD_FUNDO, fundo)
        pg.draw.rect(tela, cor, preenchimento)
        pg.draw.rect(tela, COR_HUD_BORDA, fundo, 1)  # o 1 é a espessura da linha

        # número ao lado da barra, tipo "75/100"
        img_numero = self.fonte.render(f"{atual}/{maximo}", False, COR_HUD_TEXTO)
        tela.blit(img_numero, (fundo.right + ESPACO_HUD,
                               fundo.centery - img_numero.get_height() // 2))

    # armadura e armadura_max começam em 0 porque o player ainda não tem armadura.
    # a barra só aparece quando tiver armadura
    def draw(self, tela, sucata_total, vida, vida_max, armadura=0, armadura_max=0):

        # retrato do personagem (quadrado ciano por enquanto, depois vira PNG)
        retrato = pg.Rect(MARGEM_HUD, MARGEM_HUD, TAM_RETRATO, TAM_RETRATO)
        pg.draw.rect(tela, COR_RETRATO, retrato)
        pg.draw.rect(tela, COR_HUD_BORDA, retrato, 1)

        # barra de vida: do lado do retrato, alinhada com o topo dele
        barra_x = retrato.right + ESPACO_HUD
        self._desenhar_barra(tela, barra_x, retrato.top,
                             vida, vida_max, COR_BARRA_VIDA)

        # barra de armadura: logo abaixo da de vida, só se tiver armadura.
        # como fica embaixo, a barra de vida nunca muda de lugar
        if armadura > 0:
            barra_y = retrato.top + ALTURA_BARRA + ESPACO_HUD
            self._desenhar_barra(tela, barra_x, barra_y,
                                 armadura, armadura_max, COR_BARRA_ARMADURA)

        # sucata: agora fica embaixo do retrato, com o mesmo ícone e contador
        icone = pg.Rect(MARGEM_HUD, retrato.bottom + ESPACO_HUD,
                        TAM_COLETAVEL, TAM_COLETAVEL)
        pg.draw.rect(tela, COR_SUCATA, icone)

        img_contador = self.fonte.render(f"x {sucata_total}", False, COR_HUD_TEXTO)
        tela.blit(img_contador, (icone.right + ESPACO_HUD,
                                 icone.centery - img_contador.get_height() // 2))

# ============================================================
# TEXTO FLUTUANTE: a mensagem que sobe e dessaparece ao coletar um item.
# Vive no MUNDO (junto das sucatas), então acompanha a câmera.
# ============================================================
class TextoFlutuante:
    # x, y        -> onde o texto nasce (posição na SALA, não na tela)
    # mensagem    -> o que vai estar escrito
    # cor         -> cor das letras
    # fonte       -> reaproveitamos a do HUD
    # largura_max -> largura da sala, para o texto não sair pela borda
    def __init__(self, x, y, mensagem, cor, fonte, largura_sala):
        # O texto vira uma imagem só uma vez. Depois só move/apaga a imagem.
        self.imagem = fonte.render(mensagem, False, cor).convert_alpha()
        self.pos = pg.Vector2(x, y)     # float, pro movimento ficar suave
        self.largura_sala = largura_sala
        self.tempo = TEMPO_TEXTO        # tempo total do texto: começa com o valor máximo e vai diminuindo até chegar em zero.
        self.acabou = False             # quando vira True, o main.py remove da lista

    # Calcula o x onde o texto realmente vai ser desenhado (posição horizntal).
    # Ele tenta ficar centralizado no item, mas se estiver perto demais
    # da borda da sala, é empurrado pra dentro (senão ficaria cortado).
    def _x_dentro_da_sala(self):
        x_centralizado = self.pos.x - self.imagem.get_width() / 2
        limite_direito = self.largura_sala - self.imagem.get_width()
        return max(0, min(x_centralizado, limite_direito))

    # Retângulo que o texto ocupa agora. Serve pra descobrir se um texto
    # está em cima de outro (a gente usa isso pra empilhar as mensagens).
    def retangulo(self):
        return pg.Rect(round(self._x_dentro_da_sala()), round(self.pos.y),
                       self.imagem.get_width(), self.imagem.get_height())
    # dt = delta time (tempo desde o último frame)
    def update(self, dt):
        self.pos.y -= VEL_TEXTO * dt    # sobe (no pygame o y cresce pra baixo)
        self.tempo -= dt                # gasta tempo de vida
        if self.tempo <= 0:
            self.acabou = True

    def draw(self, tela):
        # Opacidade vai de 255 (visível) até 0 (invisível), acompanhando
        # o tempo que sobra. Assim o texto some aos poucos.
        self.imagem.set_alpha(max(0, int(255 * self.tempo / TEMPO_TEXTO)))
        tela.blit(self.imagem, (round(self._x_dentro_da_sala()),
                                round(self.pos.y)))