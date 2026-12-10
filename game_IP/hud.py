import pygame as pg
from pathlib import Path
from settings import (COR_HUD_TEXTO, TAM_FONTE_HUD, MARGEM_HUD,
                      COR_SUCATA, TAM_ICONE_HUD, TEMPO_TEXTO, VEL_TEXTO,COR_RETRATO, COR_HUD_FUNDO, ESPACO_HUD,
                      COR_BARRA_VIDA, COR_BARRA_ARMADURA, COR_FAIXA_DANO,
                      TEMPO_ESPERA_FAIXA, VEL_FAIXA_DANO, VIDA_MAXIMA,
                      LARGURA, ALTURA, TEMPO_AVISO_HABILIDADE, ACRESCIMO_FONTE_CRITICO, ESPACO_BARRA_VIDA, ESPACO_BARRA_ARMADURA, ESPACO_MOLDURA, TAM_MOLDURA_RETRATO, ALTURA_MOLDURA_BARRA, Y_BARRA_VIDA, Y_BARRA_ARMADURA, Y_ICONE_SUCATA, ATALHOS_HUD, COR_TECLA_ATALHO)


# pasta onde ficam as imagens do HUD: assets/hud/
PASTA_HUD = Path(__file__).parent / "assets" / "hud"

# a imagem da sucata é a mesma do item (assets/colecionaveis/)
PASTA_COLETAVEIS = Path(__file__).parent / "assets" / "colecionaveis"

# carrega uma imagem de uma pasta. se o arquivo não existir devolve None,
# e o HUD desenha sem a imagem (não quebra o jogo de quem não tem o arquivo)
def carregar_png(nome, pasta=PASTA_HUD):
    caminho = pasta / nome
    if caminho.exists():
        return pg.image.load(str(caminho)).convert_alpha()
    return None

# ============================================================
# HUD: as informações fixas na tela
# (retrato, vida, armadura e sucata).
# ============================================================
class HUD:
    def __init__(self):
        # a fonte é criada uma vez só aqui, o draw roda 60x por segundo
        # e criar fonte todo frame deixaria o jogo pesado
        self.fonte = pg.font.Font(None, TAM_FONTE_HUD)
        self.fonte_critico = pg.font.Font(None, TAM_FONTE_HUD + ACRESCIMO_FONTE_CRITICO)
        # molduras em PNG (carregadas uma vez só, pelo mesmo motivo da fonte)
        self.img_moldura = carregar_png("moldura.png")
        self.img_retrato = carregar_png("retrato.png")  # busto do personagem (26x26)
        self.img_barra_vida = carregar_png("barra-de-vida.png")
        self.img_barra_armadura = carregar_png("barra-armadura.png")
        # ícone da sucata: a mesma imagem do item, reduzida pro tamanho do HUD
        img_sucata = carregar_png("sucata.png", PASTA_COLETAVEIS)
        self.img_icone_sucata = None
        if img_sucata:
            self.img_icone_sucata = pg.transform.scale(
                img_sucata, (TAM_ICONE_HUD, TAM_ICONE_HUD))
        # a faixa de dano usa uma vida atrasada que vai em direção a vida atual.
        # a vida começa cheia, igual o player
        self.vida_atrasada = VIDA_MAXIMA
        self.vida_anterior = VIDA_MAXIMA  # para perceber quando a vida caiu
        self.espera_faixa = 0             # tempo da pausa antes de descer para a vida atual

        # dicas de atalhos (canto inferior direito). as duas versões são montadas
        # uma vez só aqui, o draw só desenha a pronta
        self.mostrar_atalhos = True
        self.img_atalhos = self._montar_atalhos(ATALHOS_HUD)
        self.img_atalhos_minimo = self._montar_atalhos([("H", "Dicas")])

    # junta os atalhos numa imagem só, com fundo escuro. a tecla fica amarela e o texto claro
    def _montar_atalhos(self, atalhos):
        pedacos = []
        for tecla, descricao in atalhos:
            pedacos.append(self.fonte.render(tecla, False, COR_TECLA_ATALHO))
            pedacos.append(self.fonte.render(descricao, False, COR_HUD_TEXTO))
        espaco_tecla = 3               # espaço entre a tecla e o que ela faz
        espaco_item = 3 * ESPACO_HUD   # espaço entre um atalho e o próximo
        largura = 0
        for i, img in enumerate(pedacos):
            largura += img.get_width()
            largura += espaco_tecla if i % 2 == 0 else espaco_item
        largura -= espaco_item
        altura = max(img.get_height() for img in pedacos)
        imagem = pg.Surface((largura + 2 * ESPACO_HUD, altura + 2 * ESPACO_HUD), pg.SRCALPHA)
        imagem.fill((*COR_HUD_FUNDO, 190))
        x = ESPACO_HUD
        for i, img in enumerate(pedacos):
            imagem.blit(img, (x, ESPACO_HUD))
            x += img.get_width() + (espaco_tecla if i % 2 == 0 else espaco_item)
        return imagem

    # H liga/desliga o texto de atalhos (o main.py chama)
    def alternar_atalhos(self):
        self.mostrar_atalhos = not self.mostrar_atalhos

    # desenha as dicas no canto inferior DIREITO, logo acima da caixa com o nome da sala
    def desenhar_atalhos(self, tela):
        imagem = self.img_atalhos if self.mostrar_atalhos else self.img_atalhos_minimo
        altura_caixa_nome = self.fonte.get_height() + 2 * ESPACO_HUD
        x = tela.get_width() - MARGEM_HUD - imagem.get_width()
        y = (tela.get_height() - MARGEM_HUD - altura_caixa_nome
             - ESPACO_HUD // 2 - imagem.get_height())
        tela.blit(imagem, (x, y))

    # roda todo frame (o main.py chama). cuida só da vida atrasada.
    def update(self, dt, vida):
        if vida < self.vida_atrasada:
            # tomou dano agora? então reinicia a espera
            if vida < self.vida_anterior:
                self.espera_faixa = TEMPO_ESPERA_FAIXA

            if self.espera_faixa > 0:
                self.espera_faixa -= dt  # ainda esperando, a faixa fica parada
            else:
                # desce devagar, mas o max impede de passar da vida real
                self.vida_atrasada = max(vida, self.vida_atrasada - VEL_FAIXA_DANO * dt)
        else:
            # vida igual ou maior (cura, reviver): a atrasada acompanha direto
            self.vida_atrasada = vida

        self.vida_anterior = vida

    # desenha uma barra (vida ou armadura), sem número, só o tamanho mostra o valor.
    # x, y = canto superior esquerdo | altura muda de uma barra pra outra
    # espaco = (x, y, largura, altura) da parte vazia, dentro da imagem
    # atrasado = valor da faixa de dano (se não passar, não tem faixa)
    def _desenhar_barra(self, tela, moldura, x, y, espaco, atual, maximo, cor, atrasado=None):
        if atrasado is None:
            atrasado = atual

        # o miolo está em coordenadas da imagem, então somo o x e o y da moldura
        # pra achar onde ele fica na tela
        mx, my, largura, altura = espaco
        fundo = pg.Rect(x + mx, y + my, largura, altura)

        # largura do preenchimento = largura do miolo * (valor / maximo)
        prop_atual = max(0, min(atual / maximo, 1))
        prop_atrasada = max(0, min(atrasado / maximo, 1))
        larg_atual = round(largura * prop_atual)
        larg_atrasada = round(largura * prop_atrasada)
        # se ainda tem vida, a barra mostra pelo menos 1 pixel (senão some antes de morrer)
        if atual > 0:
            larg_atual = max(1, larg_atual)

        # a ordem importa: fundo escuro, faixa clara, barra por cima e a moldura
        pg.draw.rect(tela, COR_HUD_FUNDO, fundo)
        pg.draw.rect(tela, COR_FAIXA_DANO, (fundo.x, fundo.y, larg_atrasada, altura))
        pg.draw.rect(tela, cor, (fundo.x, fundo.y, larg_atual, altura))
        if moldura:
            tela.blit(moldura, (x, y))

    # armadura e armadura_max começam em 0 porque o player pode estar sem armadura.
    # a barra dela só aparece quando tiver
    def draw(self, tela, sucata_total, vida, vida_max, armadura=0, armadura_max=0):
        x0, y0 = MARGEM_HUD, MARGEM_HUD

        # retrato: a imagem do personagem dentro do miolo da moldura.
        # sem a imagem, fica o quadrado ciano de antes
        mx, my, largura, altura = ESPACO_MOLDURA
        if self.img_retrato:
            tela.blit(self.img_retrato, (x0 + mx, y0 + my))
        else:
            pg.draw.rect(tela, COR_RETRATO, (x0 + mx, y0 + my, largura, altura))

        # moldura por cima do retrato (se não tiver essa parte, ela nunca aparece)
        if self.img_moldura:
            tela.blit(self.img_moldura, (x0, y0))

        # as barras e a sucata ficam na coluna do lado da moldura
        coluna_x = x0 + TAM_MOLDURA_RETRATO + ESPACO_HUD

        # vida: o topo da parte visível fica na altura do topo da moldura
        self._desenhar_barra(tela, self.img_barra_vida, coluna_x, y0 + Y_BARRA_VIDA, ESPACO_BARRA_VIDA, vida, vida_max, COR_BARRA_VIDA,atrasado=self.vida_atrasada)

        # armadura: logo embaixo da vida, só se tiver.
        # como fica embaixo, a vida nunca muda de lugar
        if armadura > 0:
            self._desenhar_barra(tela, self.img_barra_armadura, coluna_x, y0 + Y_BARRA_ARMADURA, ESPACO_BARRA_ARMADURA, armadura, armadura_max, COR_BARRA_ARMADURA)

        # sucata: o ícone termina na mesma altura da base da moldura
        icone = pg.Rect(coluna_x + 2, y0 + Y_ICONE_SUCATA,
                        TAM_ICONE_HUD, TAM_ICONE_HUD)
        if self.img_icone_sucata:
            tela.blit(self.img_icone_sucata, icone)
        else:
            pg.draw.rect(tela, COR_SUCATA, icone)  # sem a imagem, o quadradinho de antes

        img_contador = self.fonte.render(f"x {sucata_total}", False, COR_HUD_TEXTO)
        tela.blit(img_contador, (icone.right + ESPACO_HUD,
                                 icone.centery - img_contador.get_height() // 2))
        

    def desenhar_nome_sala(self, tela, nome):
        texto = self.fonte.render(nome, False, COR_HUD_TEXTO)
        caixa = texto.get_rect().inflate(2 * ESPACO_HUD, 2 * ESPACO_HUD)
        caixa.bottomright = (
            tela.get_width() - MARGEM_HUD,
            tela.get_height() - MARGEM_HUD,
        )

        pg.draw.rect(tela, COR_HUD_FUNDO, caixa)
        tela.blit(texto, texto.get_rect(center=caixa.center))

# ============================================================
# TEXTO FLUTUANTE: a mensagem que sobe e dessaparece ao coletar um item.
# Vive no MUNDO (junto das sucatas), então acompanha a câmera.
# ============================================================
class TextoFlutuante:
    # x, y        -> onde o texto nasce (posição na SALA, não na tela)
    # mensagem    -> o que vai estar escrito
    # cor         -> cor das letras
    # fonte       -> reaproveitamos a do HUD
    # largura_max -> largura da sala, para o texto não sair pela borda
    def __init__(self, x, y, mensagem, cor, fonte, largura_sala,
                 tempo=TEMPO_TEXTO, velocidade=VEL_TEXTO):
        self.imagem = fonte.render(mensagem, False, cor).convert_alpha()
        self.pos = pg.Vector2(x, y)
        self.largura_sala = largura_sala
        self.tempo_total = tempo
        self.tempo = tempo
        self.velocidade = velocidade
        self.acabou = False

    # Calcula o x onde o texto realmente vai ser desenhado (posição horizntal).
    # Ele tenta ficar centralizado no item, mas se estiver perto demais
    # da borda da sala, é empurrado pra dentro (senão ficaria cortado).
    def _x_dentro_da_sala(self):
        x_centralizado = self.pos.x - self.imagem.get_width() / 2
        limite_direito = self.largura_sala - self.imagem.get_width()
        return max(0, min(x_centralizado, limite_direito))

    # Retângulo que o texto ocupa agora. Serve pra descobrir se um texto
    # está em cima de outro (a gente usa isso pra empilhar as mensagens).
    def retangulo(self):
        return pg.Rect(round(self._x_dentro_da_sala()), round(self.pos.y),
                       self.imagem.get_width(), self.imagem.get_height())
    # dt = delta time (tempo desde o último frame)
    def update(self, dt):
        self.pos.y -= self.velocidade * dt
        self.tempo -= dt
        if self.tempo <= 0:
            self.acabou = True

    # deslocamento: onde a sala começa no canvas (a câmera desenha várias salas juntas)
    def draw(self, tela, deslocamento=(0, 0)):
        self.imagem.set_alpha(max(0, int(255 * self.tempo / self.tempo_total)))
        tela.blit(self.imagem, (round(self._x_dentro_da_sala()) + deslocamento[0],
                                round(self.pos.y) + deslocamento[1]))

# ============================================================
# AVISO DE HABILIDADE: confirmação + instrução de uso, fixa na tela
# (parte de baixo, centralizada) por alguns segundos depois de pegar um item.
# ============================================================
class AvisoHabilidade:
    def __init__(self, fonte, titulo, dica, cor):
        self.linhas = [fonte.render(titulo, False, cor).convert_alpha(),
                       fonte.render(dica, False, COR_HUD_TEXTO).convert_alpha()]
        self.tempo = TEMPO_AVISO_HABILIDADE
        self.acabou = False

    def update(self, dt):
        self.tempo -= dt
        if self.tempo <= 0:
            self.acabou = True

    def draw(self, tela):
        # some só no último segundo
        alpha = max(0, min(255, int(255 * self.tempo)))
        largura = max(img.get_width() for img in self.linhas) + 2 * ESPACO_HUD
        altura = sum(img.get_height() for img in self.linhas) + 2 * ESPACO_HUD
        caixa = pg.Rect(0, 0, largura, altura)
        caixa.midbottom = (LARGURA // 2, ALTURA - 3 * MARGEM_HUD)
        fundo = pg.Surface(caixa.size, pg.SRCALPHA)
        fundo.fill((*COR_HUD_FUNDO, min(alpha, 200)))
        tela.blit(fundo, caixa)
        y = caixa.top + ESPACO_HUD
        for img in self.linhas:
            img.set_alpha(alpha)
            tela.blit(img, (LARGURA // 2 - img.get_width() // 2, y))
            y += img.get_height()
