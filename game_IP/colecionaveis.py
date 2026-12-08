import pygame as pg
from settings import (TAM_COLETAVEL, COR_SUCATA, VALOR_SUCATA, MSG_SUCATA, COR_CURA, VALOR_CURA, MSG_CURA, COR_ARMADURA, ARMADURA_DURABILIDADE, MSG_ARMADURA, LARGURA_ITEM_ARMADURA, ALTURA_ITEM_ARMADURA)

# Classe BASE: tudo o que é colecionável tem em comum:
# um retângulo (posição + tamanho), uma cor, um texto flutuante e se já foi pego

class Colecionavel:

    def __init__(self, x, y, cor, mensagem, largura=TAM_COLETAVEL, altura=TAM_COLETAVEL):

        # Retângulo do item: guarda POSIÇÃO (x, y) e TAMANHO (largura, altura).
        # Usado pra desenhar o item e pra detectar se o player encostou nele.
        self.rect = pg.Rect(x, y, TAM_COLETAVEL, TAM_COLETAVEL)
        # cor do quadrado
        self.cor = cor
        self.mensagem = mensagem # "mensagem" é o texto que aparece quando o item é coletado.
        self.coletado = False  # quando virar True, o main.py remove o item

    # aciona quando o jogador encostar no item
    def coletar(self):
        self.coletado = True

    # desenha o item na tela
    # tela é o canvas, a superfice onde vamos desenhar no main.py
    def draw(self, tela):
        pg.draw.rect(tela, self.cor, self.rect)


# Sucata HERDA de Colecionavel: ganha rect, cor, coletar() e draw().
class Sucata(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_SUCATA, f"+{VALOR_SUCATA} {MSG_SUCATA}")  # chama o __init__ da classe base
        self.valor = VALOR_SUCATA


# Cura também herda de Colecionavel, igual a Sucata.
# o que muda é só a cor, a mensagem e o valor (quanto de vida recupera)
class Cura(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_CURA, f"+{VALOR_CURA} {MSG_CURA}")
        self.valor = VALOR_CURA

# Armadura também herda de Colecionavel, igual a Sucata e Cura.
# o valor dela é a durabilidade: quantos golpes ela aguenta antes de quebrar
# Ela é maior do que os outros colecionáveis
class Armadura(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_ARMADURA, MSG_ARMADURA, LARGURA_ITEM_ARMADURA, ALTURA_ITEM_ARMADURA)
        self.valor = ARMADURA_DURABILIDADE
