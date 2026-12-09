import pygame as pg
import player
from settings import (GRAVIDADE, LARGURA, ALTURA, VEL_MAX_QUEDA, COR_INIMIGO,
                      VEL_INIMIGO, COR_ATIRADOR, COR_PROJETIL_INIMIGO,
                      VEL_PROJETIL_INIMIGO, COR_BOMBARDEIRO, VEL_BOMBARDEIRO, COR_FAIXA_DANO,
                      LARGURA_BARRA_INIMIGO, ALTURA_BARRA_INIMIGO,
                      OFFSET_BARRA_INIMIGO, COR_BARRA_INIMIGO_FUNDO,
                      COR_BARRA_INIMIGO_VIDA, COR_BARRA_INIMIGO_BORDA, TEMPO_ESPERA_FAIXA_INIMIGO,
                      VEL_FAIXA_DANO_INIMIGO, COR_CACADOR, VEL_CACADOR)
import math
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
        y = self.rect.top - OFFSET_BARRA_INIMIGO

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
    def __init__(self, x, y, vx, vy, raio=3, cor=COR_PROJETIL_INIMIGO, distancia_max=300):
        self.pos = pg.Vector2(x, y) #posição exata do projétil
        self.origem = pg.Vector2(x, y) #ponto de onde o projétil saiu
        self.vel = pg.Vector2(vx, vy) #velocidade do projétil
        self.rect = pg.Rect(x - raio, y - raio, raio * 2, raio * 2) #caixa de colisão do projétil
        self.cor = cor
        self.ativo = True #booleano para saber se o projétil está ativo ou não
        self.distancia_max = distancia_max #distância (px) até o projétil sumir

    def update(self, dt, solidos, player, largura_mapa=LARGURA, altura_mapa=ALTURA):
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
        if self.rect.colliderect(player.rect): #testa se o hitbox atingiu o player
            player.receber_dano() #jogador toma dano
            self.ativo = False #projétil some
    
    def draw(self, tela): #desenhar o projétil na tela, provisório até implementar sprites
        pg.draw.rect(tela, self.cor, self.rect)

#========================================================================================================================        
#========================================================================================================================

class Patrulheiro(Inimigo):

    def __init__(self, x, y, vida=12, velocidade=VEL_INIMIGO, cor=COR_INIMIGO):
        super().__init__(x, y, vida=vida, velocidade=velocidade, cor=cor)

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        if self.no_chao and not self.sensor_chao(solidos, plataformas): #se tá pisando no chão e tem chão à frente
            self.direcao *= -1 #inverte a direção do inimigo

        #aplicação da física: define velocidade no eixo x, aplica gravidade e resolve colisões
        self.vel.x = self.direcao * self.velocidade 
        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)

        if bateu:
            self.direcao *= -1 #se bateu também inverte o sentido

        #define interação com o jogador
        #no momento, faz o player respawnar caso colida, pois ainda não possui HP
        if self.rect.colliderect(player.rect):
            player.receber_dano()

class Atirador(Inimigo): #inimigo atirador fixo(estilo torreta)
    COMPRIMENTO_MIRA = 300 #comprimento máximo do laser travado (px), igual pra todos os atiradores, independente do alcance

    def __init__(self, x, y, vida=6, cadencia=2.0, alcance=260, vel_projetil=VEL_PROJETIL_INIMIGO, tempo_carga=0.4, tempo_trava=0.5, cor=COR_ATIRADOR):
        super().__init__(x, y, largura=20, altura=30, vida=vida, cor=cor)
        
        self.cadencia = cadencia #cooldown entre disparos
        self.alcance = alcance
        self.vel_projetil = vel_projetil
        self.tempo_carga = tempo_carga #tempo que a mira ainda acompanha o player
        self.tempo_trava = tempo_trava #tempo com a mira travada antes do disparo (janela pro player desviar)

        self.estado = 'aguardando' #estados: 'aguardando' -> 'mirando' -> 'travado' -> dispara -> 'aguardando'
        self.timer = 0.6 #delay pra evitar que atire logo no inicio
        self.direcao_mira = None #vetor unitário da mira (sempre Vector2 ou None)
        self.fim_mira = None #ponto final da linha de mira, calculado quando a mira trava

    #mecânicas feitas na classe inimigo
    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self.aplicar_gravidade(dt)
        self.mover_e_colidir(dt, solidos, plataformas, colidir_plataformas=False)

        if self.timer > 0: #desconta tempo no frame se o cronometro n zerou
            self.timer -= dt

        if self.estado == 'aguardando': #inimigo esperando cooldown acabar
            self.olhar_para(player)
            if self.timer <= 0 and self.distancia_para(player) <= self.alcance: #verica se o tempo zerou e se o jogador tá no alcance
                self.estado = 'mirando' #muda de estado para mirar
                self.timer = self.tempo_carga #reseta o timer para o tempo de carga do tiro
                self.direcao_mira = self.direcao_para(player) #direção inicial da mira (vetor unitário)
        elif self.estado == 'mirando': #mira ainda acompanha o player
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
        direcao_tiro = pg.Vector2(self.direcao_mira) if self.direcao_mira else pg.Vector2(self.direcao, 0)
        vel = direcao_tiro * self.vel_projetil
        origem = pg.Vector2(self.rect.center)

        if self.fim_mira: #distância exata até onde a linha vermelha termina
            distancia = origem.distance_to(self.fim_mira)
        else: #sem mira calculada: usa o comprimento máximo
            distancia = self.COMPRIMENTO_MIRA

        projeteis.append(ProjetilInimigo(origem.x, origem.y, vel.x, vel.y, distancia_max=distancia))

    def draw(self, tela): #renderizar o inimigo e seus efeitos visuais
        if self.estado == 'mirando':
            cor_atual = (255, 240, 120) #amarelo claro: ainda acompanhando o player
        elif self.estado == 'travado':
            cor_atual = (255, 140, 60) #laranja: mira travada, tiro saindo
        else:
            cor_atual = self.cor
        pg.draw.rect(tela, cor_atual, self.rect) #desenha o atirador

        inimigo_centro = pg.Vector2(self.rect.center)
        inicio = inimigo_centro
        if self.estado == 'mirando' and self.direcao_mira:
            fim = inicio + self.direcao_mira * 28
            pg.draw.line(tela, (255, 200, 90), inicio, fim, 1) #linha curta e fina, ainda se mexendo
        elif self.estado == 'travado' and self.fim_mira:
            piscando = self.timer < self.tempo_trava * 0.4 #nos últimos 40% da trava a linha pisca (aviso de tiro iminente)
            if not piscando or int(self.timer * 20) % 2 == 0:
                pg.draw.line(tela, (255, 60, 60), inicio, self.fim_mira, 2) #linha fixa vermelha até o ponto de impacto

        self.draw_barra_vida(tela) #barra de vida por cima de tudo

class Bombardeiro(Inimigo):  # voador que persegue o player na horizontal e solta projéteis só para baixo
    def __init__(self, x, y, vida=4, cadencia=1.8, alcance=240, vel_projetil=VEL_PROJETIL_INIMIGO,
                 distancia_tiro=400, tolerancia=10, cor=COR_BOMBARDEIRO):
        super().__init__(x, y, largura=24, altura=18, vida=vida, velocidade=VEL_BOMBARDEIRO, cor=cor)
        self.cadencia = cadencia              # cooldown entre bombas
        self.alcance = alcance                # distância horizontal para começar a perseguir
        self.vel_projetil = vel_projetil
        self.distancia_tiro = distancia_tiro  # até onde a bomba cai antes de sumir
        self.tolerancia = tolerancia          # margem (px) de alinhamento em x para soltar a bomba
        self.estado = 'patrulha'              # 'patrulha' <-> 'perseguindo'
        self.timer = 1.0                      # delay inicial para não atirar logo de cara
        self.tempo = 0.0                      # relógio da ondulação vertical
        self.amplitude = 14                   # quanto sobe e desce em relação à altura de spawn (px)

    #movimento sem gravidade, só colide com sólidos e com os limites da sala; atravessa plataformas
    def mover_voando(self, dt, solidos):
        bateu_parede = False

        #eixo x:
        self.pos.x += self.vel.x * dt
        self.rect.x = round(self.pos.x)
        if self.rect.left <= 0:
            self.rect.left = 0
            bateu_parede = True
        elif self.rect.right >= self.largura_mapa:
            self.rect.right = self.largura_mapa
            bateu_parede = True
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.x > 0:
                    self.rect.right = s.left
                elif self.vel.x < 0:
                    self.rect.left = s.right
                bateu_parede = True
        self.pos.x = self.rect.x

        #eixo y:
        self.pos.y += self.vel.y * dt
        self.rect.y = round(self.pos.y)
        if self.rect.top <= 0:
            self.rect.top = 0
        elif self.rect.bottom >= self.altura_mapa:
            self.rect.bottom = self.altura_mapa
        for s in solidos:
            if self.rect.colliderect(s):
                if self.vel.y > 0:
                    self.rect.bottom = s.top
                elif self.vel.y < 0:
                    self.rect.top = s.bottom
        self.pos.y = self.rect.y

        return bateu_parede

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        self.tempo += dt
        if self.timer > 0:
            self.timer -= dt

        dx = player.rect.centerx - self.rect.centerx
        player_abaixo = player.rect.centery > self.rect.centery

        #decisão de estado (a histerese de 1.4x evita alternar rápido na borda do alcance)
        if abs(dx) <= self.alcance and player_abaixo:
            self.estado = 'perseguindo'
        elif abs(dx) > self.alcance * 1.4 or not player_abaixo:
            self.estado = 'patrulha'

        #velocidade horizontal
        if self.estado == 'perseguindo':
            if abs(dx) > self.tolerancia:
                self.direcao = 1 if dx > 0 else -1
                self.vel.x = self.direcao * self.velocidade
            else:
                self.vel.x = 0 #alinhado com o player: para em cima dele
        else:
            self.vel.x = self.direcao * self.velocidade

        #velocidade vertical: segue suavemente uma altura-alvo ondulando em torno do spawn
        altura_alvo = self.spawn.y + math.sin(self.tempo * 3) * self.amplitude
        self.vel.y = (altura_alvo - self.pos.y) * 4

        if self.mover_voando(dt, solidos) and self.estado == 'patrulha':
            self.direcao *= -1 #bateu em parede durante a patrulha: inverte

        #solta a bomba se estiver alinhado, com o player abaixo e o cooldown zerado
        if self.estado == 'perseguindo' and abs(dx) <= self.tolerancia and self.timer <= 0:
            self.soltar_bomba(projeteis)
            self.timer = self.cadencia

        if self.rect.colliderect(player.rect): #contato direto causa dano
            player.receber_dano()

    def soltar_bomba(self, projeteis): #projétil sai da base do inimigo e cai reto para baixo
        projeteis.append(ProjetilInimigo(self.rect.centerx, self.rect.bottom,
                                         0, self.vel_projetil, distancia_max=self.distancia_tiro))

    def draw(self, tela):
        cor_atual = (255, 240, 120) if self.estado == 'perseguindo' and 0 < self.timer < 0.2 else self.cor
        pg.draw.rect(tela, cor_atual, self.rect) #pisca amarelo logo antes de soltar a bomba
        self.draw_barra_vida(tela)
        
class Cacador(Inimigo):  # persegue o player no chão e atira só na horizontal, de perto
    def __init__(self, x, y, vida=8, velocidade=VEL_CACADOR, cadencia=1.6,
                 alcance_visao=220, alcance_tiro=130, altura_visao=70, tolerancia_y=30,
                 tempo_mira=0.35, vel_projetil=VEL_PROJETIL_INIMIGO, cor=COR_CACADOR):
        super().__init__(x, y, largura=20, altura=30, vida=vida, velocidade=velocidade, cor=cor)
        self.cadencia = cadencia            # cooldown entre disparos
        self.alcance_visao = alcance_visao  # distância horizontal para notar o player e começar a perseguir
        self.alcance_tiro = alcance_tiro    # distância máxima para parar e atirar (menor que a do Atirador)
        self.altura_visao = altura_visao    # diferença máxima de altura para notar/perseguir o player
        self.tolerancia_y = tolerancia_y    # diferença máxima de altura para atirar (o tiro é reto)
        self.tempo_mira = tempo_mira        # tempo parado e piscando antes do tiro (janela pra desviar)
        self.vel_projetil = vel_projetil
        self.estado = 'patrulha'            # 'patrulha' -> 'perseguindo' -> 'mirando' -> 'perseguindo'
        self.cooldown = 0.8                 # delay inicial para não atirar logo de cara
        self.timer = 0.0                    # tempo restante da mira

    # True se não há sólido entre o caçador e o player (parede bloqueia a visão)
    def _linha_livre(self, player, solidos):
        inicio = self.rect.center
        fim = player.rect.center
        return not any(s.clipline(inicio, fim) for s in solidos)

    def update(self, dt, solidos, plataformas, player, projeteis):
        self.atualizar_barra_vida(dt)
        if self.cooldown > 0:
            self.cooldown -= dt

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        linha_livre = self._linha_livre(player, solidos)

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
            if self.no_chao and not self.sensor_chao(solidos, plataformas):
                self.direcao *= -1 #chegou na beirada: volta
            self.vel.x = self.direcao * self.velocidade * 0.6 #patrulha mais devagar que a perseguição
        elif self.estado == 'perseguindo':
            self.olhar_para(player)
            if abs(dx) <= self.alcance_tiro:
                self.vel.x = 0 #perto o bastante: para
                if abs(dy) <= self.tolerancia_y and self.cooldown <= 0 and linha_livre:
                    self.estado = 'mirando'
                    self.timer = self.tempo_mira
            elif self.no_chao and not self.sensor_chao(solidos, plataformas):
                self.vel.x = 0 #não se joga no buraco atrás do player
            else:
                self.vel.x = self.direcao * self.velocidade
        elif self.estado == 'mirando':
            self.vel.x = 0 #parado, direção travada: o player pode desviar
            self.timer -= dt
            if self.timer <= 0:
                self.atirar(projeteis)
                self.cooldown = self.cadencia
                self.estado = 'perseguindo'

        self.aplicar_gravidade(dt)
        bateu = self.mover_e_colidir(dt, solidos, plataformas)
        if bateu and self.estado == 'patrulha':
            self.direcao *= -1

        if self.rect.colliderect(player.rect): #contato direto causa dano
            player.receber_dano()

    def atirar(self, projeteis): #projétil sai da frente do corpo e vai reto na horizontal (vy = 0)
        origem_x = self.rect.centerx + self.direcao * (self.rect.width // 2 + 2)
        origem_y = self.rect.centery - 4
        projeteis.append(ProjetilInimigo(origem_x, origem_y, self.direcao * self.vel_projetil, 0,
                                         distancia_max=self.alcance_tiro + 80))

    def draw(self, tela):
        if self.estado == 'mirando': #pisca branco/vermelho durante a mira (aviso de tiro iminente)
            cor_atual = (255, 255, 255) if int(self.timer * 20) % 2 == 0 else (255, 70, 70)
        else:
            cor_atual = self.cor
        pg.draw.rect(tela, cor_atual, self.rect)
        #cano da arma, mostra pra que lado ele está olhando
        cano_x = self.rect.right if self.direcao == 1 else self.rect.left - 6
        pg.draw.rect(tela, (30, 30, 30), (cano_x, self.rect.centery - 5, 6, 3))
        self.draw_barra_vida(tela)