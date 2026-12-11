from pathlib import Path
import math
import random
import pygame as pg

from animacao import load_strip, Animation
from settings import (COR_PLAYER, GRAVIDADE, VEL_PULO, LARGURA, VEL_MAX_QUEDA,
                      TEMPO_DESCER, VEL_DESCER, COR_PLAYER_DASH, VEL_DASH, DASH_COOLDOWN,
                      TEMPO_DASH, TEMPO_COYOTE, PULOS_NO_AR, VEL_PULO_DUPLO, TEMPO_INVENCIVEL_DASH,
                      VEL_CORTE_PULO, VIDA_MAXIMA, TEMPO_INVENCIVEL_DANO, TEMPO_BUFFER_PULO,
                      VEL_VOO, ALCANCE_GANCHO, CORDA_MIN, CORDA_MAX, VEL_RECOLHER_CORDA,
                      ACEL_BALANCO, VEL_MAX_BALANCO, ACEL_AR_IMPULSO, ARRASTO_AR_IMPULSO,
                      COR_CORDA, VEL_SUBIR_PAREDE, VEL_DESCER_PAREDE, VEL_TOPO_PAREDE,
                      TEMPO_SEM_AGARRE,
                      MUNICAO_MAX, CADENCIA_TIRO, TEMPO_RECARGA, VEL_TIRO, TEMPO_VIDA_TIRO,
                      TAM_TIRO, DANO_TIRO, SOBRECARGA_TIRO, COR_TIRO, COR_TIRO_NUCLEO, TEMPO_IMPACTO,
                      ALCANCE_AUTOMIRA, ANGULO_AUTOMIRA, COR_ALVO_MIRA, ARMADURA_DURABILIDADE, COR_ARMADURA_BORDA, TOM_ARMADURA, CHANCE_CRITICO, MULT_CRITICO,
                      LAMINA_DURACAO, LAMINA_INTERVALO, LAMINA_JANELA_COMBO,
                      LAMINA_COOLDOWN_COMBO, LAMINA_ALCANCE, LAMINA_ALCANCE_FINAL,
                      LAMINA_ALTURA, DANO_LAMINA, DANO_LAMINA_FINAL,
                      COR_LAMINA, COR_LAMINA_NUCLEO,
                      HITSTOP_LAMINA, HITSTOP_LAMINA_FINAL)

# (adicionado por everton para desenhar o player)
PASTA_PLAYER = Path(__file__).parent / "assets" / "player"
# None = tamanho original; se ficar grande demais, coloque um número, ex.: 48
ALTURA_SPRITE = None
# True mostra o retângulo de colisão por cima do sprite (útil para ajustar)
MOSTRAR_HITBOX = False

# nome: (arquivo, nº de frames, fps, repete?)
ANIMACOES = {
    "idle":         ("idle.png",         8, 6,  True),
    "idle_esq":     ("idle_esq.png",     8, 6,  True),
    "run_right":    ("run_right.png",    6, 11, True),
    "run_left":     ("run_left.png",     6, 11, True),
    "run":          ("run.png",          8, 12, True),
    "blade_attack": ("blade_attack.png", 6, 22, False),
    "shoot":        ("shoot.png",        6, 20, False),
    "roll":         ("roll.png",         6, 15, False),
    "jump":         ("jump.png",         6, 11, False),
    "wall_climb":   ("wall_climb.png",   6, 10, True),
    "grapple_roll": ("grapple_roll.png", 6, 12, False),
}

# Animações que já foram desenhadas olhando para a esquerda (não devem ser espelhadas)
ANIMS_SEM_ESPELHAR = {"idle_esq", "run_left"}

# Animações ancoradas à esquerda do frame (para o ataque/tiro se estender à frente sem deslocar o corpo)
# Valor = posição X do centro do corpo no frame original voltado para a direita
ANIMS_CENTRO_X = {
    "blade_attack": 32,
    "shoot": 32,
}

# Altura alvo do personagem (em px) para manter todas as animações na mesma escala (ex.: idle 62px -> 46px)
ALTURA_PERSONAGEM_ALVO = 46

# controles do combate (tuplas para facilitar trocar/adicionar teclas)
# atirar (o botão esquerdo do mouse também atira)
TECLAS_TIRO = (pg.K_j,)
TECLAS_RECARGA = (pg.K_r,)         # recarregar manualmente
# a mira não tem tecla: o player atira para o lado que está olhando e a mira automática
# (estilo Dead Cells) corrige a direção quando tem inimigo na frente, mais alto ou mais baixo


# bala do revólver ultrassônico do Bullseye.
# além do dano, cada bala carrega uma descarga EMP que enche a "sobrecarga" do inimigo
# (quando a barra enche, o inimigo fica atordoado e pode ser executado - lógica no inimigos.py)
# as coordenadas são as da sala atual (as mesmas do player).
class ProjetilPlayer:
    def __init__(self, x, y, direcao):
        self.pos = pg.Vector2(x, y)  # posição exata (float)
        # direcao é um vetor unitário (reto ou apontando para o alvo da mira automática)
        self.vel = pg.Vector2(direcao) * VEL_TIRO
        self.rect = pg.Rect(0, 0, TAM_TIRO, TAM_TIRO)
        self.rect.center = (round(x), round(y))
        # quando zera a bala some (define o alcance)
        self.tempo_vida = TEMPO_VIDA_TIRO
        self.ativo = True  # quando vira False o player remove da lista

    # move a bala e testa colisões. retorna o ponto de impacto (para o faiscado) ou None.
    # não tem limite de sala: a bala some pelo tempo de vida ou ao bater em algo
    # (os sólidos que vêm do mapa.colisoes() já incluem os das salas de cima/baixo).
    def update(self, dt, solidos, inimigos):
        self.tempo_vida -= dt
        if self.tempo_vida <= 0:
            self.ativo = False
            return None

        self.pos += self.vel * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))

        # bateu em parede/chão/teto (plataformas atravessáveis não param a bala)
        for s in solidos:
            if self.rect.colliderect(s):
                self.ativo = False
                return pg.Vector2(self.rect.center)

        # acertou um inimigo
        for inimigo in inimigos:
            if inimigo.vivo and self.rect.colliderect(inimigo.rect):
                critico = random.random() < CHANCE_CRITICO
                dano = DANO_TIRO * MULT_CRITICO if critico else DANO_TIRO
                inimigo.receber_dano(dano, critico)
                # descarga EMP: só funciona se o inimigo já tiver a barra de sobrecarga implementada
                if hasattr(inimigo, "receber_sobrecarga"):
                    inimigo.receber_sobrecarga(SOBRECARGA_TIRO)
                self.ativo = False
                return pg.Vector2(self.rect.center)
        return None

    def transladar(self, dx, dy):
        self.pos += (dx, dy)
        self.rect.move_ip(dx, dy)

    def draw(self, tela, deslocamento=(0, 0)):
        # rastro curto atrás da bala + núcleo claro (placeholder até ter sprite)
        pos_tela = self.pos + deslocamento
        rastro = pos_tela - self.vel.normalize() * 7
        pg.draw.line(tela, COR_TIRO, rastro, pos_tela, 2)
        pg.draw.rect(tela, COR_TIRO_NUCLEO, self.rect.move(
            deslocamento).inflate(-1, -1))


class Player:
    def __init__(self, x, y, som_tiro=None, som_lamina=None):
        self.som_tiro = som_tiro
        self.som_lamina = som_lamina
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
        self.armadura = 0  # durabilidade da armadura: quantos golpes ela ainda aguenta
        # vira True quando a armadura acaba, o main mostra o texto
        self.armadura_quebrou = False
        # contorno e sprite azulado de cada frame, calculados uma vez só
        self.cache_armadura = {}
        self.vivo = True
        self.tempo_invencivel = 0
        self.tempo_buffer_pulo = 0
        # o main.py faz o respawn (e troca de sala, se precisar)
        self.respawn_pendente = False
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

        # ---------------- combate: revólver ----------------
        self.mira = pg.Vector2(1, 0)  # direção do tiro (vetor unitário)
        # inimigo em que a mira automática travou (ou None)
        self.alvo_mira = None
        self.municao_max = MUNICAO_MAX
        self.municao = MUNICAO_MAX
        self.recarregando = False
        self.tempo_recarga = 0  # tempo que falta para terminar a recarga
        self.cooldown_tiro = 0  # tempo que falta para poder atirar de novo
        self.tiro_antes = False  # mesma lógica do pulo: um tiro por aperto
        self.recarga_antes = False
        self.projeteis = []  # balas do player que estão voando
        self.impactos = []  # faiscados de impacto: [posição, tempo restante]

        # ---------------- combate: lâmina ----------------
        self.lamina_antes = False  # um golpe por clique no botão direito
        # captura clique direito via evento (funciona em touchpad)
        self.lamina_clique_evento = False
        # passo atual do combo (0, 1 ou 2; no 3º zera e entra em cooldown)
        self.lamina_combo = 0
        # qual dos 3 cortes está sendo desenhado e aplicado (1, 2 ou 3)
        self.lamina_golpe = 1
        self.lamina_tempo = 0  # tempo restante do golpe ativo e do feixe visual
        self.lamina_intervalo = 0  # tempo mínimo até poder dar o próximo golpe do combo
        self.lamina_janela = 0  # tempo restante para continuar o combo antes de resetar
        self.lamina_cooldown = 0  # tempo de espera maior após completar os 3 golpes
        self.lamina_buffer = False  # guarda clique feito pouco antes do golpe atual acabar
        self.lamina_direcao = 1  # lado em que o corte atual foi feito
        self.lamina_acertados = set()  # inimigos já atingidos pelo golpe atual
        self.pedido_hitstop = 0  # duração de hit stop pedida ao main quando um golpe acerta

        # carrega todas as animações existentes em assets/player, alinhando escala e linha dos pés
        self.anims = {}
        self.pes_y = {}       # linha dos pés (bottom) específica de cada animação
        self.centros_x = {}   # centro horizontal do corpo dentro do frame (voltado para a direita)
        for nome, (arquivo, n, fps, loop) in ANIMACOES.items():
            caminho = PASTA_PLAYER / arquivo
            if not caminho.exists():
                continue
            frames = load_strip(str(caminho), n)

            # normaliza sprites com personagem muito maior que o padrão (ex.: idle.png tem 62px vs 46px)
            alt_personagem = max((f.get_bounding_rect().height for f in frames), default=0)
            escala = 1.0
            if ALTURA_SPRITE:
                escala = ALTURA_SPRITE / frames[0].get_height()
            elif nome in ("idle", "idle_esq") and alt_personagem > ALTURA_PERSONAGEM_ALVO + 4:
                escala = ALTURA_PERSONAGEM_ALVO / alt_personagem

            if abs(escala - 1.0) > 0.01:
                frames = [
                    pg.transform.scale(
                        f, (max(1, round(f.get_width() * escala)),
                            max(1, round(f.get_height() * escala)))
                    )
                    for f in frames
                ]

            self.anims[nome] = Animation(frames, fps=fps, loop=loop)
            self.pes_y[nome] = max((f.get_bounding_rect().bottom for f in frames), default=frames[0].get_height())
            if nome in ANIMS_CENTRO_X:
                self.centros_x[nome] = round(ANIMS_CENTRO_X[nome] * escala)
            else:
                self.centros_x[nome] = frames[0].get_width() // 2

        # divide grapple_roll (6 frames) em duas fases:
        # - grapple_swing (frames 0..1): disparando/segurando a corda
        # - grapple_release (frames 2..5): soltou a corda -> rolamento no ar
        if "grapple_roll" in self.anims:
            g_frames = self.anims["grapple_roll"].frames
            g_pe = self.pes_y["grapple_roll"]
            g_cx = self.centros_x["grapple_roll"]
            self.anims["grapple_swing"] = Animation(g_frames[:2], fps=8, loop=False)
            self.pes_y["grapple_swing"] = g_pe
            self.centros_x["grapple_swing"] = g_cx
            self.anims["grapple_release"] = Animation(g_frames[2:], fps=12, loop=False)
            self.pes_y["grapple_release"] = g_pe
            self.centros_x["grapple_release"] = g_cx

        self.anim_nome = "idle" if "idle" in self.anims else "run"
        self.pulou_duplo = False         # para escolher a animação de pulo duplo
        self.tempo_tiro = 0              # tempo restante da animação de tiro
        self.tempo_anim_lamina = 0       # tempo restante da animação de lâmina
        self.pe_y = self.pes_y.get("run_right", self.pes_y.get("run", 57))

    # limite_esq/limite_dir: até onde o player pode andar na horizontal.
    # por padrão é a tela, mas a sala atual pode passar a sua própria largura.
    # a queda para fora da sala é tratada no main.py, que sabe voltar para a sala do spawn.
    # ancoragens: pontos (x, y) das argolas da sala atual (para o gancho).
    # agarres: retângulos das paredes marcadas alcançáveis (para as garras).
    # inimigos: alvos da mira e dos disparos na sala atual.
    def update(self, dt, solidos, plataformas, limite_esq=0, limite_dir=LARGURA,
               ancoragens=(), agarres=(), inimigos=()):
        if not self.vivo:  # morre cabou ne papi
            # morto não mira (some a marcação no inimigo)
            self.alvo_mira = None
            self.lamina_tempo = 0
            self.lamina_clique_evento = False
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
        tiro = any(teclas[k] for k in TECLAS_TIRO) or pg.mouse.get_pressed()[0]
        recarga = any(teclas[k] for k in TECLAS_RECARGA)
        # botão direito do mouse ataca com a lâmina
        lamina = pg.mouse.get_pressed()[2]

        espaco_apertou = espaco and not self.pulo_antes
        w_apertou = w and not self.w_antes
        shift_apertou = shift and not self.dash_antes
        tiro_apertou = tiro and not self.tiro_antes
        recarga_apertou = recarga and not self.recarga_antes
        lamina_apertou = (
            lamina and not self.lamina_antes) or self.lamina_clique_evento
        self.lamina_clique_evento = False
        self.pulo_antes = espaco
        self.w_antes = w
        self.dash_antes = shift
        if not tecla_e:
            self.e_usado = False  # soltou E: o próximo aperto pode prender de novo
        self.tiro_antes = tiro
        self.recarga_antes = recarga
        self.lamina_antes = lamina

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
            # balas já disparadas continuam voando
            self._atualizar_projeteis(dt, solidos, inimigos)
            self.atualizar_animacao(dt)
            return

        # temporizadores (rodam também pendurado ou agarrado)
        if self.tempo_descer > 0:
            self.tempo_descer -= dt
        if self.dash_cooldown > 0:  # cooldown do dash kk
            self.dash_cooldown -= dt
        if self.tempo_invencivel > 0:
            self.tempo_invencivel -= dt

        if self.cooldown_tiro > 0:
            self.cooldown_tiro -= dt
        if self.lamina_tempo > 0:
            self.lamina_tempo = max(0, self.lamina_tempo - dt)
        if self.lamina_intervalo > 0:
            self.lamina_intervalo = max(0, self.lamina_intervalo - dt)
        if self.lamina_cooldown > 0:
            self.lamina_cooldown = max(0, self.lamina_cooldown - dt)
        if self.lamina_janela > 0:
            self.lamina_janela -= dt
            if self.lamina_janela <= 0:
                self.lamina_janela = 0
                self.lamina_combo = 0  # passou a janela sem atacar, volta pro 1º golpe
        if self.recarregando:
            self.tempo_recarga -= dt
            if self.tempo_recarga <= 0:  # recarga terminou: tambor cheio
                self.recarregando = False
                self.tempo_recarga = 0
                self.municao = self.municao_max

        # identificar o lado do player, se é esquerda (-1) ou direita (1)
        if direita != esquerda and not self.dashando:
            self.direcao = 1 if direita else -1

        # mira: para o lado que o player olha, ou travada no inimigo mais adequado à frente
        self.alvo_mira = self._procurar_alvo(inimigos, solidos)
        self.mira = self._calcular_mira()

        # recarga manual (R) ou automática ao tentar atirar com o tambor vazio
        if recarga_apertou or (tiro_apertou and self.municao == 0):
            self.iniciar_recarga()

        pode_atirar = tiro_apertou and self.cooldown_tiro <= 0 and self.municao > 0

        # ---------- GANCHO ----------
        if self.gancho is not None and not tecla_e:
            self.soltar_gancho()  # soltou E: mantém o impulso do balanço
            self.impulso = True
        if (self.gancho is None and tecla_e and not self.e_usado and self.tem_gancho):
            alvo = self._escolher_ancoragem(ancoragens, solidos)
            if alvo is not None:
                self._prender_gancho(alvo)
        if self.gancho is not None:
            if pode_atirar:
                self.disparar()
            self._balancar(dt, direita - esquerda, solidos, plataformas,
                           limite_esq, limite_dir)
            self._atualizar_projeteis(dt, solidos, inimigos)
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
                if pode_atirar:
                    self.disparar()
                self._escalar(dt, cima, baixo, solidos, plataformas,
                              limite_esq, limite_dir, agarres)
                self._atualizar_projeteis(dt, solidos, inimigos)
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

        # ações para cancelar o dash
        pode_descer = descer and self.no_chao and self.na_plataforma
        pode_pular = pulo and self.tempo_coyote > 0
        pode_pulo_duplo = pulo and not pode_pular and self.pulos_no_ar > 0
        if lamina_apertou and self.lamina_cooldown <= 0 and self.lamina_intervalo > 0:
            self.lamina_buffer = True  # clicou no fim do golpe, já prepara o próximo do combo
        pode_lamina = ((lamina_apertou or self.lamina_buffer)
                       and self.lamina_cooldown <= 0 and self.lamina_intervalo <= 0)
        atacou = pode_atirar or pode_lamina  # atacar cancela o dash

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

        if pode_atirar:
            self.disparar()

        if pode_lamina:
            self.atacar_lamina()

        if (shift_apertou and self.dash_disponivel and self.dash_cooldown <= 0 and not self.dashando):
            # ditar quando é permitido dashar e estabelecer os estados do momento do dash.
            self.dashando = True
            self.tempo_dash = TEMPO_DASH
            self.dash_disponivel = False
            self.direcao_dash = self.direcao
            self.impulso = False
            # dash cancela o corte da lâmina (estilo Dead Cells)
            self.lamina_tempo = 0
            self.lamina_buffer = False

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
        self._atualizar_projeteis(dt, solidos, inimigos)
        self._atualizar_lamina(inimigos)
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
        self.comprimento_corda = max(
            CORDA_MIN, self._centro().distance_to(self.gancho))
        if self.dashando:
            self.terminar_dash()
        self.pulando = False
        self.tempo_buffer_pulo = 0
        self.lamina_tempo = 0
        self.tempo_anim_lamina = 0
        self.lamina_buffer = False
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
        self._mover(dt, solidos, plataformas,
                    limite_esq, limite_dir, parar_x=True)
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
        self.lamina_tempo = 0
        self.tempo_anim_lamina = 0
        self.lamina_buffer = False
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

    # ======================= COMBATE: REVÓLVER =======================

    # ponto de onde a bala sai: um pouco acima do centro (altura do braço) e só um pouco à frente.
    # o deslocamento é pequeno de propósito: se fosse grande, um inimigo colado no player ficaria
    # "atrás" da boca da arma e o tiro passaria por ele sem acertar.
    def _boca_arma(self):
        return pg.Vector2(self.rect.centerx + self.direcao * 4, self.rect.centery - 4)

    # MIRA AUTOMÁTICA (análoga ao Dead Cells):
    # entre os inimigos vivos que estão à FRENTE do player, dentro do alcance, dentro do cone
    # (ângulo máximo acima/abaixo da horizontal) e sem parede no caminho, escolhe o melhor.
    # "melhor" = mais perto, com uma penalidade para quem está muito fora da linha reta,
    # assim um inimigo na mesma altura ganha de um um pouco mais perto mas bem mais alto.
    def _procurar_alvo(self, inimigos, solidos):
        boca = self._boca_arma()
        melhor = None
        melhor_nota = None
        for inimigo in inimigos:
            if not inimigo.vivo:
                continue
            alvo = pg.Vector2(inimigo.rect.center)
            delta = alvo - boca
            # só vale quem está na frente (para o lado que o player está olhando)
            if delta.x * self.direcao <= 0:
                continue
            distancia = delta.length()
            if distancia > ALCANCE_AUTOMIRA:
                continue
            # ângulo em relação à horizontal (0 = mesma altura, 90 = bem em cima/embaixo)
            angulo = abs(delta.angle_to(pg.Vector2(self.direcao, 0)))
            angulo = min(angulo, 360 - angulo)
            if angulo > ANGULO_AUTOMIRA:
                continue
            if not self._linha_livre(boca, alvo, solidos):
                continue
            # menor nota = alvo melhor
            nota = distancia * (1 + angulo / ANGULO_AUTOMIRA)
            if melhor_nota is None or nota < melhor_nota:
                melhor, melhor_nota = inimigo, nota
        return melhor

    # confere se não tem sólido entre dois pontos (anda pela linha em passos pequenos)
    @staticmethod
    def _linha_livre(inicio, fim, solidos, passo=4):
        delta = fim - inicio
        passos = max(1, int(delta.length() // passo))
        for i in range(1, passos):
            ponto = inicio + delta * (i / passos)
            for s in solidos:
                if s.collidepoint(ponto):
                    return False
        return True

    # direção final do tiro: no alvo travado, ou reto para a frente
    def _calcular_mira(self):
        if self.alvo_mira is not None:
            direcao = pg.Vector2(
                self.alvo_mira.rect.center) - self._boca_arma()
            if direcao.length() > 0:
                return direcao.normalize()
        return pg.Vector2(self.direcao, 0)

    # cria a bala na "boca" da arma e gasta munição
    def disparar(self):
        if self.recarregando:  # revólver: atirar com bala no tambor interrompe a recarga
            self.recarregando = False
            self.tempo_recarga = 0
        self.municao -= 1
        self.cooldown_tiro = CADENCIA_TIRO
        origem = self._boca_arma()
        self.projeteis.append(ProjetilPlayer(origem.x, origem.y, self.mira))
        if self.som_tiro:
            self.som_tiro.play()
        self.atirar()  # animação de tiro (everton)
        if self.municao == 0:
            self.iniciar_recarga()  # tambor vazio: recarrega sozinho

    def iniciar_recarga(self):
        if self.recarregando or self.municao >= self.municao_max:
            return
        self.recarregando = True
        self.tempo_recarga = TEMPO_RECARGA

    @property
    def progresso_recarga(self):  # de 0 (começou) a 1 (terminou), útil para o HUD
        if not self.recarregando:
            return 1
        return 1 - self.tempo_recarga / TEMPO_RECARGA

    def _atualizar_projeteis(self, dt, solidos, inimigos):
        for proj in self.projeteis:
            impacto = proj.update(dt, solidos, inimigos)
            if impacto is not None:
                self.impactos.append([impacto, TEMPO_IMPACTO])
        self.projeteis = [p for p in self.projeteis if p.ativo]

        for imp in self.impactos:
            imp[1] -= dt
        self.impactos = [imp for imp in self.impactos if imp[1] > 0]

    # ======================= COMBATE: LÂMINA =======================

    # inicia o próximo golpe do combo (1, 2 ou 3)
    def atacar_lamina(self):
        if self.som_lamina:
            self.som_lamina.play()
        self.lamina_buffer = False
        self.lamina_golpe = self.lamina_combo + 1
        self.lamina_tempo = LAMINA_DURACAO
        self.lamina_intervalo = LAMINA_INTERVALO
        self.lamina_direcao = self.direcao
        self.lamina_acertados.clear()
        self.tempo_anim_lamina = 0.27
        if "blade_attack" in self.anims:
            self.anims["blade_attack"].reset()
        if self.lamina_golpe >= 3:  # terminou a sequência de 3 golpes, espera o cooldown maior
            self.lamina_combo = 0
            self.lamina_janela = 0
            self.lamina_cooldown = LAMINA_COOLDOWN_COMBO
        else:
            self.lamina_combo = self.lamina_golpe
            self.lamina_janela = LAMINA_JANELA_COMBO

    # retângulo de alcance do corte na frente do player
    def _hitbox_lamina(self):
        alcance = LAMINA_ALCANCE_FINAL if self.lamina_golpe == 3 else LAMINA_ALCANCE
        y = self.rect.centery - LAMINA_ALTURA // 2
        if self.lamina_direcao == 1:
            return pg.Rect(self.rect.centerx, y, alcance, LAMINA_ALTURA)
        return pg.Rect(self.rect.centerx - alcance, y, alcance, LAMINA_ALTURA)

    # checa colisão do corte ativo com os inimigos (cada inimigo toma dano 1 vez por golpe)
    def _atualizar_lamina(self, inimigos):
        if self.lamina_tempo <= 0:
            return
        hitbox = self._hitbox_lamina()
        dano_base = DANO_LAMINA_FINAL if self.lamina_golpe == 3 else DANO_LAMINA
        for inimigo in inimigos:
            if not inimigo.vivo or id(inimigo) in self.lamina_acertados:
                continue
            if hitbox.colliderect(inimigo.rect):
                self.lamina_acertados.add(id(inimigo))
                critico = random.random() < CHANCE_CRITICO
                dano = dano_base * MULT_CRITICO if critico else dano_base
                inimigo.receber_dano(dano, critico)
                self.impactos.append(
                    [pg.Vector2(inimigo.rect.center), TEMPO_IMPACTO])
                duracao_hitstop = HITSTOP_LAMINA_FINAL if (
                    self.lamina_golpe == 3 or critico) else HITSTOP_LAMINA
                # trava curta no impacto
                self.pedido_hitstop = max(self.pedido_hitstop, duracao_hitstop)

    # desenha o feixe azulado da lâmina, variando o formato conforme o golpe (1, 2 ou 3)
    def _desenhar_feixe_lamina(self, tela, rect_tela):
        progresso = 1 - self.lamina_tempo / LAMINA_DURACAO
        alpha_ext = max(0, int(210 * (1 - progresso)))
        alpha_nuc = max(0, int(255 * (1 - progresso * 0.85)))
        if alpha_ext <= 0:
            return

        alcance = LAMINA_ALCANCE_FINAL if self.lamina_golpe == 3 else LAMINA_ALCANCE
        larg = alcance + 10
        alt = LAMINA_ALTURA + 10
        surf = pg.Surface((larg, alt), pg.SRCALPHA)
        cy = alt // 2

        # monta um arco em meia-lua voltado para a direita (depois espelha se estiver para a esquerda)
        def desenhar_arco(ang_ini, ang_fim, rx, ry, espessura, desloc_y=0):
            externo = []
            interno = []
            passos = 10
            for i in range(passos + 1):
                t = i / passos
                ang = math.radians(ang_ini + (ang_fim - ang_ini) * t)
                # pontas finas e centro mais largo
                afila = math.sin(t * math.pi)
                ex = 4 + math.cos(ang) * rx
                ey = cy + desloc_y + math.sin(ang) * ry
                ix = 4 + math.cos(ang) * max(2, rx - espessura * afila)
                iy = cy + desloc_y + \
                    math.sin(ang) * max(2, ry - espessura * 0.65 * afila)
                externo.append((ex, ey))
                interno.append((ix, iy))
            pg.draw.polygon(surf, (*COR_LAMINA, alpha_ext),
                            externo + interno[::-1])
            # núcleo mais claro no meio do feixe
            meio = []
            for i in range(passos + 1):
                t = i / passos
                ang = math.radians(ang_ini + (ang_fim - ang_ini) * t)
                afila = math.sin(t * math.pi)
                mx = 4 + math.cos(ang) * (rx - espessura * 0.35 * afila)
                my = cy + desloc_y + \
                    math.sin(ang) * (ry - espessura * 0.25 * afila)
                meio.append((mx, my))
            if len(meio) >= 2:
                pg.draw.lines(surf, (*COR_LAMINA_NUCLEO,
                              alpha_nuc), False, meio, 2)

        if self.lamina_golpe == 1:  # 1º golpe: corte diagonal de cima para baixo
            desenhar_arco(-68, 42, alcance * 0.92, LAMINA_ALTURA * 0.56, 8)
        elif self.lamina_golpe == 2:  # 2º golpe: corte invertido de baixo para cima
            desenhar_arco(68, -42, alcance * 0.92, LAMINA_ALTURA * 0.56, 8)
        else:  # 3º golpe: feixe horizontal mais amplo com rastro duplo
            desenhar_arco(-55, 55, alcance * 0.96, LAMINA_ALTURA * 0.62, 11)
            desenhar_arco(-35, 35, alcance * 0.72, LAMINA_ALTURA * 0.42, 5)

        if self.lamina_direcao == -1:
            surf = pg.transform.flip(surf, True, False)
            x = rect_tela.centerx - larg + 4
        else:
            x = rect_tela.centerx - 4
        y = rect_tela.centery - alt // 2
        tela.blit(surf, (x, y))

    # =================================================================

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
            self.tempo_tiro = max(0, self.tempo_tiro - dt)
        if self.tempo_anim_lamina > 0:
            self.tempo_anim_lamina = max(0, self.tempo_anim_lamina - dt)

        # escolhe a animação por prioridade de ação
        if self.dashando:
            nome = "roll" if "roll" in self.anims else "dash"
        elif self.gancho is not None:
            nome = "grapple_swing" if "grapple_swing" in self.anims else "jump"
        elif self.agarrado:
            nome = "wall_climb" if "wall_climb" in self.anims else "idle"
        elif self.tempo_anim_lamina > 0 and "blade_attack" in self.anims:
            nome = "blade_attack"
        elif self.tempo_tiro > 0 and "shoot" in self.anims:
            nome = "shoot"
        elif not self.no_chao:
            if (self.impulso or self.pulou_duplo) and "grapple_release" in self.anims:
                nome = "grapple_release"
            else:
                nome = "jump"
        elif self.vel.x != 0:
            if self.direcao == -1 and "run_left" in self.anims:
                nome = "run_left"
            elif self.direcao == 1 and "run_right" in self.anims:
                nome = "run_right"
            else:
                nome = "run"
        else:
            if self.direcao == -1 and "idle_esq" in self.anims:
                nome = "idle_esq"
            else:
                nome = "idle"

        # fallback seguro caso algum arquivo não exista
        if nome not in self.anims:
            nome = "run_right" if "run_right" in self.anims else "run"

        # ao trocar de animação, recomeça do primeiro frame
        if nome != self.anim_nome:
            self.anim_nome = nome
            self.anims[nome].reset()

        # na escalada, só avança os frames quando estiver subindo ou descendo
        if nome == "wall_climb" and self.vel.y == 0:
            pass
        elif nome in ("run", "run_right", "run_left") and self.vel.x == 0:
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
        # fica totalmente invencível durante todo o rolamento e durante o tempo pós-dano
        return self.invencivel_dash or self.tempo_invencivel > 0

    @property
    def invencivel_dash(self):
        return self.dashando and (TEMPO_DASH - self.tempo_dash) <= TEMPO_INVENCIVEL_DASH

    # no receber dano ele retorná True se houver dano.
    # se tiver armadura, ela absorve o golpe: não desconta nada na vida,
    # gasta 1 de durabilidade e o player fica invencível por um tempo
    def receber_dano(self, qtd=10):  # qtd se refere a quantidade de dano
        if not self.vivo or self.invencivel:
            return False
        if self.armadura > 0:
            self.armadura -= 1
            if self.armadura == 0:
                self.armadura_quebrou = True
            self.tempo_invencivel = TEMPO_INVENCIVEL_DANO
            return True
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

    # equipa a armadura (mesma ideia do curar), sem passar da durabilidade máxima
    def equipar_armadura(self, qtd):
        if self.vivo:
            self.armadura = min(ARMADURA_DURABILIDADE, self.armadura + qtd)

    def reviver(self):
        self.vida = self.vida_maxima
        self.armadura = 0  # morrer faz perder a armadura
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
        self.lamina_tempo = 0
        self.tempo_anim_lamina = 0
        self.lamina_buffer = False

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
        self.lamina_tempo = 0
        self.tempo_anim_lamina = 0
        self.lamina_buffer = False
        self.no_chao = False
        self.na_plataforma = False
        # balas não acompanham o player no respawn
        self.projeteis.clear()
        self.impactos.clear()
        self.alvo_mira = None
        self.lamina_combo = 0
        self.lamina_tempo = 0
        self.lamina_intervalo = 0
        self.lamina_janela = 0
        self.lamina_cooldown = 0
        self.lamina_buffer = False
        self.lamina_clique_evento = False
        self.lamina_acertados.clear()
        self.pedido_hitstop = 0

    def transladar(self, dx, dy):
        self.pos += (dx, dy)
        self.rect.move_ip(dx, dy)
        # ao passar para a sala de cima/baixo, as balas e faiscados mudam de coordenada junto
        for proj in self.projeteis:
            proj.transladar(dx, dy)
        for imp in self.impactos:
            imp[0] += (dx, dy)
        self.alvo_mira = None  # os inimigos da sala antiga não valem mais

    # desenha os elementos postos no player e seus atributos na tela.
    # deslocamento: onde a sala atual começa no canvas (vem da câmera).
    def draw(self, tela, deslocamento=(0, 0)):
        if self.gancho is not None:
            # corda: da argola até a mão (centro do corpo)
            mao = self.rect.move(deslocamento).center
            argola = (round(self.gancho.x + deslocamento[0]),
                      round(self.gancho.y + deslocamento[1]))
            pg.draw.line(tela, COR_CORDA, argola, mao, 1)

        # balas e faiscados primeiro: continuam aparecendo mesmo com o player piscando
        for proj in self.projeteis:
            proj.draw(tela, deslocamento)
        for pos, tempo in self.impactos:
            # o faiscado cresce enquanto some
            raio = 2 + round(4 * (1 - tempo / TEMPO_IMPACTO))
            pg.draw.circle(tela, COR_TIRO, pos + deslocamento, raio, 1)

        # marcação de mira travada: quatro cantinhos em volta do inimigo
        if self.alvo_mira is not None and self.alvo_mira.vivo:
            r = self.alvo_mira.rect.move(deslocamento).inflate(6, 6)
            t = 4  # tamanho de cada cantinho
            for cx, cy, dx, dy in ((r.left, r.top, 1, 1), (r.right - 1, r.top, -1, 1),
                                   (r.left, r.bottom - 1, 1, -1), (r.right - 1, r.bottom - 1, -1, -1)):
                pg.draw.line(tela, COR_ALVO_MIRA, (cx, cy), (cx + dx * t, cy))
                pg.draw.line(tela, COR_ALVO_MIRA, (cx, cy), (cx, cy + dy * t))

        # barrinha de recarga acima da cabeça (o HUD pode mostrar a munição depois)
        if self.recarregando:
            barra = self.rect.move(deslocamento)
            barra = pg.Rect(barra.centerx - 10, barra.top - 6, 20, 2)
            pg.draw.rect(tela, (40, 50, 65), barra)
            barra.width = round(20 * self.progresso_recarga)
            pg.draw.rect(tela, COR_TIRO, barra)

        rect_tela = self.rect.move(deslocamento)
        # pisca enquanto está invencível depois de levar dano (vem da main)
        piscando_invisivel = self.tempo_invencivel > 0 and int(
            self.tempo_invencivel * 10) % 2 == 0
        if not piscando_invisivel:
            img = self.anims[self.anim_nome].imagem
            espelhar = (self.direcao == -1) and (self.anim_nome not in ANIMS_SEM_ESPELHAR)
            if espelhar:
                img = pg.transform.flip(img, True, False)
            centro_x = self.centros_x.get(self.anim_nome, img.get_width() // 2)
            if espelhar:
                centro_x = img.get_width() - centro_x
            pe_y = self.pes_y.get(self.anim_nome, self.pe_y)
            x = rect_tela.centerx - centro_x
            y = rect_tela.bottom - pe_y

            # armadura equipada: o personagem ganha um contorno azul e um leve tom azulado.
            # tudo sai do próprio sprite, então se adapta ao corpo em qualquer animação
            # e também quando ele vira de lado
            if self.armadura > 0:
                chave = (self.anim_nome,
                         self.anims[self.anim_nome].indice, self.direcao)
                if chave not in self.cache_armadura:
                    # a máscara é a silhueta do sprite (onde tem pixel e onde não tem)
                    mascara = pg.mask.from_surface(img)
                    silhueta = mascara.to_surface(setcolor=COR_ARMADURA_BORDA,
                                                  unsetcolor=(0, 0, 0, 0))
                    corpo = img.copy()
                    # soma o azul
                    corpo.fill(TOM_ARMADURA, special_flags=pg.BLEND_RGB_ADD)
                    self.cache_armadura[chave] = (silhueta, corpo)
                silhueta, img = self.cache_armadura[chave]
                # a silhueta é colada 1 px pra cada lado, por baixo do sprite: sobra o contorno
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    tela.blit(silhueta, (x + dx, y + dy))

            tela.blit(img, (x, y))
        # só desenha o feixe procedural antigo se o sprite blade_attack não estiver carregado
        if self.lamina_tempo > 0 and "blade_attack" not in self.anims:
            self._desenhar_feixe_lamina(tela, rect_tela)
        if MOSTRAR_HITBOX:
            cor = COR_PLAYER_DASH if self.dashando else COR_PLAYER
            pg.draw.rect(tela, cor, rect_tela, 1)
