import pygame as pg
from settings import (LARGURA, ALTURA, CUSTO_CURA, CUSTO_ARMADURA, VALOR_CURA,
                      ARMADURA_DURABILIDADE, COR_HUD_FUNDO, COR_HUD_BORDA,
                      COR_HUD_TEXTO, COR_TITULO, COR_TEXTO, COR_SELECIONADO,
                      COR_SUCATA)


# Tela da loja: ela lista os produtos, deixa escolher e comprar.
# o jogo fica parado enquanto ela está aberta (é o estado "loja" no main.py)
class Loja:

    def __init__(self, fonte):
        self.fonte = fonte
        # define cada produto, contendo: (id, nome, custo e descrição)
        self.produtos = [
            ("cura", "Cura", CUSTO_CURA, f"+{VALOR_CURA} de vida"),
            ("armadura", "Armadura", CUSTO_ARMADURA, "aguenta 1 golpe"),
        ]
        self.indice = 0  # define se o produto selecionado
        self.aviso = ""  # define a resposta da última compra (ex.: "Sucata insuficiente"...)
        self.cor_aviso = COR_HUD_TEXTO
        # define a cor da resposta da última compra, ela é uma película escura que cobre o jogo e ela é criada só uma vez.
        self.pelicula = pg.Surface((LARGURA, ALTURA), pg.SRCALPHA)
        self.pelicula.fill((0, 0, 0, 150))

    def abrir(self):
        self.indice = 0
        self.aviso = ""

    # método que devolve se o player vai quer "fechar", "comprar" ou None
    def processar_evento(self, evento):
        if evento.type != pg.KEYDOWN:
            return None
        if evento.key in (pg.K_ESCAPE, pg.K_f):
            return "fechar"
        if evento.key in (pg.K_UP, pg.K_w):
            self.indice = (self.indice - 1) % len(self.produtos)
        elif evento.key in (pg.K_DOWN, pg.K_s):
            self.indice = (self.indice + 1) % len(self.produtos)
        elif evento.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
            return "comprar"
        return None

    # método que respoável pelas compras, ela devolve o quanto de sucata que o player gastou, ao tentar comprar o produto selecionado
    # retorna 0 se não rolou a compra. quem desconta é o arquivo main.py, porque é ele que guarda o total
    def comprar(self, player, sucata_total):
        id_produto, nome, custo, _ = self.produtos[self.indice]

        # primeiro ele confere se você pode pegar o item, para não ter gasto desnecessário
        if id_produto == "cura" and player.vida >= player.vida_maxima:
            return self._recusar("Sua vida já está cheia")
        if id_produto == "armadura" and player.armadura >= ARMADURA_DURABILIDADE:
            return self._recusar("Você já está de armadura")
        if sucata_total < custo:
            return self._recusar("Sucata insuficiente")

        if id_produto == "cura":
            player.curar(VALOR_CURA)
        else:
            player.equipar_armadura(ARMADURA_DURABILIDADE)
        self.aviso = f"{nome} comprada!"
        self.cor_aviso = COR_SELECIONADO
        return custo

    def _recusar(self, mensagem):
        self.aviso = mensagem
        self.cor_aviso = COR_TEXTO
        return 0

    # ele escreve um texto na tela (centralizado em x, ou a partir de x)
    def _texto(self, tela, texto, cor, x, y, centro=False, direita=False):
        img = self.fonte.render(texto, False, cor)
        if centro:
            x -= img.get_width() // 2
        elif direita:
            x -= img.get_width()
        tela.blit(img, (x, y))
        return img.get_height()

    def draw(self, tela, sucata_total):
        tela.blit(self.pelicula, (0, 0))

        painel = pg.Rect(0, 0, 270, 130)
        painel.center = (LARGURA // 2, ALTURA // 2)
        pg.draw.rect(tela, COR_HUD_FUNDO, painel)
        pg.draw.rect(tela, COR_HUD_BORDA, painel, 1)

        y = painel.top + 8
        y += self._texto(tela, "Loja do Mercador", COR_TITULO, painel.centerx, y, centro=True) + 8

        for i, (_, nome, custo, descricao) in enumerate(self.produtos):
            selecionado = (i == self.indice)
            cor = COR_SELECIONADO if selecionado else COR_TEXTO
            marca = ">" if selecionado else " "
            altura = self._texto(tela, f"{marca} {nome} ({descricao})", cor, painel.left + 12, y)
            self._texto(tela, f"{custo}", cor, painel.right - 12, y, direita=True)
            y += altura + 4

        y += 4
        self._texto(tela, f"Total de Sucata: {sucata_total}", COR_SUCATA, painel.left + 12, y)
        if self.aviso:
            self._texto(tela, self.aviso, self.cor_aviso, painel.right - 12, y, direita=True)

        self._texto(tela, "W/S - escolhe   ENTER - compra   ESC - sai", COR_TEXTO,
                    painel.centerx, painel.bottom - 18, centro=True)