import pygame as pg
from settings import (COR_MERCADOR, LARGURA_NPC, ALTURA_NPC, ALCANCE_INTERACAO,
                      COR_HUD_TEXTO, COR_HUD_FUNDO, COR_HUD_BORDA, ESPACO_HUD)


# Mercador: ele fica parado na sala e troca sucata por itens (a loja em si está no loja.py).
# por enquanto ele é um retângulo colorido, igual aos outros placeholders
class Mercador:

    def __init__(self, x, y, fonte):
        self.rect = pg.Rect(x, y, LARGURA_NPC, ALTURA_NPC)
        self.perto = False  # Ele só vira True quando o player está perto o bastante pra falar
        # define a dica para poder falar com o mercador, ela vira uma imagem só uma vez, o draw roda 60x por segundo
        self.img_dica = fonte.render("Aperte F para falar", False, COR_HUD_TEXTO)

    # Ela só marca se o player está perto (o main usa isso pra abrir a loja)
    def update(self, player):
        distancia = pg.Vector2(self.rect.center).distance_to(player.rect.center)
        self.perto = player.vivo and distancia <= ALCANCE_INTERACAO

    def draw(self, tela):
        pg.draw.rect(tela, COR_MERCADOR, self.rect)
        if self.perto:
            caixa = self.img_dica.get_rect().inflate(2 * ESPACO_HUD, ESPACO_HUD)
            caixa.midbottom = (self.rect.centerx, self.rect.top - ESPACO_HUD)
            pg.draw.rect(tela, COR_HUD_FUNDO, caixa)
            pg.draw.rect(tela, COR_HUD_BORDA, caixa, 1)
            tela.blit(self.img_dica, self.img_dica.get_rect(center=caixa.center))