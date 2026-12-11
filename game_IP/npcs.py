from pathlib import Path
import pygame as pg
from settings import (COR_MERCADOR, LARGURA_NPC, ALTURA_NPC, ALCANCE_INTERACAO,
                      COR_HUD_TEXTO, COR_HUD_FUNDO, COR_HUD_BORDA, ESPACO_HUD)

PASTA_MERCADOR = Path(__file__).parent / "assets" / "mercador"


# Mercador: fica parado na loja da SalaMercador e troca sucata por itens (loja.py).
class Mercador:

    def __init__(self, x, y, fonte):
        self.imagem = None
        caminho = PASTA_MERCADOR / "loja_mercador.png"
        if caminho.exists():
            self.imagem = pg.image.load(str(caminho)).convert_alpha()
            chao = y + ALTURA_NPC
            self.rect = self.imagem.get_rect(bottomleft=(x, chao))
        else:
            self.rect = pg.Rect(x, y, LARGURA_NPC, ALTURA_NPC)
        self.perto = False  # True quando o player está perto o bastante pra falar
        # define a dica para falar com o mercador (renderizada uma vez só)
        self.img_dica = fonte.render("Aperte F para falar", False, COR_HUD_TEXTO)

    # marca se o player está perto (o main usa isso pra abrir a loja com F)
    def update(self, player):
        if not player.vivo:
            self.perto = False
            return
        if self.imagem is not None:
            zona = self.rect.inflate(28, 12)
            self.perto = zona.colliderect(player.rect)
        else:
            distancia = pg.Vector2(self.rect.center).distance_to(player.rect.center)
            self.perto = distancia <= ALCANCE_INTERACAO

    def draw(self, tela):
        if self.imagem is not None:
            tela.blit(self.imagem, self.rect)
        else:
            pg.draw.rect(tela, COR_MERCADOR, self.rect)
        if self.perto:
            caixa = self.img_dica.get_rect().inflate(2 * ESPACO_HUD, ESPACO_HUD)
            caixa.midbottom = (self.rect.centerx, max(caixa.height + 2, self.rect.top - ESPACO_HUD))
            pg.draw.rect(tela, COR_HUD_FUNDO, caixa)
            pg.draw.rect(tela, COR_HUD_BORDA, caixa, 1)
            tela.blit(self.img_dica, self.img_dica.get_rect(center=caixa.center))