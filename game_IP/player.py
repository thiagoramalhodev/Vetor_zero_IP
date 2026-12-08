from pathlib import Path

import pygame as pg

from animacao import load_strip, Animation
from settings import (COR_PLAYER, GRAVIDADE, VEL_PULO, LARGURA, VEL_MAX_QUEDA,
                      TEMPO_DESCER, VEL_DESCER, COR_PLAYER_DASH, VEL_DASH, DASH_COOLDOWN,
                      TEMPO_DASH, TEMPO_COYOTE, PULOS_NO_AR, VEL_PULO_DUPLO, TEMPO_INVENCIVEL_DASH,
                      VEL_CORTE_PULO, VIDA_MAXIMA, TEMPO_INVENCIVEL_DANO, TEMPO_BUFFER_PULO,
                      VEL_VOO, ALCANCE_GANCHO, CORDA_MIN, CORDA_MAX, VEL_RECOLHER_CORDA,
                      ACEL_BALANCO, VEL_MAX_BALANCO, ACEL_AR_IMPULSO, ARRASTO_AR_IMPULSO,
                      COR_CORDA, VEL_SUBIR_PAREDE, VEL_DESCER_PAREDE, VEL_TOPO_PAREDE,
                      TEMPO_SEM_AGARRE)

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

        # habilidades liberadas pelos itens (valem a partida inteira, inclusive
        # depois de cair, morrer ou trocar de sala)
        self.tem_gancho = False
        self.tem_garras = False
        # gancho: ponto da argola (None = solto) e comprimento atual da corda
        self.gancho = None
        self.comprimento_corda = 0
        # cada vez que segura E só vale uma conexão: soltar (ou perder a corda)
        # exige soltar E e apertar de novo, para não pular sozinho de argola em argola
        self.e_usado = False
        # depois de soltar a corda, o impulso horizontal continua até pousar
        self.impulso = False
        # garras: lado da parede em que está agarrado (-1 esquerda, 1 direita, 0 nenhum)
        self.agarrado = 0
        self.tempo_sem_agarre = 0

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
    # ancoragens: pontos (x, y) das argolas da sala atual (para o gancho).
    # agarres: retângulos das paredes marcadas alcançáveis (para as garras).
    def update(self, dt, solidos, plataformas, limite_esq=0, limite_dir=LARGURA,
               ancoragens=(), agarres=()):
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
        cima = w or teclas[pg.K_UP]
        tecla_e = teclas[pg.K_e]
        shift = teclas[pg.K_LSHIFT] or teclas[pg.K_RSHIFT]

        espaco_apertou = espaco and not self.pulo_antes
        w_apertou = w and not self.w_antes
        shift_apertou = shift and not self.dash_antes
        self.pulo_antes = espaco
        self.w_antes = w
        self.dash_antes = shift
        if not tecla_e:
            self.e_usado = False  # soltou E: o próximo aperto pode prender de novo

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

        # temporizadores (rodam também pendurado ou agarrado)
        if self.tempo_descer > 0:
            self.tempo_descer -= dt
        if self.dash_cooldown > 0:  # cooldown do dash kk
            self.dash_cooldown -= dt
        if self.tempo_invencivel > 0:
            self.tempo_invencivel -= dt

        # ---------- GANCHO ----------
        if self.gancho is not None and not tecla_e:
            self.soltar_gancho()  # soltou E: mantém o impulso do balanço
            self.impulso = True
        if (self.gancho is None and tecla_e and not self.e_usado and self.tem_gancho):
            alvo = self._escolher_ancoragem(ancoragens, solidos)
            if alvo is not None:
                self._prender_gancho(alvo)
        if self.gancho is not None:
            self._balancar(dt, direita - esquerda, solidos, plataformas,
                           limite_esq, limite_dir)
            return

        # ---------- GARRAS ----------
        if self.tempo_sem_agarre > 0:
            self.tempo_sem_agarre -= dt
        lado_apertado = direita - esquerda
        if (self.tem_garras and lado_apertado != 0 and not self.dashando
                and self.tempo_sem_agarre <= 0
                and self._encostado_em_agarre(lado_apertado, agarres)):
            if not self.agarrado:
                self._comecar_agarre(lado_apertado)
            if espaco_apertou and not baixo:
                # pulo a partir da parede: solta e pula normalmente
                self.agarrado = 0
                self.tempo_sem_agarre = TEMPO_SEM_AGARRE
                self.vel.y = VEL_PULO
                self.pulando = True
                self.tempo_buffer_pulo = 0
                espaco_apertou = w_apertou = False  # este aperto já foi usado
            else:
                self._escalar(dt, cima, baixo, solidos, plataformas,
                              limite_esq, limite_dir, agarres)
                return
        elif self.agarrado:
            self.agarrado = 0  # soltou a direção ou perdeu a parede

        descer = baixo and espaco_apertou
        pulo = (espaco_apertou and not baixo) or w_apertou

        if pulo:
            self.tempo_buffer_pulo = TEMPO_BUFFER_PULO
        else:
            self.tempo_buffer_pulo = max(0, self.tempo_buffer_pulo - dt)
        pulo_pedido = self.tempo_buffer_pulo > 0

        if self.no_chao:  # bloco pra definir a logica do tempo de coyote
            self.impulso = False  # pousou: o impulso do gancho acaba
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
            self.impulso = False

        if self.dashando:
            # durante o dash, que podera ocorrer no ar, ainda terá efeito da gravidade sobre o player
            self.tempo_dash -= dt
            self.vel.x = self.direcao_dash * VEL_DASH
            if self.tempo_dash <= 0:
                self.terminar_dash()
        elif self.impulso:
            self._controle_com_impulso(dt, direita - esquerda)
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

        self._mover(dt, solidos, plataformas, limite_esq, limite_dir,
                    parar_x=self.impulso)
        self._atualizar_apoio(solidos, plataformas)
        self.atualizar_animacao(dt)

    def _atualizar_apoio(self, solidos, plataformas):
        apoio = self._apoio(solidos, plataformas)
        self.no_chao = apoio is not None and self.vel.y >= 0
        self.na_plataforma = (apoio == "plataforma")

        if self.no_chao:
            self.vel.y = 0
            self.pos.y = self.rect.y

    # ---------- gancho ----------

    # centro do corpo: é nele que a corda se prende
    def _centro(self):
        return pg.Vector2(self.pos.x + self.rect.width / 2,
                          self.pos.y + self.rect.height / 2)

    # argola válida: dentro do alcance e sem sólido no caminho da corda.
    # dá preferência à argola para onde o player está virado, depois à mais perto.
    def _escolher_ancoragem(self, ancoragens, solidos):
        centro = self._centro()
        melhor, chave_melhor = None, None
        for ponto in ancoragens:
            alvo = pg.Vector2(ponto)
            distancia = centro.distance_to(alvo)
            if distancia > ALCANCE_GANCHO:
                continue
            linha = (centro, alvo)
            if any(s.clipline(*linha) for s in solidos):
                continue
            atras = (alvo.x - centro.x) * self.direcao < 0
            chave = (atras, distancia)
            if chave_melhor is None or chave < chave_melhor:
                melhor, chave_melhor = alvo, chave
        return melhor

    def _prender_gancho(self, ponto):
        self.gancho = pg.Vector2(ponto)
        self.e_usado = True
        self.agarrado = 0
        self.impulso = False
        self.comprimento_corda = max(CORDA_MIN, self._centro().distance_to(self.gancho))
        if self.dashando:
            self.terminar_dash()
        self.pulando = False
        self.tempo_buffer_pulo = 0
        self.tempo_coyote = 0
        # prender no ar devolve o pulo duplo, como tocar o chão
        self.pulos_no_ar = PULOS_NO_AR
        self.pulou_duplo = False

    # solta a corda. Chamado ao soltar E e também ao trocar de sala,
    # reaparecer ou ligar o voo (aí o E precisa ser apertado de novo).
    def soltar_gancho(self):
        self.gancho = None
        self.comprimento_corda = 0

    # física do balanço: gravidade + A/D, e a corda (quando esticada) segura o
    # corpo no círculo ao redor da argola. A velocidade final é o deslocamento
    # real do frame, então ao soltar o player sai com o impulso do arco.
    def _balancar(self, dt, entrada_x, solidos, plataformas, limite_esq, limite_dir):
        if entrada_x != 0:
            self.direcao = 1 if entrada_x > 0 else -1
        if self.no_chao:
            # com os pés no chão a corda fica frouxa e ele anda normalmente
            self.vel.x = entrada_x * self.velocidade
        else:
            self.vel.x += entrada_x * ACEL_BALANCO * dt
        self.vel.y += GRAVIDADE * dt

        # tensão: se o próximo passo esticaria a corda, o movimento é puxado de
        # volta para o círculo; a velocidade passa a ser só a do arco.
        centro = self._centro()
        corda = centro + self.vel * dt - self.gancho
        if corda.length() > self.comprimento_corda:
            corda.scale_to_length(self.comprimento_corda)
            self.vel = (self.gancho + corda - centro) / dt
        if self.vel.length() > VEL_MAX_BALANCO:
            self.vel.scale_to_length(VEL_MAX_BALANCO)

        # corda presa de longe recolhe até CORDA_MAX. O recolhimento só
        # reposiciona o corpo: não vira velocidade (não arremessa ao soltar).
        deslocamento = self.vel * dt
        if self.comprimento_corda > CORDA_MAX:
            self.comprimento_corda = max(CORDA_MAX,
                                         self.comprimento_corda - VEL_RECOLHER_CORDA * dt)
            corda = centro + deslocamento - self.gancho
            if corda.length() > self.comprimento_corda:
                corda.scale_to_length(self.comprimento_corda)
                deslocamento = self.gancho + corda - centro

        # move respeitando as colisões; batidas zeram o eixo da batida
        velocidade = pg.Vector2(self.vel)
        self.vel = deslocamento / dt
        self._mover(dt, solidos, plataformas, limite_esq, limite_dir, parar_x=True)
        if self.vel.x == 0 and deslocamento.x != 0:
            velocidade.x = 0
        if self.vel.y == 0 and deslocamento.y != 0:
            velocidade.y = 0
        self.vel = velocidade
        self._atualizar_apoio(solidos, plataformas)
        self.atualizar_animacao(dt)

    # depois de soltar a corda: o impulso continua, apertar para o mesmo lado
    # não freia, o lado oposto freia rápido e sem nada freia devagar.
    def _controle_com_impulso(self, dt, entrada_x):
        alvo = entrada_x * self.velocidade
        if entrada_x != 0 and entrada_x * self.vel.x > 0 and abs(self.vel.x) >= abs(alvo):
            return
        freio = ARRASTO_AR_IMPULSO if entrada_x == 0 else ACEL_AR_IMPULSO
        passo = freio * dt
        if abs(alvo - self.vel.x) <= passo:
            self.vel.x = alvo
            self.impulso = False  # voltou ao controle normal
        else:
            self.vel.x += passo if alvo > self.vel.x else -passo

    # ---------- garras ----------

    # True se o lado do corpo virado para 'lado' encosta numa parede marcada
    def _encostado_em_agarre(self, lado, agarres):
        sensor = self.rect.move(lado, 0)
        return any(sensor.colliderect(a) and not self.rect.colliderect(a) for a in agarres)

    def _comecar_agarre(self, lado):
        self.agarrado = lado
        self.direcao = lado
        self.impulso = False
        if self.dashando:
            self.terminar_dash()
        self.pulando = False
        self.tempo_buffer_pulo = 0
        self.pulos_no_ar = PULOS_NO_AR  # agarrar devolve o pulo duplo e o dash
        self.pulou_duplo = False
        self.dash_disponivel = True

    # preso na parede: W/seta para cima sobe, S/seta para baixo desce, sem
    # comando fica parado. Ao passar do topo da parede ganha um impulso curto
    # para subir na borda (a direção continua apertada e leva o corpo para cima dela).
    def _escalar(self, dt, cima, baixo, solidos, plataformas, limite_esq, limite_dir, agarres):
        self.vel.x = 0
        if cima and not baixo:
            self.vel.y = -VEL_SUBIR_PAREDE
        elif baixo and not cima:
            self.vel.y = VEL_DESCER_PAREDE
        else:
            self.vel.y = 0
        self.tempo_coyote = 0
        self._mover(dt, solidos, plataformas, limite_esq, limite_dir)
        self._atualizar_apoio(solidos, plataformas)
        if not self._encostado_em_agarre(self.agarrado, agarres):
            if cima and not baixo:
                self.vel.y = VEL_TOPO_PAREDE
            self.agarrado = 0
        self.atualizar_animacao(dt)

    # toda ideia de mudança de posição partem de uma mesma premissa:
    # primeiro a velocidade altera conforme aperto da tecla de movimento.
    # segundo a posição é incrementada pela velocidade "60 vezes por segundo"
    # terceiro a posição é arredondada e atualiza a coordenada do retângulo na tela "60 vezes por segundo"
    # parar_x: zera a velocidade horizontal ao bater numa parede. Usado quando a
    # velocidade x não é recalculada pelas teclas a cada frame (gancho/impulso).
    def _mover(self, dt, solidos, plataformas, limite_esq, limite_dir, parar_x=False):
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
                if parar_x:
                    self.vel.x = 0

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
        elif self.agarrado:
            nome = "idle"  # sem sprite de escalada: fica parado colado na parede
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
        self.soltar_gancho()
        self.e_usado = True
        self.agarrado = 0
        self.impulso = False
        self.vel.update(0, 0)
        self.tempo_descer = 0
        self.no_chao = self.na_plataforma = False
        self.dashando = False
        self.tempo_dash = 0
        self.pulando = False
        self.tempo_buffer_pulo = 0

    def respawn(self):
        self.respawn_pendente = False
        self.soltar_gancho()
        self.e_usado = True  # a corda não reconecta sozinha com E ainda seguro
        self.agarrado = 0
        self.tempo_sem_agarre = 0
        self.impulso = False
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
        if self.gancho is not None:
            # corda: da argola até a mão (centro do corpo)
            mao = self.rect.move(deslocamento).center
            argola = (round(self.gancho.x + deslocamento[0]),
                      round(self.gancho.y + deslocamento[1]))
            pg.draw.line(tela, COR_CORDA, argola, mao, 1)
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
