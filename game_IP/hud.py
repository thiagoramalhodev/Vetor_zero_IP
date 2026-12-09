import pygame as pg
from settings import (COR_HUD_TEXTO, TAM_FONTE_HUD, MARGEM_HUD,
                      COR_SUCATA, TAM_COLETAVEL, TEMPO_TEXTO, VEL_TEXTO,
                      TAM_RETRATO, COR_RETRATO, COR_HUD_BORDA, COR_HUD_FUNDO,
                      LARGURA_BARRA, ALTURA_BARRA_VIDA, ALTURA_BARRA_ARMADURA,
                      ESPACO_BARRAS, ESPACO_HUD,
                      COR_BARRA_VIDA, COR_BARRA_ARMADURA, COR_FAIXA_DANO,
                      TEMPO_ESPERA_FAIXA, VEL_FAIXA_DANO, VIDA_MAXIMA,
                      LARGURA, ALTURA, TEMPO_AVISO_HABILIDADE, ACRESCIMO_FONTE_CRITICO)

# ============================================================
# HUD: as informações fixas na tela
# (retrato, vida, armadura e sucata).
# ============================================================
class HUD:
    def __init__(self):
        # a fonte é criada uma vez só aqui, o draw roda 60x por segundo
        # e criar fonte todo frame deixaria o jogo pesado
        self.fonte = pg.font.Font(None, TAM_FONTE_HUD)
        self.fonte_critico = pg.font.Font(None, TAM_FONTE_HUD + ACRESCIMO_FONTE_CRITICO)
        # a faixa de dano usa uma vida atrasada que vai em direção a vida atual.
        # a vida começa cheia, igual o player
        self.vida_atrasada = VIDA_MAXIMA
        self.vida_anterior = VIDA_MAXIMA  # para perceber quando a vida caiu
        self.espera_faixa = 0             # tempo da pausa antes de descer para a vida atual

    # roda todo frame (o main.py chama). cuida só da vida atrasada.
    def update(self, dt, vida):
        if vida < self.vida_atrasada:
            # tomou dano agora? então reinicia a espera
            if vida < self.vida_anterior:
                self.espera_faixa = TEMPO_ESPERA_FAIXA

            if self.espera_faixa > 0:
                self.espera_faixa -= dt  # ainda esperando, a faixa fica parada
            else:
                # desce devagar, mas o max impede de passar da vida real
                self.vida_atrasada = max(vida, self.vida_atrasada - VEL_FAIXA_DANO * dt)
        else:
            # vida igual ou maior (cura, reviver): a atrasada acompanha direto
            self.vida_atrasada = vida

        self.vida_anterior = vida

    # desenha uma barra (vida ou armadura), sem número, só o tamanho mostra o valor.
    # x, y = canto superior esquerdo | altura muda de uma barra pra outra
    # atrasado = valor da faixa de dano (se não passar, não tem faixa)
    def _desenhar_barra(self, tela, x, y, altura, atual, maximo, cor, atrasado=None):
        if atrasado is None:
            atrasado = atual

        fundo = pg.Rect(x, y, LARGURA_BARRA, altura)

        # largura = largura total * (valor / maximo), segurando entre 0 e 1
        prop_atual = max(0, min(atual / maximo, 1))
        prop_atrasada = max(0, min(atrasado / maximo, 1))
        preenchimento = pg.Rect(x, y, int(LARGURA_BARRA * prop_atual), altura)
        faixa = pg.Rect(x, y, int(LARGURA_BARRA * prop_atrasada), altura)

        # ordem importa: fundo, faixa clara, barra por cima (a faixa só
        # aparece na parte que a barra não cobre) e a borda
        pg.draw.rect(tela, COR_HUD_FUNDO, fundo)
        pg.draw.rect(tela, COR_FAIXA_DANO, faixa)
        pg.draw.rect(tela, cor, preenchimento)
        pg.draw.rect(tela, COR_HUD_BORDA, fundo, 1)

    # armadura e armadura_max começam em 0 porque o player ainda não tem armadura.
    # a barra dela só aparece quando tiver
    def draw(self, tela, sucata_total, vida, vida_max, armadura=0, armadura_max=0):

        # retrato (quadrado ciano por enquanto, depois vira o PNG do personagem)
        retrato = pg.Rect(MARGEM_HUD, MARGEM_HUD, TAM_RETRATO, TAM_RETRATO)
        pg.draw.rect(tela, COR_RETRATO, retrato)
        pg.draw.rect(tela, COR_HUD_BORDA, retrato, 1)

        # as barras e a sucata ficam todas na mesma coluna, do lado do retrato
        coluna_x = retrato.right + ESPACO_HUD

        # vida: no topo, alinhada com o topo do retrato
        self._desenhar_barra(tela, coluna_x, retrato.top, ALTURA_BARRA_VIDA,
                             vida, vida_max, COR_BARRA_VIDA,
                             atrasado=self.vida_atrasada)

        # armadura: colada embaixo da vida, só se tiver.
        # como fica embaixo, a vida nunca muda de lugar
        if armadura > 0:
            armadura_y = retrato.top + ALTURA_BARRA_VIDA + ESPACO_BARRAS
            self._desenhar_barra(tela, coluna_x, armadura_y,
                                 ALTURA_BARRA_ARMADURA, armadura, armadura_max,
                                 COR_BARRA_ARMADURA)

        # sucata: terceira linha, com a base alinhada com a base do retrato
        icone = pg.Rect(coluna_x, retrato.bottom - TAM_COLETAVEL,
                        TAM_COLETAVEL, TAM_COLETAVEL)
        pg.draw.rect(tela, COR_SUCATA, icone)

        img_contador = self.fonte.render(f"x {sucata_total}", False, COR_HUD_TEXTO)
        tela.blit(img_contador, (icone.right + ESPACO_HUD,
                                 icone.centery - img_contador.get_height() // 2))

    def desenhar_nome_sala(self, tela, nome):
        texto = self.fonte.render(nome, False, COR_HUD_TEXTO)
        caixa = texto.get_rect().inflate(2 * ESPACO_HUD, 2 * ESPACO_HUD)
        caixa.bottomright = (
            tela.get_width() - MARGEM_HUD,
            tela.get_height() - MARGEM_HUD,
        )

        pg.draw.rect(tela, COR_HUD_FUNDO, caixa)
        pg.draw.rect(tela, COR_HUD_BORDA, caixa, 1)
        tela.blit(texto, texto.get_rect(center=caixa.center))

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
    def __init__(self, x, y, mensagem, cor, fonte, largura_sala,
                 tempo=TEMPO_TEXTO, velocidade=VEL_TEXTO):
        self.imagem = fonte.render(mensagem, False, cor).convert_alpha()
        self.pos = pg.Vector2(x, y)
        self.largura_sala = largura_sala
        self.tempo_total = tempo
        self.tempo = tempo
        self.velocidade = velocidade
        self.acabou = False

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
        self.pos.y -= self.velocidade * dt
        self.tempo -= dt
        if self.tempo <= 0:
            self.acabou = True

    # deslocamento: onde a sala começa no canvas (a câmera desenha várias salas juntas)
    def draw(self, tela, deslocamento=(0, 0)):
        self.imagem.set_alpha(max(0, int(255 * self.tempo / self.tempo_total)))
        tela.blit(self.imagem, (round(self._x_dentro_da_sala()) + deslocamento[0],
                                round(self.pos.y) + deslocamento[1]))

# ============================================================
# AVISO DE HABILIDADE: confirmação + instrução de uso, fixa na tela
# (parte de baixo, centralizada) por alguns segundos depois de pegar um item.
# ============================================================
class AvisoHabilidade:
    def __init__(self, fonte, titulo, dica, cor):
        self.linhas = [fonte.render(titulo, False, cor).convert_alpha(),
                       fonte.render(dica, False, COR_HUD_TEXTO).convert_alpha()]
        self.tempo = TEMPO_AVISO_HABILIDADE
        self.acabou = False

    def update(self, dt):
        self.tempo -= dt
        if self.tempo <= 0:
            self.acabou = True

    def draw(self, tela):
        # some só no último segundo
        alpha = max(0, min(255, int(255 * self.tempo)))
        largura = max(img.get_width() for img in self.linhas) + 2 * ESPACO_HUD
        altura = sum(img.get_height() for img in self.linhas) + 2 * ESPACO_HUD
        caixa = pg.Rect(0, 0, largura, altura)
        caixa.midbottom = (LARGURA // 2, ALTURA - 3 * MARGEM_HUD)
        fundo = pg.Surface(caixa.size, pg.SRCALPHA)
        fundo.fill((*COR_HUD_FUNDO, min(alpha, 200)))
        tela.blit(fundo, caixa)
        y = caixa.top + ESPACO_HUD
        for img in self.linhas:
            img.set_alpha(alpha)
            tela.blit(img, (LARGURA // 2 - img.get_width() // 2, y))
            y += img.get_height()
