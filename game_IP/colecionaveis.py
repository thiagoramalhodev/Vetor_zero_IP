import math
from pathlib import Path
import pygame as pg

from settings import (TAM_COLETAVEL, COR_SUCATA, VALOR_SUCATA, MSG_SUCATA, COR_CURA, VALOR_CURA, MSG_CURA, TAM_ITEM_HABILIDADE, COR_GANCHO, COR_GARRAS, MSG_GANCHO, DICA_GANCHO,MSG_GARRAS, DICA_GARRAS, COR_ARMADURA, ARMADURA_DURABILIDADE, MSG_ARMADURA, LARGURA_ITEM_ARMADURA, ALTURA_ITEM_ARMADURA)

# pasta onde ficam as imagens dos itens: assets/colecionaveis/
PASTA_COLETAVEIS = Path(__file__).parent / "assets" / "colecionaveis"

# guarda as imagens já carregadas, pra não abrir o arquivo toda vez que cria um item
_imagens = {}

# carrega a imagem e redimensiona pro tamanho do item. se o arquivo não existir,
# devolve None e o item continua aparecendo como quadradinho colorido
def carregar_imagem(arquivo, largura, altura):
    chave = (arquivo, largura, altura)
    if chave not in _imagens:
        caminho = PASTA_COLETAVEIS / arquivo
        if caminho.exists():
            img = pg.image.load(str(caminho)).convert_alpha()
            # transform.scale não suaviza, então os pixels continuam nítidos
            _imagens[chave] = pg.transform.scale(img, (largura, altura))
        else:
            _imagens[chave] = None
    return _imagens[chave]

# Classe BASE: tudo o que é colecionável tem em comum:
# um retângulo (posição + tamanho), uma cor, um texto flutuante, uma imagem e se já foi pego

class Colecionavel:

    def __init__(self, x, y, cor, mensagem, largura=TAM_COLETAVEL, altura=TAM_COLETAVEL, arquivo=None):

        # Retângulo do item: guarda POSIÇÃO (x, y) e TAMANHO (largura, altura).
        # Usado pra desenhar o item e pra detectar se o player encostou nele.
        self.rect = pg.Rect(x, y, largura, altura)
        # cor do quadrado
        self.cor = cor
        self.mensagem = mensagem # "mensagem" é o texto que aparece quando o item é coletado.
        self.coletado = False  # quando virar True, o main.py remove o item
        self.imagem = carregar_imagem(arquivo, largura, altura) if arquivo else None

    # aciona quando o jogador encostar no item
    def coletar(self):
        self.coletado = True

    # desenha o item na tela ou um quadrado, se nn tiver imagem
    # tela é o canvas, a superfice onde vamos desenhar no main.py
    def draw(self, tela):
        if self.imagem:
            tela.blit(self.imagem, self.rect)
        else:
            pg.draw.rect(tela, self.cor, self.rect)


# Sucata HERDA de Colecionavel: ganha rect, cor, coletar() e draw().
class Sucata(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_SUCATA, f"+{VALOR_SUCATA} {MSG_SUCATA}", arquivo="sucata.png")  # chama o __init__ da classe base
        self.valor = VALOR_SUCATA


# Cura também herda de Colecionavel, igual a Sucata.
# o que muda é só a cor, a mensagem e o valor (quanto de vida recupera)
class Cura(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_CURA, f"+{VALOR_CURA} {MSG_CURA}", arquivo="item-cura.png")
        self.valor = VALOR_CURA

# Armadura também herda de Colecionavel, igual a Sucata e Cura.
# o valor dela é a durabilidade: quantos golpes ela aguenta antes de quebrar
# Ela é maior do que os outros colecionáveis
class Armadura(Colecionavel):

    def __init__(self, x, y):
        super().__init__(x, y, COR_ARMADURA, MSG_ARMADURA, LARGURA_ITEM_ARMADURA, ALTURA_ITEM_ARMADURA, arquivo="armadura.png")
        self.valor = ARMADURA_DURABILIDADE

# Item de habilidade: libera uma mecânica nova para o resto da partida.
# habilidade = "gancho" ou "garras" (o main.py liga a habilidade no player).
# dica = instrução curta de uso, mostrada no HUD logo depois de pegar.
class ItemHabilidade(Colecionavel):

    def __init__(self, x, y, habilidade, cor, mensagem, dica):
        super().__init__(x, y, cor, mensagem)
        self.rect.size = (TAM_ITEM_HABILIDADE, TAM_ITEM_HABILIDADE)
        self.habilidade = habilidade
        self.dica = dica
        self.tempo = 0  # usado só para o item flutuar um pouquinho

    def update(self, dt):
        self.tempo += dt

    # desenhado com formas simples (sem asset novo): moldura + símbolo
    def draw(self, tela):
        flutua = round(math.sin(self.tempo * 3) * 1.5)
        r = self.rect.move(0, flutua)
        pg.draw.rect(tela, (20, 25, 35), r)
        pg.draw.rect(tela, self.cor, r, 1)
        if self.habilidade == "gancho":
            # haste + ponta curva do gancho
            pg.draw.line(tela, self.cor, (r.centerx, r.top + 2), (r.centerx, r.bottom - 4))
            pg.draw.arc(tela, self.cor, (r.centerx - 5, r.bottom - 7, 6, 5), math.pi, 2 * math.pi)
        else:
            # três garras
            for i in (-3, 0, 3):
                pg.draw.line(tela, self.cor, (r.centerx + i - 1, r.top + 3),
                             (r.centerx + i + 1, r.bottom - 3))


def criar_gancho(x, y):
    return ItemHabilidade(x, y, "gancho", COR_GANCHO, MSG_GANCHO, DICA_GANCHO)


def criar_garras(x, y):
    return ItemHabilidade(x, y, "garras", COR_GARRAS, MSG_GARRAS, DICA_GARRAS)
