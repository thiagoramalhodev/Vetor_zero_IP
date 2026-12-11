import os
import pygame as pg
import save
from settings import LARGURA, ALTURA, COR_TITULO, COR_TEXTO, COR_SELECIONADO

PASTA = os.path.dirname(os.path.abspath(__file__))


def formatar_tempo(segundos):
    horas = int(segundos) // 3600
    minutos = (int(segundos) % 3600) // 60
    resto = int(segundos) % 60
    return f"{horas:02d}:{minutos:02d}:{resto:02d}"


class TelaSlots:
    def __init__(self, menu_fundo, nomes_salas):
        self.menu_fundo = menu_fundo
        self.nomes_salas = nomes_salas
        self.indice = 0
        caminho_fonte = os.path.join(
            PASTA, "assets", "fontes", "VT323-Regular.ttf")
        self.fonte_titulo = pg.font.Font(caminho_fonte, 56)
        self.fonte_slot = pg.font.Font(caminho_fonte, 32)
        self.fonte_info = pg.font.Font(caminho_fonte, 24)
        self.dados = []
        self.atualizar()

    def atualizar(self):
        self.dados = [save.carregar(n) for n in range(1, save.NUM_SLOTS + 1)]
        self.confirmando = False  # False = tela normal, True = perguntando se apaga

    def processar_evento(self, evento):
        if evento.type != pg.KEYDOWN:
            return None

        # modo pergunta: só Enter (confirma) e Esc (cancela) funcionam
        if self.confirmando:
            if evento.key == pg.K_RETURN:
                save.apagar(self.indice + 1)
                self.atualizar()  # relê os saves e volta ao modo normal
            elif evento.key == pg.K_ESCAPE:
                self.confirmando = False
            return None

        # modo normal
        if evento.key in (pg.K_UP, pg.K_w):
            self.indice = (self.indice - 1) % save.NUM_SLOTS
        elif evento.key in (pg.K_DOWN, pg.K_s):
            self.indice = (self.indice + 1) % save.NUM_SLOTS
        elif evento.key == pg.K_RETURN:
            return self.indice + 1
        elif evento.key in (pg.K_DELETE, pg.K_BACKSPACE):
            # só pergunta se o slot realmente tem um save
            if self.dados[self.indice] is not None:
                self.confirmando = True
        elif evento.key == pg.K_ESCAPE:
            return "voltar"
        return None

    def draw(self, tela):
        self.menu_fundo.desenhar_fundo(tela)

        titulo = self.fonte_titulo.render("Escolha um save", True, COR_TITULO)
        tela.blit(titulo, titulo.get_rect(center=(LARGURA // 2, 36)))

        for i in range(save.NUM_SLOTS):
            ret = pg.Rect(0, 0, 400, 52)
            ret.center = (LARGURA // 2, 100 + i * 60)

            caixa = pg.Surface(ret.size, pg.SRCALPHA)
            caixa.fill((0, 0, 0, 170))
            tela.blit(caixa, ret)

            cor = COR_SELECIONADO if i == self.indice else COR_TEXTO
            pg.draw.rect(tela, cor, ret, 2)

            nome = self.fonte_slot.render(f"Save {i + 1}", True, cor)
            tela.blit(nome, (ret.x + 10, ret.y + 3))

            dados = self.dados[i]
            if dados is None:
                info = self.fonte_info.render("Vazio - novo jogo", True, cor)
                tela.blit(info, (ret.x + 10, ret.y + 28))
            else:
                sala = self.nomes_salas.get(dados.get("sala"), "?")
                sucata = dados.get("sucata", 0)
                tempo = formatar_tempo(dados.get("tempo", 0))

                # embaixo, à esquerda: sala e sucata
                info = self.fonte_info.render(
                    f"{sala}  |  Sucata {sucata}", True, cor)
                tela.blit(info, (ret.x + 10, ret.y + 28))

                # em cima, à direita: cronômetro encostado na borda
                surf_tempo = self.fonte_info.render(tempo, True, cor)
                tela.blit(surf_tempo, surf_tempo.get_rect(
                    topright=(ret.right - 10, ret.y + 8)))

        dica = self.fonte_info.render(
            "Enter: escolher    Del: apagar    Esc: voltar", True, COR_TEXTO)
        tela.blit(dica, dica.get_rect(center=(LARGURA // 2, 258)))

        if self.confirmando:
            # escurece tudo que já foi desenhado
            escuro = pg.Surface(tela.get_size(), pg.SRCALPHA)
            escuro.fill((0, 0, 0, 200))
            tela.blit(escuro, (0, 0))

            caixa = pg.Rect(0, 0, 340, 110)
            caixa.center = (LARGURA // 2, ALTURA // 2)
            pg.draw.rect(tela, (15, 15, 25), caixa)
            pg.draw.rect(tela, COR_SELECIONADO, caixa, 2)

            pergunta = self.fonte_slot.render(
                f"Apagar o Save {self.indice + 1}?", True, COR_SELECIONADO)
            tela.blit(pergunta, pergunta.get_rect(
                center=(LARGURA // 2, caixa.y + 28)))

            aviso = self.fonte_info.render(
                "Isso não pode ser desfeito.", True, COR_TEXTO)
            tela.blit(aviso, aviso.get_rect(
                center=(LARGURA // 2, caixa.y + 58)))

            teclas = self.fonte_info.render(
                "Enter: apagar     Esc: cancelar", True, COR_TEXTO)
            tela.blit(teclas, teclas.get_rect(
                center=(LARGURA // 2, caixa.y + 86)))
