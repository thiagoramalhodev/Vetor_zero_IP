from settings import LARGURA, COR_FUNDO, COR_TITULO, COR_TEXTO, COR_SELECIONADO, ALTURA
import pygame as pg
import os
PASTA = os.path.dirname(os.path.abspath(__file__))


class MenuPrincipal:

    def __init__(self, titulo, opcoes, logo=None, y_inicial=150, espaco=40, tamanho_opcao=46):
        self.titulo = titulo
        self.opcoes = opcoes
        self.y_inicial = y_inicial  # altura (y) da primeira opção
        self.espaco = espaco  # distância entre uma opção e a próxima
        self.indice = 0  # vai indicar a posição selicionada
        self.fonte_titulo = pg.font.Font(os.path.join(
            PASTA, "assets", "fontes", "VT323-Regular.ttf"), 90)
        self.fonte_opcao = pg.font.Font(os.path.join(
            PASTA, "assets", "fontes", "VT323-Regular.ttf"), tamanho_opcao)

        self.logo = None
        if logo:
            caminho_logo = os.path.join(PASTA, "assets", logo)
            # evita travar se o png ainda nao estiver em assets/
            if os.path.isfile(caminho_logo):
                self.logo = pg.image.load(caminho_logo).convert_alpha()

        self.frames = []
        pasta_frames = os.path.join(PASTA, "assets", "fundo_animado")
        nomes = sorted(n for n in os.listdir(pasta_frames)
                       if n.startswith("frame_") and n.endswith(".png"))
        for nome in nomes:
            img = pg.image.load(os.path.join(pasta_frames, nome)).convert()
            if img.get_size() != (LARGURA, ALTURA):
                img = pg.transform.scale(img, (LARGURA, ALTURA))
            self.frames.append(img)

        self.frame_atual = 0
        self.ultima_troca = pg.time.get_ticks()
        # ms por quadro (mantido para os 48 quadros atuais)
        self.intervalo = 80
    # desenha o menu na tela

    def desenhar_fundo(self, tela):
        agora = pg.time.get_ticks()
        if agora - self.ultima_troca >= self.intervalo:
            self.frame_atual = (self.frame_atual + 1) % len(self.frames)
            self.ultima_troca = agora

        tela.blit(self.frames[self.frame_atual], (0, 0))

    def draw(self, tela):
        self.desenhar_fundo(tela)
        if self.logo:
            tela.blit(self.logo, ((LARGURA - self.logo.get_width()) // 2, 59))
        else:
            titulo = self.fonte_titulo.render(self.titulo, True, COR_TITULO)
            tela.blit(titulo, titulo.get_rect(center=(LARGURA // 2, 80)))

        for i, texto in enumerate(self.opcoes):
            cor = COR_SELECIONADO if i == self.indice else COR_TEXTO
            surf = self.fonte_opcao.render(texto, True, cor)
            tela.blit(surf, surf.get_rect(
                center=(LARGURA // 2, self.y_inicial + i * self.espaco)))

    def processar_evento(self, evento):
        if evento.type == pg.KEYDOWN:
            if evento.key in (pg.K_UP, pg.K_w):
                self.indice = (self.indice - 1) % len(self.opcoes)

            elif evento.key in (pg.K_DOWN, pg.K_s):
                self.indice = (self.indice + 1) % len(self.opcoes)
            elif evento.key == pg.K_RETURN:
                return self.opcoes[self.indice]

        return None
