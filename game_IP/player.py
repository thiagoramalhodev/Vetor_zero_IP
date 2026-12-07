from pathlib import Path

import pygame as pg

from animacao import load_strip, Animation
from settings import (COR_PLAYER, GRAVIDADE, VEL_PULO, LARGURA, VEL_MAX_QUEDA,
                      TEMPO_DESCER, VEL_DESCER, COR_PLAYER_DASH, VEL_DASH, DASH_COOLDOWN,
                      TEMPO_DASH, TEMPO_COYOTE, PULOS_NO_AR, VEL_PULO_DUPLO, TEMPO_INVENCIVEL_DASH,
                      VEL_CORTE_PULO, VIDA_MAXIMA, TEMPO_INVENCIVEL_DANO, TEMPO_BUFFER_PULO,
                      VEL_VOO)

# (adicionado por everton para desenhar o player)
PASTA_PLAYER = Path(__file__).parent / "assets" / "player"
# None = tamanho original; se ficar grande demais, coloque um número, ex.: 48
ALTURA_SPRITE = None
# True mostra o retângulo de colisão por cima do sprite (útil para ajustar)
MOSTRAR_HITBOX = False

# nome: (arquivo, nº de frames, fps, repete?)  -> ajuste o nº de frames de cada uma (adicioando por everton)
ANIMACOES = {
    "idle":   ("idle.png",        6, 6,  True),
    "run":    ("run.png",         8, 12, True),
    "jump":   ("jump.png",        4, 10, False),
    "double": ("double_jump.png", 6, 14, False),
    "dash":   ("dash.png",        4, 16, False),
    "shoot":  ("shoot.png",       4, 14, False),
}

class Player:
    def __init__(self, x, y):
        # coordenada de spawn para ser feito o respawn quando necessario.
        self.spawn = pg.Vector2(x, y)
        # (retângulo) corpo prótotipo do player para colisão e para referencial.
        self.rect = pg.Rect(x, y, 20, 35)
        # vai ser usado para posição e representa a posição atual
        self.pos = pg.Vector2(x, y)
        # vai ser usado para velocidade e representa a velocidade atual
        self.vel = pg.Vector2(0, 0)
        self.velocidade = 150
        self.no_chao = False  # identificar pulo ou n
        self.na_plataforma = False  # vai se tornar verdadeiro quando o objeto for atravessável
        self.tempo_descer = 0
        self.pulo_antes = False
        self.w_antes = False
        self.direcao = 1  # identificação de direita e esquerda do personagem
        self.tempo_coyote = 0  # tempo de pulo coyote, o coyote time basicamente é uma mecânica classica de jogos plataforma para ajudar na jogabilidade
        # evita que o jogador caia da plataforma toda vez que vai tentar pular na borda
        self.dashando = False  # identificar se esta no dash ou n
        self.tempo_dash = 0  # o tempo do dash
        self.dash_cooldown = 0  # tempo de cooldown após o dash
        self.dash_disponivel = True  # checar se pode dashar
        # mesma logica do pulo para não dar varios de uma vez so de segurar o botão (A ou D e SHIFT).
        self.dash_antes = False
        self.direcao_dash = 1
        self.pulos_no_ar = PULOS_NO_AR
        self.pulando = False
        self.vida_maxima = VIDA_MAXIMA
        self.vida = VIDA_MAXIMA
        self.vivo = True
        self.tempo_invencivel = 0
        self.tempo_buffer_pulo = 0
        self.respawn_pendente = False  # o main.py faz o respawn (e troca de sala, se precisar)
        self.voando = False  # voo de desenvolvimento (tecla 0, só com --dev)

        # animação de corrida (8 frames, vinda do PixelLab) (adicionado por everton para desenhar o player)
        # carrega as animações que existirem na pasta (as que faltam são ignoradas) (adcionado por everton)
        self.anims = {}
        for nome, (arquivo, n, fps, loop) in ANIMACOES.items():
            caminho = PASTA_PLAYER / arquivo
            if not caminho.exists():
                continue
            frames = load_strip(str(caminho), n)
            if ALTURA_SPRITE:
                frames = [pg.transform.scale(
                    f, (round(f.get_width() * ALTURA_SPRITE / f.get_height()), ALTURA_SPRITE))
                    for f in frames]
            self.anims[nome] = Animation(frames, fps=fps, loop=loop)
        self.anim_nome = "run"           # animação que está tocando agora
        self.pulou_duplo = False         # para escolher a animação de pulo duplo
        self.tempo_tiro = 0              # tempo restante da animação de tiro
        # linha dos pés dentro da imagem (usa a corrida como referência)
        self.pe_y = max(f.get_bounding_rect().bottom for f in self.anims["run"].frames)

    # limite_esq/limite_dir: até onde o player pode andar na horizontal.
    # por padrão é a tela, mas a sala atual pode passar a sua própria largura.
    # a queda para fora da sala é tratada no main.py, que sabe voltar para a sala do spawn.
    def update(self, dt, solidos, plataformas, limite_esq=0, limite_dir=LARGURA):
        if not self.vivo:  # morre cabou ne papi
            return
        # teclas
        # identificar pressionamento de tecla e qual tecla foi apertada
        teclas = pg.key.get_pressed()
        esquerda = teclas[pg.K_a] or teclas[pg.K_LEFT]
        direita = teclas[pg.K_d] or teclas[pg.K_RIGHT]
        baixo = teclas[pg.K_s] or teclas[pg.K_DOWN]
        espaco = teclas[pg.K_SPACE]
        w = teclas[pg.K_w]
        shift = teclas[pg.K_LSHIFT] or teclas[pg.K_RSHIFT]

        espaco_apertou = espaco and not self.pulo_antes
        w_apertou = w and not self.w_antes
        shift_apertou = shift and not self.dash_antes
        self.pulo_antes = espaco
        self.w_antes = w
        self.dash_antes = shift

        if self.voando:
            # voo de desenvolvimento: sem gravidade; setas/WASD movem nos dois eixos.
            # as colisões com sólidos continuam; plataformas são atravessadas.
            cima = w or teclas[pg.K_UP] or espaco
            self.vel.x = (direita - esquerda) * VEL_VOO
            self.vel.y = (baixo - cima) * VEL_VOO
            if direita != esquerda:
                self.direcao = 1 if direita else -1
            self._mover(dt, solidos, (), limite_esq, limite_dir)
            self.no_chao = self.na_plataforma = False
            self.atualizar_animacao(dt)
            return

        descer = baixo and espaco_apertou
        pulo = (espaco_apertou and not baixo) or w_apertou

        if pulo:
            self.tempo_buffer_pulo = TEMPO_BUFFER_PULO
        else:
            self.tempo_buffer_pulo = max(0, self.tempo_buffer_pulo - dt)
        pulo_pedido = self.tempo_buffer_pulo > 0

        if self.tempo_descer > 0:
            self.tempo_descer -= dt
        if self.dash_cooldown > 0:  # cooldown do dash kk
            self.dash_cooldown -= dt
        if self.tempo_invencivel > 0:
            self.tempo_invencivel -= dt

        if self.no_chao:  # bloco pra definir a logica do tempo de coyote
            self.tempo_coyote = TEMPO_COYOTE
            self.pulos_no_ar = PULOS_NO_AR  # ao tocar o chão, os pulos extras voltam
            self.pulou_duplo = False  # (adicionado por everton)
        else:
            self.tempo_coyote = max(0, self.tempo_coyote - dt)

        if self.no_chao and not self.dashando:  # permite o dash
            self.dash_disponivel = True

        # identificar o lado do player, se é esquerda (-1) ou direita (1)
        if direita != esquerda and not self.dashando:
            self.direcao = 1 if direita else -1

        # ações para cancelar o dash
        pode_descer = descer and self.no_chao and self.na_plataforma
        pode_pular = pulo and self.tempo_coyote > 0
        pode_pulo_duplo = pulo and not pode_pular and self.pulos_no_ar > 0
        atacou = False

        if self.dashando and (pode_descer or pode_pular or pode_pulo_duplo or atacou):
            self.terminar_dash()

        if pode_descer:
            self.tempo_descer = TEMPO_DESCER
            self.vel.y = VEL_DESCER
            self.no_chao = False
            self.tempo_coyote = 0
            self.tempo_buffer_pulo = 0
        elif pode_pular:
            self.vel.y = VEL_PULO
            self.tempo_coyote = 0
            self.pulando = True
            self.tempo_buffer_pulo = 0
        elif pode_pulo_duplo:
            self.vel.y = VEL_PULO_DUPLO
            self.pulos_no_ar -= 1
            self.pulou_duplo = True  # (adicionado por everton)
            self.pulando = True  # o pulando serve para identificar o pulo e maneirar a intensidade dele
            self.tempo_buffer_pulo = 0

        if (shift_apertou and self.dash_disponivel and self.dash_cooldown <= 0 and not self.dashando):
            # ditar quando é permitido dashar e estabelecer os estados do momento do dash.
            self.dashando = True
            self.tempo_dash = TEMPO_DASH
            self.dash_disponivel = False
            self.direcao_dash = self.direcao

        if self.dashando:
            # durante o dash, que podera ocorrer no ar, ainda terá efeito da gravidade sobre o player
            self.tempo_dash -= dt
            self.vel.x = self.direcao_dash * VEL_DASH
            if self.tempo_dash <= 0:
                self.terminar_dash()
        else:
            self.vel.x = (direita - esquerda) * self.velocidade

        if self.pulando:
            if self.vel.y >= 0:
                self.pulando = False
            elif not (espaco or w) and self.vel.y < VEL_CORTE_PULO:
                self.vel.y = VEL_CORTE_PULO

        # mecanica de gravidade pra o personagem voltar ao chão.
        self.vel.y += GRAVIDADE * dt
        # limite de velocidade na queda do player
        self.vel.y = min(self.vel.y, VEL_MAX_QUEDA)

        self._mover(dt, solidos, plataformas, limite_esq, limite_dir)

        apoio = self._apoio(solidos, plataformas)
        self.no_chao = apoio is not None and self.vel.y >= 0
        self.na_plataforma = (apoio == "plataforma")

        if self.no_chao:
            self.vel.y = 0
            self.pos.y = self.rect.y
        self.atualizar_animacao(dt)

    # toda ideia de mudança de posição partem de uma mesma premissa:
    # primeiro a velocidade altera conforme aperto da tecla de movimento.
    # segundo a posição é incrementada pela velocidade "60 vezes por segundo"
    # terceiro a posição é arredondada e atualiza a coordenada do retângulo na tela "60 vezes por segundo"
    def _mover(self, dt, solidos, plataformas, limite_esq, limite_dir):
        # movimento na coordenada x, e colisões em sólidos no eixo x
        self.pos.x += self.vel.x * dt
        # evita que o retangulo saia do escopo da tela.
        self.pos.x = max(limite_esq, min(
            self.pos.x, limite_dir - self.rect.width))
        self.rect.x = round(self.pos.x)
        for s in solidos:
            # colliderect é uma função para identificar sobreposições entre formas na tela
            if self.rect.colliderect(s):
                # a ideia é usar para identificar a colisão de superfícies.

                if self.vel.x > 0:
                    self.rect.right = s.left
                elif self.vel.x < 0:
                    self.rect.left = s.right
                self.pos.x = self.rect.x

        # movimentos na coordenada y, colisões em solidos no eixo y e plataformas
        fundo_antes = self.rect.bottom
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)

        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.y > 0:
                    self.rect.bottom = s.top
                elif self.vel.y < 0:
                    self.rect.top = s.bottom
                self.vel.y = 0
                self.pos.y = self.rect.y

        for p in plataformas:
            if (self.vel.y > 0 and self.tempo_descer <= 0 and fundo_antes <= p.top and self.rect.colliderect(p)):
                self.rect.bottom = p.top
                self.vel.y = 0
                self.pos.y = self.rect.y

    def atirar(self):
        # chame este método quando o jogador atirar (o tiro em si é feito em outro lugar)
        self.tempo_tiro = 0.3
        if "shoot" in self.anims:
            self.anims["shoot"].reset()

    def atualizar_animacao(self, dt):
        if self.tempo_tiro > 0:
            self.tempo_tiro -= dt
        # escolhe a animação por prioridade
        if self.dashando:
            nome = "dash"
        elif self.tempo_tiro > 0:
            nome = "shoot"
        elif not self.no_chao:
            nome = "double" if self.pulou_duplo else "jump"
        elif self.vel.x != 0:
            nome = "run"
        else:
            nome = "idle"
        # se essa animação ainda não existe, usa a corrida
        if nome not in self.anims:
            nome = "run"
        # ao trocar de animação, recomeça do primeiro frame
        if nome != self.anim_nome:
            self.anim_nome = nome
            self.anims[nome].reset()
        # a corrida só anda quando ele realmente se move; as outras tocam sempre
        if nome == "run" and self.vel.x == 0:
            self.anims[nome].reset()
        else:
            self.anims[nome].update(dt)

    def _apoio(self, solidos, plataformas):
        sensor = self.rect.move(0, 1)
        for s in solidos:
            if sensor.colliderect(s):
                return "solido"
        if self.tempo_descer <= 0:
            for p in plataformas:
                if sensor.colliderect(p) and self.rect.bottom <= p.top:
                    return "plataforma"
        return None

    def terminar_dash(self):
        self.dashando = False
        self.tempo_dash = 0
        self.dash_cooldown = DASH_COOLDOWN

    @property
    def invencivel(self):
        # fica invencivel com o rolamento exceto no finalzinho,, ai tem um negocinho...
        return self.invencivel_dash or self.tempo_invencivel > 0

    @property
    # no começo (primeiros 0.2 segundos) fica invencivel, ja no finalzinho tem um negocinho...
    def invencivel_dash(self):
        return self.dashando and (TEMPO_DASH - self.tempo_dash) < TEMPO_INVENCIVEL_DASH

    # no receber dano ele retorná True se houver dano.
    def receber_dano(self, qtd=10):  # qtd se refere a quantidade de dano
        if not self.vivo or self.invencivel:
            return False
        self.vida = max(0, self.vida - qtd)
        if self.vida == 0:
            self.vivo = False
        else:
            self.tempo_invencivel = TEMPO_INVENCIVEL_DANO
        return True
    # logica de cura do player

    def curar(self, qtd):  # qtd se refere a quantidade de cura
        if self.vivo:
            self.vida = min(self.vida_maxima, self.vida + qtd)

    def reviver(self):
        self.vida = self.vida_maxima
        self.vivo = True
        self.tempo_invencivel = 0
        self.respawn()

    # liga/desliga o voo. Ao desligar, zera a velocidade e volta à física normal.
    def alternar_voo(self):
        self.voando = not self.voando
        self.vel.update(0, 0)
        self.tempo_descer = 0
        self.no_chao = self.na_plataforma = False
        self.dashando = False
        self.tempo_dash = 0
        self.pulando = False
        self.tempo_buffer_pulo = 0

    def respawn(self):
        self.respawn_pendente = False
        self.pos.update(self.spawn)
        self.rect.topleft = (round(self.pos.x), round(self.pos.y))
        self.vel.update(0, 0)
        self.tempo_descer = 0
        self.tempo_coyote = 0
        self.dashando = False
        self.tempo_dash = 0
        self.dash_cooldown = 0
        self.pulos_no_ar = PULOS_NO_AR
        self.pulando = False
        self.tempo_buffer_pulo = 0
        self.no_chao = False
        self.na_plataforma = False

    def transladar(self, dx, dy):
        self.pos += (dx, dy)
        self.rect.move_ip(dx, dy)

    # desenha os elementos postos no player e seus atributos na tela.
    # deslocamento: onde a sala atual começa no canvas (vem da câmera).
    def draw(self, tela, deslocamento=(0, 0)):
        # pisca enquanto está invencível depois de levar dano (vem da main)
        if self.tempo_invencivel > 0 and int(self.tempo_invencivel * 10) % 2 == 0:
            return
        img = self.anims[self.anim_nome].imagem
        if self.direcao == -1:
            img = pg.transform.flip(img, True, False)
        rect_tela = self.rect.move(deslocamento)
        x = rect_tela.centerx - img.get_width() // 2
        y = rect_tela.bottom - self.pe_y
        tela.blit(img, (x, y))
        if MOSTRAR_HITBOX:
            cor = COR_PLAYER_DASH if self.dashando else COR_PLAYER
            pg.draw.rect(tela, cor, rect_tela, 1)
