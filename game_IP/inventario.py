import pygame as pg
from settings import (LARGURA, ALTURA, VALOR_CURA, ARMADURA_DURABILIDADE,
                      COR_CURA, COR_ARMADURA, COR_HUD_FUNDO, COR_HUD_BORDA,
                      COR_HUD_TEXTO, COR_TITULO, COR_TEXTO, COR_SELECIONADO,
                      MAX_ITEM_INVENTARIO, LARGURA_SLOT, ALTURA_SLOT,
                      TAM_IMG_INVENTARIO, COR_SLOT_INVENTARIO, ESPACO_HUD)
from colecionaveis import carregar_imagem

# os itens que podem ficar guardados. a imagem é a mesma do colecionável
ITENS = [
    {"id": "cura", "nome": "Cura", "descricao": f"Recupera {VALOR_CURA} de vida",
     "arquivo": "item-cura.png", "cor": COR_CURA},
    {"id": "armadura", "nome": "Armadura", "descricao": f"Aguenta {ARMADURA_DURABILIDADE} golpe(s)",
     "arquivo": "armadura.png", "cor": COR_ARMADURA},
]


# Inventário do player: guarda quantos itens ele tem e deixa usar quando quiser.
# o jogo fica parado enquanto ele está aberto (estado "inventario" no main.py)
class Inventario:

    def __init__(self, fonte):
        self.fonte = fonte
        self.quantidade = {item["id"]: 0 for item in ITENS}  # começa vazio
        self.indice = 0  # item selecionado
        self.aviso = ""  # resposta do último uso ("Sua vida já está cheia"...)
        self.cor_aviso = COR_HUD_TEXTO

        # película escura que cobre o jogo (criada uma vez só)
        self.pelicula = pg.Surface((LARGURA, ALTURA), pg.SRCALPHA)
        self.pelicula.fill((0, 0, 0, 150))

        # imagem de cada item, e uma versão apagada pra quando a quantidade é 0
        self.imagens = {}
        self.imagens_apagadas = {}
        for item in ITENS:
            img = carregar_imagem(item["arquivo"], TAM_IMG_INVENTARIO, TAM_IMG_INVENTARIO)
            if img is None:  # sem o arquivo, vira um quadrado da cor do item
                img = pg.Surface((TAM_IMG_INVENTARIO, TAM_IMG_INVENTARIO)).convert()
                img.fill(item["cor"])
            apagada = img.copy()
            apagada.set_alpha(70)
            self.imagens[item["id"]] = img
            self.imagens_apagadas[item["id"]] = apagada

    def abrir(self):
        self.aviso = ""

    # cabe mais um desse item? (o main e a loja usam pra não passar do limite)
    def tem_espaco(self, id_item):
        return self.quantidade[id_item] < MAX_ITEM_INVENTARIO

    def adicionar(self, id_item, qtd=1):
        self.quantidade[id_item] = min(MAX_ITEM_INVENTARIO,
                                       self.quantidade[id_item] + qtd)

    # devolve "fechar", "usar" ou None
    def processar_evento(self, evento):
        if evento.type != pg.KEYDOWN:
            return None
        if evento.key in (pg.K_ESCAPE, pg.K_i):
            return "fechar"
        if evento.key in (pg.K_LEFT, pg.K_a):
            self.indice = (self.indice - 1) % len(ITENS)
            self.aviso = ""
        elif evento.key in (pg.K_RIGHT, pg.K_d):
            self.indice = (self.indice + 1) % len(ITENS)
            self.aviso = ""
        elif evento.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
            return "usar"
        return None

    # usa o item selecionado no player. só gasta se o item servir de verdade
    def usar(self, player):
        item = ITENS[self.indice]
        id_item = item["id"]

        if self.quantidade[id_item] <= 0:
            return self._recusar("Você não tem esse item")
        if id_item == "cura" and player.vida >= player.vida_maxima:
            return self._recusar("Sua vida já está cheia")
        if id_item == "armadura" and player.armadura >= ARMADURA_DURABILIDADE:
            return self._recusar("Você já está de armadura")

        if id_item == "cura":
            player.curar(VALOR_CURA)
        else:
            player.equipar_armadura(ARMADURA_DURABILIDADE)
        self.quantidade[id_item] -= 1
        self.aviso = f"{item['nome']} usada!"
        self.cor_aviso = COR_SELECIONADO

    def _recusar(self, mensagem):
        self.aviso = mensagem
        self.cor_aviso = COR_TEXTO

    # escreve um texto (centralizado em x se centro=True) e devolve a altura dele
    def _texto(self, tela, texto, cor, x, y, centro=False):
        img = self.fonte.render(texto, False, cor)
        if centro:
            x -= img.get_width() // 2
        tela.blit(img, (x, y))
        return img.get_height()

    def draw(self, tela):
        tela.blit(self.pelicula, (0, 0))

        painel = pg.Rect(0, 0, 300, 170)
        painel.center = (LARGURA // 2, ALTURA // 2)
        pg.draw.rect(tela, COR_HUD_FUNDO, painel)
        pg.draw.rect(tela, COR_HUD_BORDA, painel, 1)

        y = painel.top + 8
        y += self._texto(tela, "Inventário", COR_TITULO, painel.centerx, y, centro=True) + 8

        # fileira de caixinhas, centralizada no painel
        espaco = 2 * ESPACO_HUD
        largura_fila = len(ITENS) * LARGURA_SLOT + (len(ITENS) - 1) * espaco
        x = painel.centerx - largura_fila // 2
        for i, item in enumerate(ITENS):
            id_item = item["id"]
            qtd = self.quantidade[id_item]
            slot = pg.Rect(x, y, LARGURA_SLOT, ALTURA_SLOT)

            # o selecionado ganha a borda amarela
            pg.draw.rect(tela, COR_SLOT_INVENTARIO, slot)
            if i == self.indice:
                pg.draw.rect(tela, COR_SELECIONADO, slot, 2)
            else:
                pg.draw.rect(tela, COR_HUD_BORDA, slot, 1)

            # imagem no alto da caixinha (apagada se não tem nenhum) e a quantidade embaixo
            img = self.imagens[id_item] if qtd > 0 else self.imagens_apagadas[id_item]
            tela.blit(img, img.get_rect(midtop=(slot.centerx, slot.top + 4)))
            cor_qtd = COR_HUD_TEXTO if qtd > 0 else COR_TEXTO
            self._texto(tela, f"x{qtd}", cor_qtd, slot.centerx, slot.bottom - 16, centro=True)
            x += LARGURA_SLOT + espaco

        # nome e descrição do item selecionado
        y += ALTURA_SLOT + 8
        selecionado = ITENS[self.indice]
        y += self._texto(tela, selecionado["nome"], COR_SELECIONADO, painel.centerx, y, centro=True)
        y += self._texto(tela, selecionado["descricao"], COR_TEXTO, painel.centerx, y, centro=True) + 4
        if self.aviso:
            self._texto(tela, self.aviso, self.cor_aviso, painel.centerx, y, centro=True)

        self._texto(tela, "A/D - escolhe   ENTER - usa   ESC - sai", COR_TEXTO,
                    painel.centerx, painel.bottom - 18, centro=True)