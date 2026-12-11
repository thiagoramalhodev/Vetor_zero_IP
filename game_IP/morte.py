"""
Morte do player: animação (cambalear e cair no chão), escurecimento da tela
e a mensagem "VOCÊ MORREU".

O player.py usa a AnimacaoMorte (sprite) e o main.py usa a TelaMorte (escurecer + texto).
Os 9 quadros ficam em assets/player/death.png, numa tira horizontal igual às outras animações.
"""
import math
from pathlib import Path

import pygame as pg

from animacao import load_strip, Animation
from settings import LARGURA, ALTURA

PASTA_PLAYER = Path(__file__).parent / "assets" / "player"

# ---- ajustes (mexa aqui) ------------------------------------------------
ARQUIVO_MORTE = "death.png"
N_QUADROS_MORTE = 9
FPS_MORTE = 7                  # quadros por segundo da queda (9 quadros = ~1,3 s)

# cambaleio: o corpo é empurrado um pouco para trás nos primeiros instantes
VEL_CAMBALEIO = 40             # px/s no começo (vai diminuindo até zerar)
TEMPO_CAMBALEIO = 0.5          # quanto tempo dura o empurrão (s)

# tela
TEMPO_ESCURECER = 1.8          # tempo até a tela chegar no escuro máximo (s)
ESCURIDAO_MAX = 205            # 0 = nada, 255 = preto total (deixa o corpo aparecendo de leve)
ATRASO_MENSAGEM = 1.2          # a mensagem começa a aparecer depois desse tempo (s)
TEMPO_APARECER_MENSAGEM = 0.8  # tempo que a mensagem leva pra ficar 100% visível (s)
ATRASO_REINICIAR = 2.4         # depois disso o ENTER passa a funcionar (s)

TEXTO_MORTE = "VOCÊ MORREU"
TEXTO_REINICIAR = "Pressione ENTER para tentar novamente"
TEXTO_PROVOCACAO = "Skill issue?"
COR_TEXTO_PROVOCACAO = (255, 255, 255)
TAM_FONTE_PROVOCACAO = 22
COR_TEXTO_MORTE = (210, 35, 45)
COR_SOMBRA_MORTE = (30, 0, 5)
COR_TEXTO_REINICIAR = (200, 210, 225)
TAM_FONTE_MORTE = 44
TAM_FONTE_REINICIAR = 16
# -------------------------------------------------------------------------


class AnimacaoMorte:
    """Sprite da morte. 'referencia' é um quadro do player em pé (ex.: idle): a tira da morte
    é redimensionada para o personagem ficar do mesmo tamanho dos outros sprites."""

    def __init__(self, referencia):
        self.anim = None
        self.altura = 0
        caminho = PASTA_PLAYER / ARQUIVO_MORTE
        if not caminho.exists():
            print("[morte]", caminho, "nao encontrado: o player vai ficar parado ao morrer.")
            return
        frames = load_strip(str(caminho), N_QUADROS_MORTE)
        altura_ref = max(1, referencia.get_bounding_rect().height)
        altura_ini = max(1, frames[0].get_bounding_rect().height)
        fator = altura_ref / altura_ini
        tam = (max(1, round(frames[0].get_width() * fator)),
               max(1, round(frames[0].get_height() * fator)))
        if tam != frames[0].get_size():
            redimensionar = pg.transform.smoothscale if fator < 1 else pg.transform.scale
            frames = [redimensionar(f, tam) for f in frames]
        self.anim = Animation(frames, fps=FPS_MORTE, loop=False)
        self.altura = tam[1]  # a base da imagem é a linha dos pés

    @property
    def disponivel(self):
        return self.anim is not None

    def reiniciar(self):
        if self.anim is not None:
            self.anim.reset()

    def update(self, dt):
        if self.anim is not None:
            self.anim.update(dt)

    # empurrão para trás (contrário ao lado que o player olha) que vai diminuindo
    @staticmethod
    def velocidade_cambaleio(tempo, direcao):
        if tempo >= TEMPO_CAMBALEIO:
            return 0
        return -direcao * VEL_CAMBALEIO * (1 - tempo / TEMPO_CAMBALEIO)

    def draw(self, tela, rect_tela, direcao):
        if self.anim is None:
            return
        img = self.anim.imagem
        if direcao == -1:
            img = pg.transform.flip(img, True, False)
        x = rect_tela.centerx - img.get_width() // 2
        y = rect_tela.bottom - self.altura
        tela.blit(img, (x, y))


def pode_reiniciar(tempo_morte):
    return tempo_morte >= ATRASO_REINICIAR


class TelaMorte:
    """Véu escuro que vai cobrindo a tela + a mensagem de morte. Criar depois do pg.init()."""

    def __init__(self):
        self.veu = pg.Surface((LARGURA, ALTURA))
        self.veu.fill((0, 0, 0))

        fonte = pg.font.Font(None, TAM_FONTE_MORTE)
        texto = fonte.render(TEXTO_MORTE, True, COR_TEXTO_MORTE)
        sombra = fonte.render(TEXTO_MORTE, True, COR_SOMBRA_MORTE)
        self.titulo = pg.Surface((texto.get_width() + 3, texto.get_height() + 3), pg.SRCALPHA)
        self.titulo.blit(sombra, (3, 3))
        self.titulo.blit(texto, (0, 0))
        fonte_provocacao = pg.font.Font(None, TAM_FONTE_PROVOCACAO)
        self.provocacao = fonte_provocacao.render(TEXTO_PROVOCACAO, True, COR_TEXTO_PROVOCACAO)

        fonte_pequena = pg.font.Font(None, TAM_FONTE_REINICIAR)
        self.dica = fonte_pequena.render(TEXTO_REINICIAR, True, COR_TEXTO_REINICIAR)

    def draw(self, tela, tempo_morte):
        escuro = min(1.0, tempo_morte / TEMPO_ESCURECER)
        self.veu.set_alpha(round(ESCURIDAO_MAX * escuro))
        tela.blit(self.veu, (0, 0))

        visivel = (tempo_morte - ATRASO_MENSAGEM) / TEMPO_APARECER_MENSAGEM
        if visivel > 0:
            alpha = round(255 * min(1.0, visivel))
            self.titulo.set_alpha(alpha)
            tela.blit(self.titulo, self.titulo.get_rect(center=(LARGURA // 2, ALTURA // 2 - 12)))
            self.provocacao.set_alpha(alpha)
            tela.blit(self.provocacao, self.provocacao.get_rect(center=(LARGURA // 2, ALTURA // 2 + 16)))

        if pode_reiniciar(tempo_morte):
            pulso = 0.5 + 0.5 * math.sin(tempo_morte * 4)  # a dica pisca devagar
            self.dica.set_alpha(round(110 + 145 * pulso))
            tela.blit(self.dica, self.dica.get_rect(center=(LARGURA // 2, ALTURA // 2 + 44)))