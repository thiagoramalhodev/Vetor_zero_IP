import math
from pathlib import Path
import pygame as pg
import random
from settings import (TAM_COLETAVEL, COR_SUCATA, VALOR_SUCATA, MSG_SUCATA, COR_CURA, VALOR_CURA, MSG_CURA, TAM_ITEM_HABILIDADE, COR_GANCHO, COR_GARRAS, MSG_GANCHO, DICA_GANCHO,MSG_GARRAS, DICA_GARRAS, COR_ARMADURA, ARMADURA_DURABILIDADE, MSG_ARMADURA, LARGURA_ITEM_ARMADURA, ALTURA_ITEM_ARMADURA, GRAVIDADE, VEL_MAX_QUEDA, DROP_PULO, DROP_ESPALHA)

# pasta onde ficam as imagens dos itens: assets/colecionaveis/
PASTA_COLETAVEIS = Path(__file__).parent / "assets" / "colecionaveis"

# guarda as imagens já carregadas, pra não abrir o arquivo toda vez que cria um item
_imagens = {}

# carrega a imagem e redimensiona para o tamanho do item. se o arquivo não existir,
# ela devolve None e o item continua aparecendo como um quadrado colorido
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

    # método em que só afeta a sucata que dropa ao eliminar os inimigos, fazendo ela mexer, a sucata parada no mapa não faz nada no update.
    def update(self, dt, solidos, plataformas, altura_sala):
        pass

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
        super().__init__(x, y, cor, mensagem, TAM_ITEM_HABILIDADE, TAM_ITEM_HABILIDADE)
        self.imagem = carregar_imagem(f"{habilidade}.png", 16, 16)
        self.habilidade = habilidade
        self.dica = dica
        self.tempo = 0  # usado só para o item flutuar um pouquinho

    def update(self, dt):
        self.tempo += dt

    def draw(self, tela):
        flutua = round(math.sin(self.tempo * 3) * 1.5)
        r = self.rect.move(0, flutua)
        if self.imagem is None:
            pg.draw.rect(tela, self.cor, r)
            return

        # O sprite sobe 2 px para caber acima do pedestal durante a flutuação.
        destino = self.imagem.get_rect(center=(r.centerx, r.centery - 2))
        tela.blit(self.imagem, destino)


def criar_gancho(x, y):
    return ItemHabilidade(x, y, "gancho", COR_GANCHO, MSG_GANCHO, DICA_GANCHO)


def criar_garras(x, y):
    return ItemHabilidade(x, y, "garras", COR_GARRAS, MSG_GARRAS, DICA_GARRAS)

# Classe da Sucata que sai de um inimigo ao ser morto: ela pula, cai e fica parada no chão.
# o resto da lógica é igual à Sucata (mesma imagem, mesmo valor)
class SucataSolta(Sucata):

    def __init__(self, x, y):
        super().__init__(x, y)
        self.pos = pg.Vector2(x, y)  # define a posição dela com decimal, para o movimento ficar mais suave
        self.vel = pg.Vector2(random.uniform(-DROP_ESPALHA, DROP_ESPALHA), DROP_PULO)
        self.parada = False

    def update(self, dt, solidos, plataformas, altura_sala):
        if self.parada:
            return
        self.vel.y = min(self.vel.y + GRAVIDADE * dt, VEL_MAX_QUEDA)

        # movimento na coordenada x, parando nas paredes
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.x > 0:
                    self.rect.right = s.left
                else:
                    self.rect.left = s.right
                self.pos.x = self.rect.x
                self.vel.x = 0

        # movimento na coordenada y: chão para a sucata, teto faz ela cair
        fundo_antes = self.rect.bottom
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.y > 0:
                    self.rect.bottom = s.top
                    self.parada = True
                else:
                    self.rect.top = s.bottom
                self.vel.y = 0
                self.pos.y = self.rect.y
        # as plataformas só seguram quando ela está caindo por cima (igual o player)
        for p in plataformas:
            if self.vel.y > 0 and fundo_antes <= p.top and self.rect.colliderect(p):
                self.rect.bottom = p.top
                self.vel.y = 0
                self.pos.y = self.rect.y
                self.parada = True

        if self.rect.top > altura_sala + 200:
            self.coletado = True  # define que, se cair num buraco ela some