import pygame as pg
import player
from settings import (GRAVIDADE, LARGURA, ALTURA, VEL_MAX_QUEDA, COR_INIMIGO,
                        VEL_INIMIGO, COR_ATIRADOR, COR_PROJETIL_INIMIGO,
                        VEL_PROJETIL_INIMIGO, COR_BOMBARDEIRO, VEL_BOMBARDEIRO, COR_FAIXA_DANO,
                        LARGURA_BARRA_INIMIGO, ALTURA_BARRA_INIMIGO,
                        OFFSET_BARRA_INIMIGO, COR_BARRA_INIMIGO_FUNDO,
                        COR_BARRA_INIMIGO_VIDA, COR_BARRA_INIMIGO_BORDA, TEMPO_ESPERA_FAIXA_INIMIGO,
                        VEL_FAIXA_DANO_INIMIGO, COR_CACADOR, VEL_CACADOR, COR_KAMIKAZE, VEL_KAMIKAZE,
                        FASE2_VIDA, FASE3_VIDA, TEMPO_INTRO, MULT_VEL, COOLDOWN_ATAQUE,
                        PULO_CURTO, PULO_ALTO, VEL_INVESTIDA, COMPRIMENTO_LASER, ALCANCE_LAMINA,
                        COR_LAMINA) 
from animacao import load_strip, Animation   
from pathlib import Path

PASTA_BASE = Path(__file__).resolve().parent  # pasta game_IP
import math
import random

# fila de eventos de dano: (x, y, valor, critico). O main.py esvazia todo frame.
eventos_dano = []
#classe base para inimigos, servirá como base para variações
class Inimigo:
    def __init__(self, x, y, largura=20, altura=30, vida=1, velocidade=VEL_INIMIGO, cor=COR_INIMIGO):
        self.spawn = pg.Vector2(x, y) #coordenada de spawn
        self.pos = pg.Vector2(x, y) #posição exata
        self.vel = pg.Vector2(0, 0) #vetor de velocidade atual
        self.rect = pg.Rect(x, y, largura, altura) #caixa de hitbox do inimigo

        self.vida_maxima = vida #vida do inimigo
        self.vida = vida
        self.vida_atrasada = vida
        self.espera_faixa = 0.0
        self.vivo = True #booleano pra saber se o inimigo está vivo
        self.velocidade = velocidade #velocidade do inimigo
        self.cor = cor #cor do inimigo

        self.direcao = 1 #sentido horizontal do movimento para a direita
        self.no_chao = False #começa como false pois inimigo pode nascer no ar
        self.largura_mapa = LARGURA #largura da sala onde o inimigo está (a sala atualiza esse valor)
        self.altura_mapa = ALTURA #altura da sala onde o inimigo está (a sala atualiza esse valor)

        #variáveis mortas, nesse prototipo inicial. Serão usadas futuramente:
        self.estado = 'patrulha' #estado que o inimigo se encontra, definido por uma string
        self.timer = 0.0 #controlar intervalos de tempo do inimigo

    def aplicar_gravidade(self, dt): #função que aplica a gravidade no inimigo
        self.vel.y += GRAVIDADE * dt
        self.vel.y = min(self.vel.y, VEL_MAX_QUEDA)

    def mover_e_colidir(self, dt, solidos, plataformas, colidir_plataformas=True):#função que move e colide o inimigo
        bateu_parede = False

        #eixo x:
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)

#------------------limites laterais da sala (não da tela), para funcionar com o scrolling da câmera------------------------------------------
        #definição de limites laterais para o inimigo
        if self.rect.left <= 0: #verificar se inimigo ultrapassou a extremidade esquerda da sala
            self.rect.left = 0 #empurra o inimigo para dentro do limite
            bateu_parede = True #sinaliza que inimigo bateu no limite
        elif self.rect.right >= self.largura_mapa: #mesma coisa só que para a direita, usando a largura da sala
            self.rect.right = self.largura_mapa #inimigo dentro do limite
            bateu_parede = True #sinaliza que inimigo bateu no limite
#--------------------------------------------------------------------------------------------------------------------------------------------

        for s in solidos: #verifica colisão com os sólidos
            if self.rect.colliderect(s): #se colidiu com algum sólido
                if self.vel.x > 0: #se estiver indo para a direita
                    self.rect.right = s.left #empurra o inimigo para a esquerda do sólido
                elif self.vel.x < 0: #se estiver indo para a esquerda
                    self.rect.left = s.right #empurra o inimigo para a direita do sólido
                bateu_parede = True #sinaliza que inimigo bateu em um sólido

        self.pos.x = self.rect.x #atualiza a posição exata do inimigo

        #eixo y:
        fundo_antes = self.rect.bottom #guarda a posição do fundo antes da gravidade puxar
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        self.no_chao = False #só fica true se encostar no piso, reseta a flag

        for s in solidos: #colisão com blocos sólidos(chão e tetos)
            if self.rect.colliderect(s):
                if self.vel.y > 0: #inimigo caindo
                    self.rect.bottom = s.top #apoia no topo do sólido
                    self.no_chao = True #sinaliza que inimigo está no chão
                elif self.vel.y < 0: #inimigo subindo
                    self.rect.top = s.bottom #empurra o inimigo para baixo do sólido
                self.vel.y = 0 #zera velocidade do inimigo no eixo y
                self.pos.y = self.rect.y #atualiza a posição exata do inimigo

        #implementa a mecanica de plataformas que podem ser atravessadas de baixo para cima e sustentam o inimigo em cima delas
        if colidir_plataformas: 
            for p in plataformas:
                if self.vel.y > 0 and fundo_antes <= p.top and self.rect.colliderect(p): #inimigo caindo, fundo antes da gravidade puxar acima da plataforma e colidiu com a plataforma
                    self.rect.bottom = p.top #apoia no topo da plataforma
                    self.vel.y = 0 #zera velocidade vertical
                    self.pos.y = self.rect.y #atualiza a posição exata do inimigo
                    self.no_chao = True #sinalizando que inimigo está no chão

        return bateu_parede #função retorna se inimigo bateu em algum sólido ou parede invisível, para que a IA do inimigo possa mudar de direção

#==========================================================================================================================================================================================================
#-----------------SENSORES DE IA(FERRAMENTAS QUE AUXILIARÃO NA PERCEPÇÃO DO AMBIENTE/PLAYER)---------------------------------------------------------------------------------------------------------------
##==========================================================================================================================================================================================================
    
    #projeta um pequeno retangulo na frente do inimigo para detectar se há chão
    def sensor_chao(self, solidos, plataformas):
        if self.direcao == 1:
            distancia_relativa = self.rect.width + 2
        else:
            distancia_relativa = -4
        sensor = pg.Rect(self.rect.x + distancia_relativa, self.rect.bottom + 2, 2, 4)
        for s in solidos + plataformas:
            if sensor.colliderect(s):
                return True
        return False

    #retorna a distância entre o inimigo e o centro do alvo (player) usando a fórmula de distância euclidiana
    def distancia_para(self, alvo):
        return pg.Vector2(self.rect.center).distance_to(alvo.rect.center)

    #função útil para atiradores e voadores
    #retorna um vetor unitário apontando na direção do alvo (player)
    def direcao_para(self, alvo):
        vetor = pg.Vector2(alvo.rect.center) - pg.Vector2(self.rect.center)
        if vetor.length() > 0:
            return vetor.normalize()
        else:
            return pg.Vector2(self.direcao, 0)

    #função para encarar alvo horizontalmente
    def olhar_para(self, alvo):
        if alvo.rect.centerx > self.rect.centerx:
            self.direcao = 1
        else:
            self.direcao = -1

#===========================================================================================================================
#---------Vida e interface-------------------------------------------------------------------------------------------------
#=========================================================================================================================== 

    #desconta HP e sinaliza morte
    def receber_dano(self, qtd=1, critico=False):
        if qtd > 0 and self.vivo:
            self.espera_faixa = TEMPO_ESPERA_FAIXA_INIMIGO
            dano_real = min(qtd, self.vida)  # no golpe final mostra só o que realmente tirou
            eventos_dano.append((self.rect.centerx, self.rect.top, dano_real, critico))
        self.vida = max(0, self.vida - qtd)
        if self.vida <= 0:
            self.vivo = False
    # faz a faixa branca esperar e depois descer suavemente até a vida atual
    def atualizar_barra_vida(self, dt):
        if self.vida < self.vida_atrasada:
            if self.espera_faixa > 0:
                self.espera_faixa -= dt
            else:
                self.vida_atrasada = max(self.vida, self.vida_atrasada - VEL_FAIXA_DANO_INIMIGO * dt)
        else:
            self.vida_atrasada = self.vida
    #detecta se o inimigo caiu em um buraco fora da área jogável
    def fora_da_tela(self):
        return self.rect.top > ALTURA + 200

    #método para implementar subclasses do inimigo
    def update(self, dt, solidos, plataformas, player, projeteis):
        raise NotImplementedError("O método update deve ser implementado nas subclasses de Inimigo.")

    def draw_barra_vida(self, tela):
        # Só mostra a barra se o inimigo tiver mais de 1 de vida e já tiver tomado dano
        if self.vida_maxima <= 1 or self.vida >= self.vida_maxima:
            return

        prop_atual = max(0, min(self.vida / self.vida_maxima, 1))
        prop_atrasada = max(0, min(self.vida_atrasada / self.vida_maxima, 1))

        x = self.rect.centerx - LARGURA_BARRA_INIMIGO // 2
        y = self.rect.top - OFFSET_BARRA_INIMIGO - 10

        fundo = pg.Rect(x, y, LARGURA_BARRA_INIMIGO, ALTURA_BARRA_INIMIGO)
        faixa = pg.Rect(x, y, round(LARGURA_BARRA_INIMIGO * prop_atrasada), ALTURA_BARRA_INIMIGO)
        preenchimento = pg.Rect(x, y, round(LARGURA_BARRA_INIMIGO * prop_atual), ALTURA_BARRA_INIMIGO)

        # mesma ordem do hud.py: fundo -> faixa branca -> vida vermelha -> borda
        pg.draw.rect(tela, COR_BARRA_INIMIGO_FUNDO, fundo)
        pg.draw.rect(tela, COR_FAIXA_DANO, faixa)
        pg.draw.rect(tela, COR_BARRA_INIMIGO_VIDA, preenchimento)
        pg.draw.rect(tela, COR_BARRA_INIMIGO_BORDA, fundo, 1)

    #renderização base, provisória até que seja implementado os sprites
    def draw(self, tela):
        pg.draw.rect(tela, self.cor, self.rect)
        self.draw_barra_vida(tela)

#------------------------------------------------------------------------------------------------------------------------------------------

#classe para projéteis disparados pelos inimigos.
class ProjetilInimigo: 
    def __init__(self, x, y, vx, vy, raio=3, cor=COR_PROJETIL_INIMIGO, distancia_max=300, frames=None, fps=14):
        self.anim = None
        self.pos = pg.Vector2(x, y) #posição exata do projétil
        self.origem = pg.Vector2(x, y) #ponto de onde o projétil saiu
        self.vel = pg.Vector2(vx, vy) #velocidade do projétil
        self.rect = pg.Rect(x - raio, y - raio, raio * 2, raio * 2) #caixa de colisão do projétil
        self.cor = cor
        self.ativo = True #booleano para saber se o projétil está ativo ou não
        self.distancia_max = distancia_max #distância (px) até o projétil sumir
        if frames:
            angulo = -math.degrees(math.atan2(vy, vx))  # pygame gira no sentido anti-horário
            girados = [pg.transform.rotate(f, angulo) for f in frames]  # gira uma vez só, aqui
            self.anim = Animation(girados, fps, True)

    def update(self, dt, solidos, player, largura_mapa=LARGURA, altura_mapa=ALTURA):
        if self.anim:
            self.anim.update(dt)
        self.pos += self.vel * dt #desloca posição real multiplicando pelos tempo do frame
        self.rect.center = (round(self.pos.x), round(self.pos.y)) #sincroniza o centro da hitbox com a posição

        if self.pos.distance_to(self.origem) >= self.distancia_max:
            self.ativo = False #percorreu a distância máxima: some
            return
        if not (0 <= self.pos.x <= largura_mapa and 0 <= self.pos.y <= altura_mapa): #verifica se o projétil saiu da tela
            self.ativo = False #marca para remoção, saiu da área visível
            return #interrompe pra n checar sem necessidade

        for s in solidos:
            if self.rect.colliderect(s): #testa se o hitbox atingiu sólido
                self.ativo = False
                return
        if not player.invencivel_dash and self.rect.colliderect(player.rect): #testa se o hitbox atingiu o player (atravessa durante o rolamento)
            player.receber_dano() #jogador toma dano
            self.ativo = False #projétil some
    
    def draw(self, tela):
        if self.anim:
            img = self.anim.imagem
            tela.blit(img, img.get_rect(center=self.rect.center))
        else:
            pg.draw.rect(tela, self.cor, self.rect)

#========================================================================================================================        
#========================================================================================================================


class Patrulheiro(Inimigo):
    _frames = None  # carregados uma vez só, compartilhados por todos os patrulheiros

    @classmethod
# carrega só na primeira vez (precisa do display já criado por causa do convert_alpha)
    def _carregar_frames(cls):
        if cls._frames is None:
            frames = load_strip(
                str(PASTA_BASE / "assets" / "inimigos" / "patrulheiro" / "spritesheet_patrulheiro.png"), 9
            )
            # área realmente ocupada pelo caranguejo, somando todos os frames
            # (usa a mesma área em todos para a animação não "pular" de posição)
            area = frames[0].get_bounding_rect()
            for f in frames[1:]:
                area = area.union(f.get_bounding_rect())
            cls._frames = [f.subsurface(area).copy() for f in frames]
        return cls._frames

    def __init__(self, x, y, vida=12, velocidade=VEL_INIMIGO, cor=COR_INIMIGO):
        super().__init__(x, y,largura=40, altura=28, vida=vida, velocidade=velocidade, cor=cor)
        # cada inimigo tem a sua própria Animation, com seu próprio tempo
        self.anim = Animation(self._carregar_frames(), fps=10, loop=True)
        self.anim.tempo = 0  # só se sua Animation tiver esse atributo; senão apague esta linha

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self.anim.update(dt)  # <-- avança a animação

        if self.no_chao and not self.sensor_chao(solidos, plataformas):
            self.direcao *= -1

        self.vel.x = self.direcao * self.velocidade
        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)

        if bateu:
            self.direcao *= -1

        if self.rect.colliderect(player.rect):
            player.receber_dano()

    def draw(self, tela):
        img = self.anim.imagem
        if self.direcao == -1:
            img = pg.transform.flip(img, True, False)  # espelha quando anda pra esquerda
        # o sprite (68x68) é maior que a hitbox (20x30): alinha pelo centro-baixo
        pos = img.get_rect(midbottom=self.rect.midbottom)
        pos.y += 2
        tela.blit(img, pos)
        self.draw_barra_vida(tela)
        
class Atirador(Inimigo): #inimigo atirador fixo(estilo torreta)
    COMPRIMENTO_MIRA = 300 #comprimento máximo do laser travado (px), igual pra todos os atiradores, independente do alcance
    _frames = None  # dict {nome_do_estado: [frames]}, compartilhado por todos os atiradores
    FPS = {'aguardando': 6, 'mirando': 12, 'travado': 16, 'disparo': 20}
    DURACAO_DISPARO = 3 / 20  # 3 frames a 20 fps
    ARTE_OLHA_DIREITA = True    # se a arte original olha para a esquerda, troque para False
    OLHO = (34, 37)             # (x a partir da esquerda da imagem, y a partir do chão): o mesmo ponto que você já usa no draw
    RAIO_PUPILA = 2             # quantos pixels a pupila anda dentro do olho
    CORTE_INCLINACAO = 0.55     # a partir de que altura (0 a 1) o sprite "inclina" (topo = cabeça/tronco)
    INCLINACAO_MAX = 2          # pixels que o topo se desloca em direção ao player
    @classmethod
    def _carregar_frames(cls):
        if cls._frames is None:
            pasta = PASTA_BASE / "assets" / "inimigos" / "atirador"
            cls._frames = {
                'aguardando': load_strip(str(pasta / "atirador_aguardando.png"), 4),
                'mirando':    load_strip(str(pasta / "atirador_mirando.png"), 4),
                'travado':    load_strip(str(pasta / "atirador_travado.png"), 4),
                'disparo':    load_strip(str(pasta / "atirador_disparo.png"), 3),
            }
        return cls._frames
    _frames_proj = None
    @classmethod
    def _carregar_proj(cls):
        if cls._frames_proj is None:
            cls._frames_proj = load_strip(
                str(PASTA_BASE / "assets" / "inimigos" / "atirador" / "atirador_projetil.png"), 4)
        return cls._frames_proj
    
    def __init__(self, x, y, vida=6, cadencia=2.0, alcance=260, vel_projetil=VEL_PROJETIL_INIMIGO, tempo_carga=0.4, tempo_trava=0.5, cor=COR_ATIRADOR):
        super().__init__(x, y, largura=32, altura=50, vida=vida, cor=cor)
        
        self.cadencia = cadencia #cooldown entre disparos
        self.alcance = alcance
        self.vel_projetil = vel_projetil
        self.tempo_carga = tempo_carga #tempo que a mira ainda acompanha o player
        self.tempo_trava = tempo_trava #tempo com a mira travada antes do disparo (janela pro player desviar)

        self.estado = 'aguardando' #estados: 'aguardando' -> 'mirando' -> 'travado' -> dispara -> 'aguardando'
        self.timer = 0.6 #delay pra evitar que atire logo no inicio
        self.direcao_mira = None #vetor unitário da mira (sempre Vector2 ou None)
        self.fim_mira = None #ponto final da linha de mira, calculado quando a mira trava
        self.nome_anim = 'aguardando'
        self.anim = Animation(self._carregar_frames()['aguardando'], self.FPS['aguardando'], True)
        self.timer_disparo = 0.0  # enquanto > 0, toca a animação de disparo
        self.olhar = pg.Vector2(1, 0)

    def _tocar(self, nome, loop=True):
        if nome != self.nome_anim:
            self.nome_anim = nome
            self.anim = Animation(self._carregar_frames()[nome], self.FPS[nome], loop)

    def _atualizar_olhar(self, dt, player):
        if self.estado == 'travado' and self.direcao_mira:
            alvo = pg.Vector2(self.direcao_mira)      # mira travada: olhar congela na linha do tiro
        elif player.vivo:
            alvo = self.direcao_para(player)          # senão, segue o centro do player
        else:
            alvo = pg.Vector2(self.direcao, 0)
        novo = self.olhar.lerp(alvo, min(1.0, 12 * dt))   # 12 = rapidez do acompanhamento
        self.olhar = novo.normalize() if novo.length() > 0.2 else alvo

    #mecânicas feitas na classe inimigo
    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self._atualizar_olhar(dt, player)
        self.aplicar_gravidade(dt)
        self.mover_e_colidir(dt, solidos, plataformas, colidir_plataformas=False)

        if self.timer > 0: #desconta tempo no frame se o cronometro n zerou
            self.timer -= dt

        if self.estado == 'aguardando': #inimigo esperando cooldown acabar
            if abs(player.rect.centerx - self.rect.centerx) > 6:
                self.olhar_para(player)
            if self.timer <= 0 and self.distancia_para(player) <= self.alcance: #verica se o tempo zerou e se o jogador tá no alcance
                self.estado = 'mirando' #muda de estado para mirar
                self.timer = self.tempo_carga #reseta o timer para o tempo de carga do tiro
                self.direcao_mira = self.direcao_para(player) #direção inicial da mira (vetor unitário)
        elif self.estado == 'mirando': #mira ainda acompanha o player
            if abs(player.rect.centerx - self.rect.centerx) > 6:
                self.olhar_para(player)
            self.direcao_mira = self.direcao_para(player) #atualiza a direção pra acompanhar o centro do player
            if self.timer <= 0: #acabou o tempo de acompanhar: TRAVA a mira
                self.estado = 'travado'
                self.timer = self.tempo_trava #tempo que o player tem para desviar
                self.fim_mira = self.calcular_fim_mira(solidos) #linha fixa até onde o tiro vai
        elif self.estado == 'travado': #mira travada: não atualiza mais a direção
            if self.timer <= 0: #acabou a janela de esquiva: dispara na direção travada
                self.atirar(projeteis)
                self.estado = 'aguardando' #volta para o estado de espera
                self.timer = self.cadencia #reseta o timer para o cooldown do próximo tiro
                self.direcao_mira = None #limpa a mira
                self.fim_mira = None
        if self.rect.colliderect(player.rect):
            player.receber_dano()
        if self.timer_disparo > 0:
            self.timer_disparo -= dt
            self._tocar('disparo', loop=False)
        else:
            self._tocar(self.estado)  # 'aguardando', 'mirando' ou 'travado' têm o mesmo nome do estado
        self.anim.update(dt)

    #avança a partir do atirador na direção travada até bater num sólido, no alcance máximo ou na borda da sala
    def calcular_fim_mira(self, solidos, passo=4):
        inicio = pg.Vector2(self.rect.center)
        alcance_max = self.COMPRIMENTO_MIRA
        ponto = pg.Vector2(inicio)
        for _ in range(int(alcance_max // passo)):
            ponto += self.direcao_mira * passo
            if not (0 <= ponto.x <= self.largura_mapa and 0 <= ponto.y <= self.altura_mapa):
                break
            if any(s.collidepoint(ponto) for s in solidos):
                break
        return ponto

    def atirar(self, projeteis): #cria o projétil na direção que ficou travada
        self.timer_disparo = self.DURACAO_DISPARO
        direcao_tiro = pg.Vector2(self.direcao_mira) if self.direcao_mira else pg.Vector2(self.direcao, 0)
        vel = direcao_tiro * self.vel_projetil
        origem = pg.Vector2(self.rect.center)

        if self.fim_mira: #distância exata até onde a linha vermelha termina
            distancia = origem.distance_to(self.fim_mira)
        else: #sem mira calculada: usa o comprimento máximo
            distancia = self.COMPRIMENTO_MIRA

        projeteis.append(ProjetilInimigo(origem.x, origem.y, vel.x, vel.y,
                                                distancia_max=distancia,
                                                frames=self._carregar_proj()))
        
    def draw(self, tela):
        img = self.anim.imagem
        # 1) espelha conforme o lado do player (o draw antigo nunca espelhava)
        espelhar = (self.direcao == 1) != self.ARTE_OLHA_DIREITA
        if espelhar:
            img = pg.transform.flip(img, True, False)
        pos = img.get_rect(midbottom=self.rect.midbottom)
        # 2) inclinação: a parte de cima se desloca em direção ao player, a base fica fixa
        w, h = img.get_size()
        corte = int(h * self.CORTE_INCLINACAO)
        dx = round(self.olhar.x * self.INCLINACAO_MAX)
        tela.blit(img.subsurface((0, corte, w, h - corte)), (pos.x, pos.y + corte))
        tela.blit(img.subsurface((0, 0, w, corte)), (pos.x + dx, pos.y))

        # 3) posição do olho (considerando o espelhamento e a inclinação do topo)
        ox = pos.right - self.OLHO[0] if espelhar else pos.left + self.OLHO[0]
        inicio = pg.Vector2(ox + dx, pos.bottom - self.OLHO[1])

        # 4) pupila que se mexe dentro do olho
        pg.draw.rect(tela, (40, 0, 0), (round(inicio.x) - 2, round(inicio.y) - 2, 4, 4))   # "buraco" do olho
        p = inicio + self.olhar * self.RAIO_PUPILA
        pg.draw.rect(tela, (255, 70, 50), (round(p.x) - 1, round(p.y) - 1, 2, 2))          # pupila

        # 5) linhas de mira (as mesmas de antes, saindo do olho)
        if self.estado == 'mirando' and self.direcao_mira:
            fim = inicio + self.direcao_mira * 28
            pg.draw.line(tela, (255, 200, 90), inicio, fim, 1)
        elif self.estado == 'travado' and self.fim_mira:
            piscando = self.timer < self.tempo_trava * 0.4
            if not piscando or int(self.timer * 20) % 2 == 0:
                pg.draw.line(tela, (255, 60, 60), inicio, self.fim_mira, 2)
        self.draw_barra_vida(tela)

class Bombardeiro(Inimigo):  # voador que patrulha no ar e avança em investidas contra o player
    # estados: 'patrulha' -> 'preparando' -> 'investindo' -> 'recuperando' -> 'patrulha'
    FPS = {
    'patrulha': 8,
    'preparando': 10,
    'investindo': 16,
    'recuperando': 8,
    'atordoado': 8
}

    _frames = None

    @classmethod
    def _carregar_frames(cls):
        if cls._frames is None:
            pasta = PASTA_BASE / "assets" / "inimigos" / "bombardeiro"

            cls._frames = {
                'patrulha': load_strip(
                    str(pasta / "bombardeiro_patrulha.png"), 6
                ),
                'preparando': load_strip(
                    str(pasta / "bombardeiro_preparando.png"), 6
                ),
                'investindo': load_strip(
                    str(pasta / "bombardeiro_investindo.png"), 6
                ),
                'recuperando': load_strip(
                    str(pasta / "bombardeiro_recuperando.png"), 6
                ),
                'atordoado': load_strip(
                    str(pasta / "bombardeiro_atordoado.png"), 6
                )
            }

        return cls._frames

    def __init__(self, x, y, vida=4, alcance=240, cooldown_investida=1.6, tempo_preparo=0.6,
                 vel_investida=380, dist_investida=260, tempo_recuperacao=0.5,
                 cor=COR_BOMBARDEIRO, **_args_antigos):  # **_args_antigos: aceita parâmetros da versão que soltava bombas
        super().__init__(x, y, largura=24, altura=18, vida=vida, velocidade=VEL_BOMBARDEIRO, cor=cor)
        self.alcance = alcance                          # distância para notar o player e preparar a investida
        self.cooldown_investida = cooldown_investida    # espera entre uma investida e outra
        self.tempo_preparo = tempo_preparo              # tempo parado/tremendo antes de avançar (janela pra reagir)
        self.vel_investida = vel_investida              # velocidade durante a investida (px/s)
        self.dist_investida = dist_investida            # distância máxima percorrida na investida (px)
        self.tempo_recuperacao = tempo_recuperacao      # tempo desacelerando depois da investida
        self.estado = 'patrulha'
        self.cooldown = 1.0                             # delay inicial para não atacar logo de cara
        self.timer = 0.0                                # cronômetro do estado atual
        self.tempo = 0.0                                # relógio da ondulação vertical
        self.amplitude = 14                             # quanto sobe e desce em relação à altura de spawn (px)
        self.dir_investida = pg.Vector2(self.direcao, 0)  # direção da investida (travada no fim do preparo)
        self.atordoado = False                          # True se bateu numa parede durante a investida
        self.nome_anim = None
        self.anim = None
        self._tocar('patrulha')

    def _tocar(self, nome):
        if nome != self.nome_anim:
            self.nome_anim = nome

            self.anim = Animation(
                self._carregar_frames()[nome],
                self.FPS[nome],
                True
            )
            
    def _linha_livre(self, player, solidos):  # True se não há sólido entre o bombardeiro e o player
        inicio = self.rect.center
        fim = player.rect.center
        return not any(s.clipline(inicio, fim) for s in solidos)

    #movimento sem gravidade; colide com sólidos e limites da sala; atravessa plataformas
    #retorna (bateu_em_x, bateu_em_y)
    def mover_voando(self, dt, solidos):
        bx = by = False

        #eixo x:
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        if self.rect.left <= 0:
            self.rect.left = 0
            bx = True
        elif self.rect.right >= self.largura_mapa:
            self.rect.right = self.largura_mapa
            bx = True
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.x > 0:
                    self.rect.right = s.left
                elif self.vel.x < 0:
                    self.rect.left = s.right
                bx = True
        self.pos.x = self.rect.x

        #eixo y:
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        if self.rect.top <= 0:
            self.rect.top = 0
            by = True
        elif self.rect.bottom >= self.altura_mapa:
            self.rect.bottom = self.altura_mapa
            by = True
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.y > 0:
                    self.rect.bottom = s.top
                elif self.vel.y < 0:
                    self.rect.top = s.bottom
                by = True
        self.pos.y = self.rect.y

        return bx, by

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self.tempo += dt
        self.timer -= dt
        if self.cooldown > 0:
            self.cooldown -= dt

        #---- define a velocidade de acordo com o estado ----
        if self.estado == 'patrulha':
            self.vel.x = self.direcao * self.velocidade
            altura_alvo = self.spawn.y + math.sin(self.tempo * 3) * self.amplitude
            lim = self.velocidade * 3 #limita a "mola" para o retorno à altura não ficar brusco
            self.vel.y = max(-lim, min(lim, (altura_alvo - self.pos.y) * 4))

        elif self.estado == 'preparando':
            self.olhar_para(player)
            if self.timer > self.tempo_preparo * 0.4: #primeiros 60%: a mira ainda acompanha o player
                self.dir_investida = self.direcao_para(player)
            self.vel = -self.dir_investida * 50 #recua devagar, como quem toma impulso

        elif self.estado == 'investindo':
            self.vel = self.dir_investida * self.vel_investida

        elif self.estado == 'recuperando':
            self.vel *= max(0.0, 1 - 6 * dt) #vai freando

        #---- move ----
        bx, by = self.mover_voando(dt, solidos)

        #---- transições de estado ----
        if self.estado == 'patrulha':
            if bx:
                self.direcao *= -1 #bateu em parede durante a patrulha: inverte
            if (self.cooldown <= 0 and player.vivo and self.distancia_para(player) <= self.alcance
                    and self._linha_livre(player, solidos)):
                self.estado = 'preparando'
                self.timer = self.tempo_preparo
                self.dir_investida = self.direcao_para(player)

        elif self.estado == 'preparando':
            if self.timer <= 0: #direção travada: parte pra cima do player
                self.estado = 'investindo'
                self.timer = self.dist_investida / self.vel_investida #duração máxima da investida
                self.atordoado = False

        elif self.estado == 'investindo':
            if bx or by or self.timer <= 0:
                self.atordoado = bx or by #bater em parede deixa ele tonto (janela pra atacar)
                self.estado = 'recuperando'
                self.timer = self.tempo_recuperacao * (1.8 if self.atordoado else 1.0)

        elif self.estado == 'recuperando':
            if self.timer <= 0:
                self.estado = 'patrulha' #a "mola" da patrulha puxa ele de volta pra altura de spawn
                self.atordoado = False
                self.cooldown = self.cooldown_investida

        if self.rect.colliderect(player.rect): #contato direto causa dano
            player.receber_dano()
            
        nome_anim = self.estado
        if self.estado == 'recuperando' and self.atordoado:
            nome_anim = 'atordoado'
        self._tocar(nome_anim)
        # Atualiza os frames
        self.anim.update(dt)

    def draw(self, tela):
        img = self.anim.imagem
        # A arte original olha para a esquerda.
        # Espelha quando precisar olhar para a direita.
        direcao_visual = self.direcao
        if self.estado in ('preparando', 'investindo', 'recuperando'):
            if self.dir_investida.x != 0:
                direcao_visual = 1 if self.dir_investida.x > 0 else -1
        if direcao_visual == 1:
            img = pg.transform.flip(img, True, False)
        # Ajusta o tamanho para o jogo.
        img = pg.transform.scale(img, (80, 64))
        # Centraliza o personagem na hitbox.
        pos = img.get_rect(center=self.rect.center)
        tela.blit(img, pos)
        self.draw_barra_vida(tela)


class Cacador(Inimigo):  # persegue o player no chão e atira nas 8 direções (cima, baixo, horizontais e diagonais)
    #ordem dos ângulos 0°,45°,90°... em coordenadas de tela (y pra baixo):
    #direita, baixo-direita, baixo, baixo-esquerda, esquerda, cima-esquerda, cima, cima-direita
    DIRECOES = [(1, 0), (0.7071, 0.7071), (0, 1), (-0.7071, 0.7071),
                (-1, 0), (-0.7071, -0.7071), (0, -1), (0.7071, -0.7071)]
    _frames_proj = None
    @classmethod
    def _carregar_proj(cls):
        if cls._frames_proj is None:
            cls._frames_proj = load_strip(
                str(PASTA_BASE / "assets" / "inimigos" / "cacador" / "cacador_projetil.png"), 4)
        return cls._frames_proj
    FPS = {'idle': 6, 'patrulha': 8, 'perseguindo': 14, 'mirando': 20, 'disparo': 15}
    DURACAO_DISPARO = 3 / 15
    DIRS_MIRA = ('e', 'se', 's', 'ne', 'n')
    _frames = None

    @classmethod
    def _carregar_frames(cls):
        if cls._frames is None:
            pasta = PASTA_BASE / "assets" / "inimigos" / "cacador"
            f = {
                'idle':        load_strip(str(pasta / "cacador_idle.png"), 4),
                'patrulha':    load_strip(str(pasta / "cacador_patrulha.png"), 6),
                'perseguindo': load_strip(str(pasta / "cacador_perseguindo.png"), 6),
            }
            for d in cls.DIRS_MIRA:
                f[f'mirando_{d}'] = load_strip(str(pasta / f"cacador_mirando_{d}.png"), 4)
                f[f'disparo_{d}'] = load_strip(str(pasta / f"cacador_disparo_{d}.png"), 3)
            cls._frames = f
        return cls._frames
    
    def _tocar(self, nome, loop=True):
        if nome != self.nome_anim:
            self.nome_anim = nome
            # Identifica o FPS de acordo com o tipo de animação
            if nome.startswith('mirando_'):
                fps = self.FPS['mirando']
            elif nome.startswith('disparo_'):
                fps = self.FPS['disparo']
            else:
                fps = self.FPS[nome]

            self.anim = Animation(
                self._carregar_frames()[nome],
                fps,
                loop
            )


    def __init__(self, x, y, vida=8, velocidade=VEL_CACADOR, cadencia=1.6,
                 alcance_visao=220, alcance_tiro=130, altura_visao=110, tolerancia_angulo=18,
                 tempo_mira=0.35, vel_projetil=VEL_PROJETIL_INIMIGO, cor=COR_CACADOR):
        super().__init__(x, y, largura=20, altura=30, vida=vida, velocidade=velocidade, cor=cor)
        self.cadencia = cadencia                    # cooldown entre disparos
        self.alcance_visao = alcance_visao          # distância horizontal para notar o player e perseguir
        self.alcance_tiro = alcance_tiro            # distância máxima para parar e atirar
        self.altura_visao = altura_visao            # diferença máxima de altura para notar/perseguir o player
        self.tolerancia_angulo = tolerancia_angulo  # erro máximo (graus) entre a direção do player e a do tiro; o máximo possível é 22.5
        self.tempo_mira = tempo_mira                # tempo parado e piscando antes do tiro (janela pra desviar)
        self.vel_projetil = vel_projetil
        self.estado = 'patrulha'                    # 'patrulha' -> 'perseguindo' -> 'mirando' -> 'perseguindo'
        self.cooldown = 0.8
        self.timer = 0.0
        self.dir_mira = pg.Vector2(1, 0)            # direção visual da arma (acompanha o player)
        self.dir_tiro = pg.Vector2(1, 0)            # direção travada do disparo
        self.timer_disparo = 0.0
        self.nome_anim = None
        self.anim = None
        self._tocar('patrulha')

    def _mira_visual(self, d):
        """devolve (sufixo do sprite, espelhar?) para um dos 8 vetores de mira"""
        if d.x == 0:
            nome = 's' if d.y > 0 else 'n'
            return nome, self.direcao == -1
        if d.y == 0:
            return 'e', d.x < 0
        return ('se' if d.y > 0 else 'ne'), d.x < 0

    def _linha_livre(self, player, solidos):  # True se não há sólido entre o caçador e o player
        inicio = self.rect.center
        fim = player.rect.center
        return not any(s.clipline(inicio, fim) for s in solidos)

    #calcula a direção (das 8 possíveis) mais próxima do player e o erro em graus em relação a ela
    def _mira_para(self, player):
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        ang = math.degrees(math.atan2(dy, dx))
        passo = round(ang / 45)
        erro = abs(ang - passo * 45)
        return pg.Vector2(self.DIRECOES[passo % 8]), erro

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        if self.cooldown > 0:
            self.cooldown -= dt

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        linha_livre = self._linha_livre(player, solidos)
        dir_player, erro = self._mira_para(player)

        #decisão de estado (a histerese de 1.4x evita alternar rápido na borda do alcance)
        if self.estado == 'patrulha':
            if (player.vivo and abs(dx) <= self.alcance_visao
                    and abs(dy) <= self.altura_visao and linha_livre):
                self.estado = 'perseguindo'
        elif self.estado == 'perseguindo':
            if (not player.vivo or abs(dx) > self.alcance_visao * 1.4
                    or abs(dy) > self.altura_visao * 1.4):
                self.estado = 'patrulha'

        #comportamento de cada estado
        if self.estado == 'patrulha':
            self.dir_mira = pg.Vector2(self.direcao, 0)
            if self.no_chao and not self.sensor_chao(solidos, plataformas):
                self.direcao *= -1
            self.vel.x = self.direcao * self.velocidade * 0.6
        elif self.estado == 'perseguindo':
            if abs(dx) > 4: #evita virar de lado à toa quando o player está bem em cima/embaixo
                self.olhar_para(player)
            self.dir_mira = dir_player #a arma acompanha o player nas 8 direções
            tem_chao = (not self.no_chao) or self.sensor_chao(solidos, plataformas)
            if dist <= self.alcance_tiro:
                if erro <= self.tolerancia_angulo and linha_livre:
                    self.vel.x = 0 #alinhado: para e atira
                    if self.cooldown <= 0:
                        self.estado = 'mirando'
                        self.timer = self.tempo_mira
                        self.dir_tiro = pg.Vector2(dir_player) #trava a direção do tiro
                elif abs(dx) > 14 and tem_chao:
                    self.vel.x = self.direcao * self.velocidade #se reposiciona pra alinhar com uma das 8 direções
                else:
                    self.vel.x = 0
            elif not tem_chao:
                self.vel.x = 0 #não se joga no buraco atrás do player
            else:
                self.vel.x = self.direcao * self.velocidade
        elif self.estado == 'mirando':
            self.vel.x = 0 #parado, direção travada: o player pode desviar
            self.dir_mira = self.dir_tiro
            self.timer -= dt
            if self.timer <= 0:
                self.atirar(projeteis)
                self.cooldown = self.cadencia
                self.estado = 'perseguindo'

        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)
        if bateu and self.estado == 'patrulha':
            self.direcao *= -1

        sufixo, _ = self._mira_visual(self.dir_mira)
        if self.timer_disparo > 0:
            self.timer_disparo -= dt
            self._tocar(f'disparo_{sufixo}', loop=False)
        elif self.estado == 'mirando':
            self._tocar(f'mirando_{sufixo}')
        elif self.estado == 'perseguindo':
            self._tocar('perseguindo' if abs(self.vel.x) > 1 else 'idle')
        else:
            self._tocar('patrulha')
        self.anim.update(dt)

        if self.rect.colliderect(player.rect): #contato direto causa dano
            player.receber_dano()

    def atirar(self, projeteis): #projétil sai da ponta da arma na direção travada
        self.timer_disparo = self.DURACAO_DISPARO
        self.dir_mira = pg.Vector2(self.dir_tiro)
        d = self.dir_tiro
        origem = pg.Vector2(self.rect.centerx, self.rect.centery - 4) + d * (self.rect.width // 2 + 2)
        vel = d * self.vel_projetil
        projeteis.append(ProjetilInimigo(origem.x, origem.y, vel.x, vel.y,
                                         distancia_max=self.alcance_tiro + 80,
                                         frames=self._carregar_proj(), fps=18))

    def draw(self, tela):
        img = self.anim.imagem
        _, espelhar = self._mira_visual(self.dir_mira)
        mirando = self.estado == 'mirando' or self.timer_disparo > 0
        if not mirando:
            espelhar = self.direcao == -1   # andando/idle: segue a direção do movimento
        if espelhar:
            img = pg.transform.flip(img, True, False)
        pos = img.get_rect(midbottom=self.rect.midbottom)
        tela.blit(img, pos)
        self.draw_barra_vida(tela)

class Kamikaze(Inimigo):  # pequeno e rápido: avisa, corre em linha reta até o player e explode
    # estados: 'patrulha' -> 'alerta' -> 'correndo' -> explode (ou desiste e volta pra 'patrulha')
    _frames = None
    FPS = {
        'patrulha': 8,
        'alerta': 12,
        'correndo': 14,
        'explodindo': 12
    }
    @classmethod
    def _carregar_frames(cls):
        if cls._frames is None:
            pasta = PASTA_BASE / "assets" / "inimigos" / "kamikaze"
            cls._frames = {
                'patrulha': load_strip(
                    str(pasta / "kamikaze_patrulha.png"), 4
                ),
                'alerta': load_strip(
                    str(pasta / "kamikaze_alerta.png"), 4
                ),
                'correndo': load_strip(
                    str(pasta / "kamikaze_correndo.png"), 4
                ),
                'explodindo': load_strip(
                    str(pasta / "kamikaze_explosao.png"), 6
                )
            }
        return cls._frames
    
    def __init__(self, x, y, vida=2, velocidade=VEL_KAMIKAZE, alcance_visao=200, altura_visao=60,
                 tempo_alerta=0.35, tempo_pavio=2.5, raio_explosao=40, dano=3, cor=COR_KAMIKAZE):
        super().__init__(x, y, largura=14, altura=14, vida=vida, velocidade=velocidade, cor=cor)
        self.alcance_visao = alcance_visao    # distância horizontal para notar o player
        self.altura_visao = altura_visao      # diferença máxima de altura para notar o player
        self.tempo_alerta = tempo_alerta      # tempo parado piscando antes de correr (janela pra reagir)
        self.tempo_pavio = tempo_pavio        # tempo máximo correndo antes de desistir
        self.raio_explosao = raio_explosao    # alcance do dano da explosão (px)
        self.dano = dano                      # dano causado ao player na explosão
        self.estado = 'patrulha'
        self.cooldown = 0.8                   # delay inicial para não atacar logo de cara
        self.timer = 0.0
        self.nome_anim = None
        self.anim = None
        self.timer_explosao = 0.0
        self._tocar('patrulha')

    def _tocar(self, nome, loop=True):
        if nome != self.nome_anim:
            self.nome_anim = nome

            self.anim = Animation(
                self._carregar_frames()[nome],
                self.FPS[nome],
                loop
            )

    def _linha_livre(self, player, solidos):  # True se não há sólido entre o kamikaze e o player
        inicio = self.rect.center
        fim = player.rect.center
        return not any(s.clipline(inicio, fim) for s in solidos)

    
    def explodir(self, player):
        # Evita iniciar a explosão mais de uma vez
        if self.estado == 'explodindo':
            return
        self.estado = 'explodindo'
        # Para o movimento
        self.vel.x = 0
        self.vel.y = 0
        # Inicia a animação sem loop
        self._tocar('explodindo', loop=False)
        # Tempo necessário para reproduzir todos os frames
        self.timer_explosao = (
            len(self._carregar_frames()['explodindo'])
            / self.FPS['explodindo']
        )
        # Aplica dano apenas uma vez
        if (player.vivo and
            pg.Vector2(self.rect.center).distance_to(
                player.rect.center
            ) <= self.raio_explosao):
            player.receber_dano(self.dano)
    
    def update(self, dt, solidos, plataformas, player, projeteis):
        # Se estiver explodindo, apenas reproduz a animação
        if self.estado == 'explodindo':
            self.anim.update(dt)
            self.timer_explosao -= dt
            if self.timer_explosao <= 0:
                self.vivo = False
            return
        
        self.atualizar_barra_vida(dt)
        self.timer -= dt
        if self.cooldown > 0:
            self.cooldown -= dt

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery

        if self.estado == 'patrulha':
            if self.no_chao and not self.sensor_chao(solidos, plataformas):
                self.direcao *= -1
            self.vel.x = self.direcao * self.velocidade * 0.3  # patrulha lenta
            if (self.cooldown <= 0 and player.vivo and abs(dx) <= self.alcance_visao
                    and abs(dy) <= self.altura_visao and self._linha_livre(player, solidos)):
                self.estado = 'alerta'
                self.timer = self.tempo_alerta

        elif self.estado == 'alerta':
            self.vel.x = 0                # parado, piscando
            self.olhar_para(player)       # a direção que ele está olhando quando o aviso acabar é a que ele trava
            if self.timer <= 0:
                self.estado = 'correndo'
                self.timer = self.tempo_pavio

        elif self.estado == 'correndo':
            self.vel.x = self.direcao * self.velocidade  # direção travada: dá pra desviar pulando
            if self.timer <= 0:           # pavio acabou sem acertar: desiste
                self.estado = 'patrulha'
                self.cooldown = 1.5

        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)

        if self.estado == 'correndo' and bateu:  # bateu na parede: explode sozinho
            self.explodir(player)
            return
        if not player.invencivel_dash and self.rect.colliderect(player.rect):   # contato direto: explode (ignora durante o rolamento)
            self.explodir(player)
            return
        # Seleciona a animação correspondente ao estado atual
        if self.estado in ('patrulha', 'alerta', 'correndo'):
            self._tocar(self.estado)

        self.anim.update(dt)

    def draw(self, tela):

        # Animação da explosão
        if self.estado == 'explodindo':
            img = self.anim.imagem

            # Explosão maior, centralizada no inimigo
            pos = img.get_rect(center=self.rect.center)
            tela.blit(img, pos)
            return

        # Animações normais
        img = self.anim.imagem

        # Espelha o sprite quando estiver virado para a esquerda
        if self.direcao == -1:
            img = pg.transform.flip(img, True, False)

        # Sprite alinhado pela base da hitbox
        pos = img.get_rect(midbottom=self.rect.midbottom)
        tela.blit(img, pos)

        # Efeitos visuais durante o alerta
        if self.estado == 'alerta':
            pg.draw.circle(
                tela,
                (255, 140, 60),
                self.rect.center,
                self.raio_explosao,
                1
            )
        # Rastro durante a corrida
        elif self.estado == 'correndo':
            rastro = (
                pg.Vector2(self.rect.center)
                - pg.Vector2(self.direcao, 0) * 16
            )
            pg.draw.line(
                tela,
                (255, 170, 90),
                self.rect.center,
                rastro,
                2
            )
        self.draw_barra_vida(tela)

class Chefao(Inimigo):  # chefe final: corre de um lado pro outro, usa laser, lâminas, investida e pulo esmagador
    # estados: 'intro' -> 'correndo' -> (ataque) -> 'recuperando' -> 'correndo' ...
    # ataques: laser (mira->trava->disparo), lâminas (golpe corpo a corpo), investida, pulo (onda de choque)
    # 'atordoado': depois de bater na parede durante a investida (janela pra causar DANO DOBRADO)
    # 'transicao': mudança de fase (invulnerável, solta uma rajada radial de projéteis)
    FASE2_VIDA = FASE2_VIDA
    FASE3_VIDA = FASE3_VIDA
    TEMPO_INTRO = TEMPO_INTRO
    MULT_VEL = MULT_VEL
    COOLDOWN_ATAQUE = COOLDOWN_ATAQUE
    PULO_CURTO = PULO_CURTO
    PULO_ALTO = PULO_ALTO
    VEL_INVESTIDA = VEL_INVESTIDA
    COMPRIMENTO_LASER = COMPRIMENTO_LASER
    ALCANCE_LAMINA = ALCANCE_LAMINA
    COR_LAMINA = COR_LAMINA
    _fonte = None
    PASTA_SPRITES = Path(__file__).parent / "assets" / "boss"
    ALTURA_PERSONAGEM_ALVO = 46  # mesmo tamanho do player (46px de altura)
    ANIMACOES = {
        "run_right":    ("run_right.png",    6, 11, True),
        "run_left":     ("run_left.png",     6, 11, True),
        "blade_attack": ("blade_attack.png", 6, 16, False),
        "palm_laser":   ("palm_laser.png",   6, 10, False),
        # carregadas automaticamente assim que forem geradas em assets/boss/
        "idle":         ("idle.png",         6, 6,  True),
        "investida":    ("investida.png",    6, 14, False),
        "pulo_slam":    ("pulo_slam.png",    6, 10, False),
        "atordoado":    ("atordoado.png",    6, 8,  True),
        "transicao":    ("transicao.png",    6, 10, False),
    }
    SEM_ESPELHAR = {"run_left"}
    # centro horizontal do corpo nos strips ancorados à esquerda (112x80) antes da escala
    CENTROS_X = {
        "blade_attack": 36,
        "palm_laser":   36,
        "investida":    36,
    }

    def __init__(self, x, y, vida=150, velocidade=170, nome="Beliarus Leal Duardo",
                 distancia_ativacao=None, cor=(120, 20, 60)):
        super().__init__(x, y, largura=22, altura=38, vida=vida, velocidade=velocidade, cor=cor)
        self.nome = nome
        self.distancia_ativacao = distancia_ativacao  # None = ativa assim que a sala começa a atualizá-lo; número = ativa quando o player chegar perto
        self.ativado = False                          # a barra grande só aparece depois de ativado
        self.CORES_FASE = (cor, (170, 40, 40), (235, 80, 20))
        self.fase = 1
        self.fase_pendente = False                    # receber_dano avisa que cruzou o limite de fase
        self.estado = 'intro'
        self.timer = self.TEMPO_INTRO
        self.vida_exibida = 0.0                       # vida mostrada na barra (enche durante a intro)
        self.cooldown_ataque = 1.2
        self.tempo_correr = 1.0                       # tempo até inverter o sentido da corrida
        self.ultimo_ataque = None                     # evita repetir o mesmo ataque duas vezes seguidas
        self.flash = 0.0                              # pisca branco ao tomar dano
        self.tempo = 0.0                              # relógio para animações
        self.tremor_tela = 0.0                        # a main pode ler isso para tremer a câmera

        self.dir_laser = pg.Vector2(1, 0)
        self.fim_laser = None
        self.vel_varredura = 0.0                      # graus/s que o laser gira enquanto dispara (fases 2 e 3)
        self.lasers_restantes = 0
        self.timer_dano_laser = 0.0

        self.golpes_restantes = 0
        self.acertou_golpe = False
        self.dir_pulo = 1

        # animações em sprite (carregadas sob demanda após pygame.display.set_mode)
        self.anims = {}
        self.pes_y = {}
        self.centros_x = {}
        self.anim_nome = None
        self._anims_carregadas = False

    def _garantir_animacoes(self):
        if self._anims_carregadas or pg.display.get_surface() is None:
            return
        self._anims_carregadas = True
        escala_base = self.ALTURA_PERSONAGEM_ALVO / 56.0
        for nome, (arquivo, n, fps, loop) in self.ANIMACOES.items():
            caminho = self.PASTA_SPRITES / arquivo
            if not caminho.exists():
                continue
            frames = load_strip(str(caminho), n)
            if abs(escala_base - 1.0) > 0.01:
                frames = [
                    pg.transform.scale(
                        f, (max(1, round(f.get_width() * escala_base)),
                            max(1, round(f.get_height() * escala_base)))
                    )
                    for f in frames
                ]
            self.anims[nome] = Animation(frames, fps=fps, loop=loop)
            self.pes_y[nome] = max((f.get_bounding_rect().bottom for f in frames), default=frames[0].get_height())
            if nome in self.CENTROS_X:
                self.centros_x[nome] = round(self.CENTROS_X[nome] * escala_base)
            else:
                self.centros_x[nome] = frames[0].get_width() // 2

        # sub-animações derivadas dos strips já existentes para casar com os sub-estados da IA
        if "blade_attack" in self.anims:
            bf = self.anims["blade_attack"].frames
            bp, bc = self.pes_y["blade_attack"], self.centros_x["blade_attack"]
            self.anims["lamina_prep"] = Animation(bf[:2], fps=8, loop=False)
            self.pes_y["lamina_prep"], self.centros_x["lamina_prep"] = bp, bc
            self.anims["lamina_golpe"] = Animation(bf[2:], fps=22, loop=False)
            self.pes_y["lamina_golpe"], self.centros_x["lamina_golpe"] = bp, bc
            # fallback de postura parada enquanto idle.png não existe
            if "idle" not in self.anims:
                self.anims["idle"] = Animation([bf[5]], fps=1, loop=True)
                self.pes_y["idle"], self.centros_x["idle"] = bp, bc

        if "palm_laser" in self.anims:
            lf = self.anims["palm_laser"].frames
            lp, lc = self.pes_y["palm_laser"], self.centros_x["palm_laser"]
            self.anims["laser_mira"] = Animation(lf[:2], fps=6, loop=False)
            self.pes_y["laser_mira"], self.centros_x["laser_mira"] = lp, lc
            self.anims["laser_trava"] = Animation([lf[2]], fps=1, loop=True)
            self.pes_y["laser_trava"], self.centros_x["laser_trava"] = lp, lc
            self.anims["laser_disparo"] = Animation(lf[3:5], fps=12, loop=True)
            self.pes_y["laser_disparo"], self.centros_x["laser_disparo"] = lp, lc

        if "investida" in self.anims:
            inf = self.anims["investida"].frames
            ip, ic = self.pes_y["investida"], self.centros_x["investida"]
            self.anims["invest_prep"] = Animation(inf[:2], fps=6, loop=False)
            self.pes_y["invest_prep"], self.centros_x["invest_prep"] = ip, ic
            self.anims["investindo"] = Animation(inf[2:5], fps=16, loop=True)
            self.pes_y["investindo"], self.centros_x["investindo"] = ip, ic

    def _escolher_animacao(self):
        e = self.estado
        if e == 'correndo':
            return 'run_left' if (self.direcao == -1 and 'run_left' in self.anims) else 'run_right'
        if e in ('lamina_prep', 'lamina_golpe', 'laser_mira', 'laser_trava', 'laser_disparo'):
            if e in self.anims:
                return e
        if e == 'invest_prep':
            return 'invest_prep' if 'invest_prep' in self.anims else 'lamina_prep'
        if e == 'investindo':
            if 'investindo' in self.anims:
                return 'investindo'
            return 'run_left' if (self.direcao == -1 and 'run_left' in self.anims) else 'run_right'
        if e == 'pulo':
            if 'pulo_slam' in self.anims:
                return 'pulo_slam'
            return 'run_left' if (self.direcao == -1 and 'run_left' in self.anims) else 'run_right'
        if e == 'atordoado' and 'atordoado' in self.anims:
            return 'atordoado'
        if e == 'transicao' and 'transicao' in self.anims:
            return 'transicao'
        return 'idle' if 'idle' in self.anims else 'run_right'

    def _atualizar_animacao(self, dt):
        self._garantir_animacoes()
        if not self.anims:
            return
        nome = self._escolher_animacao()
        if nome not in self.anims:
            nome = next(iter(self.anims))
        if nome != self.anim_nome:
            self.anim_nome = nome
            self.anims[nome].reset()
        vel_dt = dt * (1.8 if self.estado == 'investindo' and nome in ('run_right', 'run_left') else 1.0)
        self.anims[nome].update(vel_dt)

    #-------------------------------------------------- utilidades --------------------------------------------------
    @property
    def invulneravel(self):
        return self.estado in ('intro', 'transicao')

    def _fase_atual(self):
        prop = self.vida / self.vida_maxima
        if prop > self.FASE2_VIDA:
            return 1
        if prop > self.FASE3_VIDA:
            return 2
        return 3

    def _olho(self):  # ponto de onde sai o laser
        return pg.Vector2(self.rect.centerx, self.rect.top + 10)

    def _mirar(self, player):  # vetor unitário do olho até o player
        v = pg.Vector2(player.rect.center) - self._olho()
        return v.normalize() if v.length() > 0 else pg.Vector2(self.direcao, 0)

    def _calcular_fim_laser(self, solidos, passo=6):  # avança até bater em sólido, borda da sala ou alcance máximo
        ponto = pg.Vector2(self._olho())
        for _ in range(int(self.COMPRIMENTO_LASER // passo)):
            ponto += self.dir_laser * passo
            if not (0 <= ponto.x <= self.largura_mapa and 0 <= ponto.y <= self.altura_mapa):
                break
            if any(s.collidepoint(ponto) for s in solidos):
                break
        return ponto

    def _hitbox_lamina(self):  # área do golpe na frente do chefe
        x = self.rect.right if self.direcao == 1 else self.rect.left - self.ALCANCE_LAMINA
        return pg.Rect(x, self.rect.top + 3, self.ALCANCE_LAMINA, self.rect.height - 6)

    def _onda_de_choque(self, projeteis):  # duas ondas rasteiras: o player precisa pular
        y = self.rect.bottom - 8
        for sinal in (-1, 1):
            x = self.rect.centerx + sinal * (self.rect.width // 2)
            projeteis.append(ProjetilInimigo(x, y, sinal * 260, 0, raio=6, cor=(255, 150, 40), distancia_max=280))

    def _rajada_radial(self, projeteis):  # anel de projéteis na troca de fase (mais projéteis a cada fase)
        n = 8 + 4 * self.fase
        c = pg.Vector2(self.rect.center)
        for i in range(n):
            d = pg.Vector2(1, 0).rotate(360 / n * i)
            projeteis.append(ProjetilInimigo(c.x, c.y, d.x * 200, d.y * 200, raio=4, cor=(255, 90, 160), distancia_max=300))

    #-------------------------------------------------- dano --------------------------------------------------
    def receber_dano(self, qtd=1, critico=False):
        if not self.vivo or self.invulneravel:
            return  # na intro e na troca de fase não toma dano
        if self.estado == 'atordoado':
            qtd *= 2  # recompensa por fazer o chefe bater na parede
            critico = True
        super().receber_dano(qtd, critico)
        self.flash = 0.08
        if self.vivo and self._fase_atual() > self.fase:
            self.fase_pendente = True

    #-------------------------------------------------- IA --------------------------------------------------
    def _voltar_correr(self):
        self.estado = 'correndo'
        self.cooldown_ataque = self.COOLDOWN_ATAQUE[self.fase - 1]
        self.tempo_correr = random.uniform(0.9, 1.9)

    def _iniciar_transicao(self, projeteis):
        self.estado = 'transicao'
        self.timer = 1.4
        self.tremor_tela = 0.6
        self._rajada_radial(projeteis)

    def _escolher_ataque(self, player):
        dist = self.distancia_para(player)
        opcoes = []
        if dist <= 120:
            opcoes += ['lamina'] * 3    # player colado: corpo a corpo
        else:
            opcoes += ['investida'] * 2  # player longe: investida
        opcoes += ['laser'] * 2
        if self.fase >= 2:
            opcoes.append('pulo')
        opcoes_sem_repeticao = [o for o in opcoes if o != self.ultimo_ataque]
        ataque = random.choice(opcoes_sem_repeticao or opcoes)
        self.ultimo_ataque = ataque
        self.olhar_para(player)

        if ataque == 'laser':
            self.estado = 'laser_mira'
            self.timer = 0.8 - 0.15 * (self.fase - 1)       # tempo em que a mira ainda acompanha o player
            self.lasers_restantes = 2 if self.fase == 3 else 1  # na fase 3 dispara dois lasers seguidos
        elif ataque == 'lamina':
            self.estado = 'lamina_prep'
            self.timer = 0.45 - 0.08 * (self.fase - 1)
            self.golpes_restantes = self.fase                # combo: 1, 2 ou 3 golpes
        elif ataque == 'investida':
            self.estado = 'invest_prep'
            self.timer = 0.7 - 0.1 * (self.fase - 1)
        elif ataque == 'pulo':
            self.estado = 'pulo'
            self.timer = 0.25                                # tempo mínimo no ar (evita "pousar" no mesmo frame)
            self.dir_pulo = self.direcao
            self.vel.y = -self.PULO_ALTO
            self.no_chao = False

    def _agir(self, dt, solidos, plataformas, player):  # define velocidades e efeitos contínuos de cada estado
        e = self.estado
        if e == 'intro':
            self.vel.x = 0
            self.vida_exibida = self.vida_maxima * (1 - max(0.0, self.timer) / self.TEMPO_INTRO)
            self.vida_atrasada = self.vida_exibida  # sem faixa branca durante o enchimento
            return
        self.vida_exibida = self.vida

        if e == 'correndo':
            self.vel.x = self.direcao * self.velocidade * self.MULT_VEL[self.fase - 1]
            if self.no_chao and not self.sensor_chao(solidos, plataformas):
                self.direcao *= -1  # não cai em buraco
            self.tempo_correr -= dt
            if self.tempo_correr <= 0:  # vai e volta pela arena
                self.direcao *= -1
                self.tempo_correr = random.uniform(0.9, 1.9)
                if self.no_chao and random.random() < 0.4:
                    self.vel.y = -self.PULO_CURTO  # pulinho aleatório pra ficar imprevisível
        elif e == 'laser_mira':
            self.vel.x = 0
            self.olhar_para(player)
            self.dir_laser = self._mirar(player)  # ainda acompanha o player
        elif e == 'laser_trava':
            self.vel.x = 0  # mira travada: janela pra sair da linha
        elif e == 'laser_disparo':
            self.vel.x = 0
            self.dir_laser = self.dir_laser.rotate(self.vel_varredura * dt)  # fases 2/3: o laser varre
            self.fim_laser = self._calcular_fim_laser(solidos)
            if (self.timer_dano_laser <= 0 and player.vivo
                    and player.rect.clipline(tuple(self._olho()), tuple(self.fim_laser))):
                player.receber_dano()
                self.timer_dano_laser = 0.35
        elif e == 'lamina_prep':
            self.vel.x = 0
        elif e == 'lamina_golpe':
            self.vel.x = self.direcao * 260  # avança um pouco no golpe
            if not self.acertou_golpe and player.vivo and self._hitbox_lamina().colliderect(player.rect):
                player.receber_dano()
                self.acertou_golpe = True
        elif e == 'invest_prep':
            self.vel.x = 0
        elif e == 'investindo':
            self.vel.x = self.direcao * self.VEL_INVESTIDA
            if not self.acertou_golpe and player.vivo and self._hitbox_lamina().colliderect(player.rect):
                player.receber_dano()
                self.acertou_golpe = True
        elif e == 'pulo':
            self.vel.x = self.dir_pulo * self.velocidade * 1.6  # pula na direção em que estava olhando pro player
        else:  # recuperando, atordoado, transicao
            self.vel.x = 0

    def _decidir(self, bateu, solidos, player, projeteis):  # transições de estado (depois do movimento)
        e = self.estado
        if e == 'intro':
            if self.timer <= 0:
                self._voltar_correr()
        elif e == 'correndo':
            if bateu:
                self.direcao *= -1
                self.tempo_correr = random.uniform(0.9, 1.9)
            if self.cooldown_ataque <= 0 and player.vivo:
                self._escolher_ataque(player)
        elif e == 'laser_mira':
            if self.timer <= 0:
                self.estado = 'laser_trava'
                self.timer = 0.5 if self.fase < 3 else 0.35
                self.fim_laser = self._calcular_fim_laser(solidos)
        elif e == 'laser_trava':
            if self.timer <= 0:
                self.estado = 'laser_disparo'
                self.timer = 0.9
                self.vel_varredura = (0, 50, 85)[self.fase - 1] * random.choice((-1, 1))
        elif e == 'laser_disparo':
            if self.timer <= 0:
                self.lasers_restantes -= 1
                self.fim_laser = None
                if self.lasers_restantes > 0:  # segundo laser (fase 3)
                    self.estado = 'laser_mira'
                    self.timer = 0.45
                else:
                    self.estado = 'recuperando'
                    self.timer = 0.5
        elif e == 'lamina_prep':
            if self.timer <= 0:
                self.estado = 'lamina_golpe'
                self.timer = 0.18
                self.acertou_golpe = False
                self.golpes_restantes -= 1
        elif e == 'lamina_golpe':
            if self.timer <= 0:
                if self.golpes_restantes > 0:  # próximo golpe do combo, já virando pro player
                    self.olhar_para(player)
                    self.estado = 'lamina_prep'
                    self.timer = 0.28
                else:
                    self.estado = 'recuperando'
                    self.timer = 0.5
        elif e == 'invest_prep':
            if self.timer <= 0:
                self.estado = 'investindo'
                self.timer = 1.6
                self.acertou_golpe = False
        elif e == 'investindo':
            if bateu:  # bateu na parede: fica tonto e vulnerável (dano dobrado)
                self.estado = 'atordoado'
                self.timer = 1.8
                self.tremor_tela = 0.5
            elif self.timer <= 0:
                self.estado = 'recuperando'
                self.timer = 0.6
        elif e == 'pulo':
            if self.no_chao and self.timer <= 0:  # pousou: onda de choque pros dois lados
                self._onda_de_choque(projeteis)
                self.tremor_tela = 0.3
                self.estado = 'recuperando'
                self.timer = 0.6
        elif e in ('recuperando', 'atordoado', 'transicao'):
            if self.timer <= 0:
                self._voltar_correr()

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self.tempo += dt
        self.flash = max(0.0, self.flash - dt)
        self.tremor_tela = max(0.0, self.tremor_tela - dt)
        self.timer_dano_laser = max(0.0, self.timer_dano_laser - dt)
        self.cooldown_ataque -= dt

        #---- espera o player chegar (se configurado) ----
        if not self.ativado:
            if self.distancia_ativacao is None or self.distancia_para(player) <= self.distancia_ativacao:
                self.ativado = True
            else:
                self.vel.x = 0
                self.aplicar_gravidade(dt)
                self.mover_e_colidir(dt, solidos, plataformas)
                self._atualizar_animacao(dt)
                return
        self.timer -= dt

        #---- mudança de fase (interrompe qualquer ataque) ----
        if self.fase_pendente and self.vivo:
            self.fase_pendente = False
            self.fase = self._fase_atual()
            self._iniciar_transicao(projeteis)

        #---- comportamento + física ----
        self._agir(dt, solidos, plataformas, player)
        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)
        self._decidir(bateu, solidos, player, projeteis)
        self._atualizar_animacao(dt)

        if self.estado not in ('intro', 'transicao') and self.rect.colliderect(player.rect):
            player.receber_dano()  # contato direto causa dano

    #-------------------------------------------------- desenho --------------------------------------------------
    def draw_barra_vida(self, tela):
        pass  # o chefe não usa a barrinha pequena: ele tem a barra grande (draw_barra_chefe)

    def _desenhar_laminas(self, tela, rect):
        d = self.direcao
        base = pg.Vector2(rect.centerx + d * (self.rect.width // 2 - 4), rect.centery)
        if self.estado == 'lamina_prep':
            comp, elev = 30, -34    # lâminas erguidas (aviso do golpe)
        elif self.estado == 'lamina_golpe':
            comp, elev = self.ALCANCE_LAMINA - 6, 12
        elif self.estado in ('invest_prep', 'investindo'):
            comp, elev = 46, 0
        else:
            comp, elev = 26, -8 + math.sin(self.tempo * 10) * 4
        for desloc in (0, 16):  # duas lâminas, uma acima da outra
            ponta = base + pg.Vector2(d * comp, elev + desloc - 8)
            pg.draw.line(tela, self.COR_LAMINA, base + pg.Vector2(0, desloc - 8), ponta, 5)

    def draw(self, tela):
        self._garantir_animacoes()
        e = self.estado
        rect = self.rect.copy()
        if e in ('intro', 'lamina_prep', 'invest_prep', 'laser_trava', 'atordoado'):
            rect.x += int(self.tempo * 70) % 3 - 1  # treme antes de atacar ou atordoado

        #---- efeitos dos ataques (linhas de mira, laser e rastro da investida) ----
        olho = self._olho()
        if e == 'laser_mira':
            pg.draw.line(tela, (255, 200, 90), olho, olho + self.dir_laser * 36, 1)
        elif e == 'laser_trava' and self.fim_laser:
            piscando = self.timer < 0.2
            if not piscando or int(self.timer * 20) % 2 == 0:
                pg.draw.line(tela, (255, 60, 60), olho, self.fim_laser, 2)
        elif e == 'laser_disparo' and self.fim_laser:
            pg.draw.line(tela, (255, 120, 40), olho, self.fim_laser, 9)
            pg.draw.line(tela, (255, 255, 255), olho, self.fim_laser, 3)
        elif e == 'invest_prep':
            centro = pg.Vector2(self.rect.center)
            pg.draw.line(tela, (255, 60, 60), centro, centro + pg.Vector2(self.direcao * 240, 0), 2)
        elif e == 'investindo':
            centro = pg.Vector2(self.rect.center)
            pg.draw.line(tela, (255, 70, 70), centro, centro - pg.Vector2(self.direcao * 44, 0), 5)

        if self.anims:
            nome = self.anim_nome or self._escolher_animacao()
            if nome not in self.anims:
                nome = next(iter(self.anims))
            img = self.anims[nome].imagem
            espelhar = (self.direcao == -1) and (nome not in self.SEM_ESPELHAR)
            if espelhar:
                img = pg.transform.flip(img, True, False)

            centro_x = self.centros_x.get(nome, img.get_width() // 2)
            if espelhar:
                centro_x = img.get_width() - centro_x
            pe_y = self.pes_y.get(nome, img.get_height())
            x = rect.centerx - centro_x
            y = rect.bottom - pe_y

            # efeitos visuais no sprite (dano, atordoado e troca de fase)
            if self.flash > 0 or (e == 'transicao' and int(self.tempo * 20) % 2 == 0):
                mascara = pg.mask.from_surface(img)
                img = mascara.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
            elif e == 'transicao':
                tint = img.copy()
                tint.fill((120, 0, 30), special_flags=pg.BLEND_RGB_ADD)
                img = tint
            elif e == 'atordoado' and 'atordoado' not in self.anims:
                tint = img.copy()
                tint.fill((150, 150, 150), special_flags=pg.BLEND_RGB_MULT)
                img = tint

            tela.blit(img, (x, y))
            return

        # fallback provisório caso a pasta assets/boss/ não exista
        cor_atual = self.CORES_FASE[self.fase - 1]
        if self.flash > 0:
            cor_atual = (255, 255, 255)
        elif e == 'atordoado':
            cor_atual = (150, 150, 150)
        elif e == 'transicao':
            cor_atual = (255, 255, 255) if int(self.tempo * 20) % 2 == 0 else (255, 90, 160)
        if e == 'lamina_golpe':
            pg.draw.rect(tela, (255, 255, 255), self._hitbox_lamina(), 2)
        pg.draw.rect(tela, cor_atual, rect)
        cor_olho = (255, 40, 40) if e.startswith('laser') else (255, 230, 80)
        pg.draw.rect(tela, cor_olho, (rect.centerx + self.direcao * 8 - 4, rect.top + 12, 8, 8))
        self._desenhar_laminas(tela, rect)

    def draw_barra_chefe(self, tela):  # barra grande: chame em coordenadas de TELA (HUD), não da câmera
        if not self.ativado or not self.vivo:
            return
        if Chefao._fonte is None:
            Chefao._fonte = pg.font.Font(None, 16)
        larg_tela, alt_tela = tela.get_size()
        largura = int(larg_tela * 0.7)
        altura = 12
        x = (larg_tela - largura) // 2
        y = alt_tela - 28

        prop_atual = max(0.0, min(self.vida_exibida / self.vida_maxima, 1.0))
        prop_atrasada = max(0.0, min(self.vida_atrasada / self.vida_maxima, 1.0))

        fundo = pg.Rect(x, y, largura, altura)
        faixa = pg.Rect(x, y, round(largura * prop_atrasada), altura)
        vida = pg.Rect(x, y, round(largura * prop_atual), altura)

        pg.draw.rect(tela, (30, 10, 15), fundo)
        pg.draw.rect(tela, (255, 255, 255), faixa)                      # faixa branca do dano recente
        pg.draw.rect(tela, self.CORES_FASE[self.fase - 1], vida)          # vida (muda de cor a cada fase)
        for limite in (self.FASE2_VIDA, self.FASE3_VIDA):                 # marcas onde começam as fases
            mx = x + round(largura * limite)
            pg.draw.line(tela, (20, 5, 10), (mx, y), (mx, y + altura), 2)
        pg.draw.rect(tela, (240, 240, 240), fundo, 2)

        texto = Chefao._fonte.render(f"{self.nome}  -  FASE {('I', 'II', 'III')[self.fase - 1]}", True, (240, 240, 240))
        tela.blit(texto, (x, y - texto.get_height() - 4))
