import pygame as pg
from settings import (COR_PLAYER, GRAVIDADE, VEL_PULO, LARGURA, VEL_MAX_QUEDA,
                      TEMPO_DESCER, VEL_DESCER, COR_PLAYER_DASH, VEL_DASH, DASH_COOLDOWN,
                      TEMPO_DASH, TEMPO_COYOTE, PULOS_NO_AR, VEL_PULO_DUPLO, TEMPO_INVENCIVEL_DASH,
                      VEL_CORTE_PULO, VIDA_MAXIMA, TEMPO_INVENCIVEL_DANO, TEMPO_BUFFER_PULO,
                      VEL_VOO)

class Player:
    def __init__(self, x, y):
        self.spawn = pg.Vector2(x, y) # coordenada de spawn para ser feito o respawn quando necessario.
        self.rect = pg.Rect(x, y, 20, 35) # (retângulo) corpo prótotipo do player para colisão e para referencial. 
        self.pos = pg.Vector2(x, y) # vai ser usado para posição e representa a posição atual
        self.vel = pg.Vector2(0, 0) # vai ser usado para velocidade e representa a velocidade atual
        self.velocidade = 150
        self.no_chao = False # identificar pulo ou n
        self.na_plataforma = False # vai se tornar verdadeiro quando o objeto for atravessável
        self.tempo_descer = 0
        self.pulo_antes = False
        self.w_antes = False
        self.direcao = 1 # identificação de direita e esquerda do personagem
        self.tempo_coyote = 0 # tempo de pulo coyote, o coyote time basicamente é uma mecânica classica de jogos plataforma para ajudar na jogabilidade
        # evita que o jogador caia da plataforma toda vez que vai tentar pular na borda
        self.dashando = False # identificar se esta no dash ou n
        self.tempo_dash = 0 # o tempo do dash
        self.dash_cooldown = 0 # tempo de cooldown após o dash
        self.dash_disponivel = True # checar se pode dashar
        self.dash_antes = False # mesma logica do pulo para não dar varios de uma vez so de segurar o botão (A ou D e SHIFT).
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

    # limite_esq/limite_dir: até onde o player pode andar na horizontal.
    # por padrão é a tela, mas a sala atual pode passar a sua própria largura.
    # a queda para fora da sala é tratada no main.py, que sabe voltar para a sala do spawn.
    def update(self, dt, solidos, plataformas, limite_esq=0, limite_dir=LARGURA):
        if not self.vivo: # morre cabou ne papi
            return
        # teclas
        teclas = pg.key.get_pressed() # identificar pressionamento de tecla e qual tecla foi apertada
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
            self._mover(dt, solidos, (), limite_esq, limite_dir)
            self.no_chao = self.na_plataforma = False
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
        if self.dash_cooldown > 0: # cooldown do dash kk
            self.dash_cooldown -= dt
        if self.tempo_invencivel > 0:
            self.tempo_invencivel -= dt

        if self.no_chao: # bloco pra definir a logica do tempo de coyote
            self.tempo_coyote = TEMPO_COYOTE
            self.pulos_no_ar = PULOS_NO_AR
        else:
            self.tempo_coyote = max(0, self.tempo_coyote - dt)

        if self.no_chao and not self.dashando: # permite o dash
            self.dash_disponivel = True

        if direita != esquerda and not self.dashando: # identificar o lado do player, se é esquerda (-1) ou direita (1)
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
            self.pulando = True # o pulando serve para identificar o pulo e maneirar a intensidade dele
            self.tempo_buffer_pulo = 0

        if (shift_apertou and self.dash_disponivel and self.dash_cooldown <= 0 and not self.dashando):
            self.dashando = True # ditar quando é permitido dashar e estabelecer os estados do momento do dash.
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
        self.vel.y = min(self.vel.y, VEL_MAX_QUEDA) # limite de velocidade na queda do player

        self._mover(dt, solidos, plataformas, limite_esq, limite_dir)

        apoio = self._apoio(solidos, plataformas)
        self.no_chao = apoio is not None and self.vel.y >= 0
        self.na_plataforma = (apoio == "plataforma")

        if self.no_chao:
            self.vel.y = 0
            self.pos.y = self.rect.y

    # toda ideia de mudança de posição partem de uma mesma premissa:
    # primeiro a velocidade altera conforme aperto da tecla de movimento.
    # segundo a posição é incrementada pela velocidade "60 vezes por segundo"
    # terceiro a posição é arredondada e atualiza a coordenada do retângulo na tela "60 vezes por segundo"
    def _mover(self, dt, solidos, plataformas, limite_esq, limite_dir):
        # movimento na coordenada x, e colisões em sólidos no eixo x
        self.pos.x += self.vel.x * dt
        self.pos.x = max(limite_esq, min(self.pos.x, limite_dir - self.rect.width)) # evita que o retangulo saia do escopo da tela.
        self.rect.x = round(self.pos.x)
        for s in solidos:
            if self.rect.colliderect(s): # colliderect é uma função para identificar sobreposições entre formas na tela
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
            if (self.vel.y > 0 and self.tempo_descer <= 0 and fundo_antes <=  p.top and self.rect.colliderect(p)):
                self.rect.bottom = p.top
                self.vel.y = 0
                self.pos.y = self.rect.y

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
    def invencivel_dash(self): # no começo (primeiros 0.2 segundos) fica invencivel, ja no finalzinho tem um negocinho...
        return self.dashando and (TEMPO_DASH - self.tempo_dash) < TEMPO_INVENCIVEL_DASH

    # no receber dano ele retorná True se houver dano.
    def receber_dano(self, qtd=10): # qtd se refere a quantidade de dano
        if not self.vivo or self.invencivel:
            return False
        self.vida = max(0, self.vida - qtd)
        if self.vida == 0:
            self.vivo = False
        else:
            self.tempo_invencivel = TEMPO_INVENCIVEL_DANO
        return True
    #logica de cura do player
    def curar(self, qtd): # qtd se refere a quantidade de cura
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
        if self.tempo_invencivel > 0 and int(self.tempo_invencivel * 10) % 2 == 0:
            return
        cor = COR_PLAYER_DASH if self.dashando else COR_PLAYER
        pg.draw.rect(tela, cor, self.rect.move(deslocamento))
