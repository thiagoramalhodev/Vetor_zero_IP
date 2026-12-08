import pygame as pg
from settings import (LARGURA, ALTURA, MARGEM_HUD, MINIMAPA_LARGURA, MINIMAPA_ALTURA,
                      MINIMAPA_ESCALA, COR_MINIMAPA_FUNDO, COR_MINIMAPA_BORDA,
                      COR_MINIMAPA_SALA, COR_MINIMAPA_SALA_ATUAL, COR_MINIMAPA_SOLIDO,
                      COR_MINIMAPA_PLATAFORMA, COR_MINIMAPA_PASSAGEM, COR_MINIMAPA_PLAYER)

class Minimapa:
    def __init__(self, mapa):
        self.salas = mapa.salas
        self.origens = mapa.origens
        self.limites = mapa.limites
        self.passagens = mapa.passagens

        # modo compacto: escala fixa, centrado no player, no canto superior direito
        self.caixa_compacta = pg.Rect(LARGURA - MARGEM_HUD - MINIMAPA_LARGURA, MARGEM_HUD,
                                      MINIMAPA_LARGURA, MINIMAPA_ALTURA)
        self.esc_compacta = MINIMAPA_ESCALA
        self.base_compacta = self._desenhar_base(self.esc_compacta, detalhado=False)

        # modo expandido (Tab): o mapa inteiro cabe na tela
        area = pg.Rect(0, 0, LARGURA, ALTURA).inflate(-4 * MARGEM_HUD, -4 * MARGEM_HUD)
        self.esc_expandida = min(area.width / self.limites.width,
                                 area.height / self.limites.height)
        self.base_expandida = self._desenhar_base(self.esc_expandida, detalhado=True)
        self.caixa_expandida = self.base_expandida.get_rect(center=area.center)
        # véu escuro por trás do mapa expandido (o jogo continua visível por baixo)
        self.veu = pg.Surface((LARGURA, ALTURA), pg.SRCALPHA)
        self.veu.fill((0, 0, 0, 150))

    # ---------- desenho ----------

    # converte um retângulo de uma sala para pixels do minimapa
    def _converter(self, nome, rect, esc):
        ox, oy = self.origens[nome]
        return self._converter_mundo(rect.move(ox, oy), esc)

    # converte um retângulo em coordenadas do mundo para pixels do minimapa
    def _converter_mundo(self, rect, esc):
        x = (rect.x - self.limites.x) * esc
        y = (rect.y - self.limites.y) * esc
        return pg.Rect(round(x), round(y),
                       max(1, round(rect.width * esc)), max(1, round(rect.height * esc)))

    # imagem fixa do mapa (salas, e no modo detalhado, sólidos e plataformas).
    # feita uma vez só no início, para não pesar o jogo.
    def _desenhar_base(self, esc, detalhado):
        base = pg.Surface((max(1, round(self.limites.width * esc)) + 1,
                           max(1, round(self.limites.height * esc)) + 1))
        base.fill(COR_MINIMAPA_FUNDO)
        for nome, sala in self.salas.items():
            if nome not in self.origens:
                continue
            caixa_sala = self._converter(nome, pg.Rect(0, 0, sala.largura, sala.altura), esc)
            pg.draw.rect(base, COR_MINIMAPA_SALA, caixa_sala)
            if detalhado:
                for s in sala.solidos:
                    pg.draw.rect(base, COR_MINIMAPA_SOLIDO, self._converter(nome, s, esc))
                for p in sala.plataformas:
                    pg.draw.rect(base, COR_MINIMAPA_PLATAFORMA, self._converter(nome, p, esc))
        # contorno de cada sala, para separar salas vizinhas
        for nome, sala in self.salas.items():
            if nome in self.origens:
                pg.draw.rect(base, COR_MINIMAPA_SOLIDO,
                             self._converter(nome, pg.Rect(0, 0, sala.largura, sala.altura), esc), 1)
        # passagens entre salas (horizontais e verticais), por cima da divisa
        t = max(2, round(3 / esc))  # espessura em pixels do mundo (~3 px no minimapa)
        for (bx, by, vertical, comprimento) in self.passagens:
            if vertical:  # divisa vertical = passagem lateral (porta)
                r = pg.Rect(bx - t // 2, by, t, comprimento)
            else:  # divisa horizontal = abertura no teto / buraco no chão
                r = pg.Rect(bx, by - t // 2, comprimento, t)
            pg.draw.rect(base, COR_MINIMAPA_PASSAGEM, self._converter_mundo(r, esc))
        return base

    # posição do player no minimapa (em pixels da imagem base)
    def _ponto_player(self, sala_atual, player_rect, esc):
        ox, oy = self.origens[sala_atual]
        return ((ox + player_rect.centerx - self.limites.x) * esc,
                (oy + player_rect.centery - self.limites.y) * esc)

    def draw(self, tela, sala_atual, player_rect, expandido):
        if expandido:
            tela.blit(self.veu, (0, 0))
            caixa, base, esc = self.caixa_expandida, self.base_expandida, self.esc_expandida
            desloc = caixa.topleft  # o mapa inteiro aparece, sem rolagem
            area = None
        else:
            caixa, base, esc = self.caixa_compacta, self.base_compacta, self.esc_compacta
            # centraliza o recorte no player
            px, py = self._ponto_player(sala_atual, player_rect, esc)
            desloc = (round(caixa.centerx - px), round(caixa.centery - py))
            area = caixa

        tela.set_clip(area)  # no modo compacto, nada é desenhado fora da caixa
        pg.draw.rect(tela, COR_MINIMAPA_FUNDO, caixa)
        tela.blit(base, desloc)

        # sala atual em destaque (contorno)
        sala = self.salas[sala_atual]
        r = self._converter(sala_atual, pg.Rect(0, 0, sala.largura, sala.altura), esc)
        pg.draw.rect(tela, COR_MINIMAPA_SALA_ATUAL, r.move(desloc), 1)

        # ponto vermelho do player
        px, py = self._ponto_player(sala_atual, player_rect, esc)
        ponto = (round(px + desloc[0]), round(py + desloc[1]))
        pg.draw.circle(tela, COR_MINIMAPA_PLAYER, ponto, 2)
        tela.set_clip(None)

        pg.draw.rect(tela, COR_MINIMAPA_BORDA, caixa, 1)  # moldura
