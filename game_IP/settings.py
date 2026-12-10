"""
Aqui serão dispostas todas as constantes que seram utilizadas para funcionamento do jogo
desde proporções até quantidade ou intensidades, ou IDs de cores, enfim tudo o que a gente quer que seja
por padrão uma quantidade x, a gente põe aqui e importa para os outros arquivos principalemente o de player.py
e de inimigos.py.
"""
import sys

# Modo de desenvolvimento: desligado por padrão.
# Só é ligado iniciando o jogo com a opção explícita:  python main.py --dev
MODO_DEV = "--dev" in sys.argv[1:]
VEL_VOO = 180  # velocidade (px/s) do voo de desenvolvimento (tecla 0)
COR_VOO = (255, 120, 220)  # cor do aviso "VOO" no HUD

# Proporções de tela e FPS do game
ESCALA = 1
LARGURA = 480
ALTURA = 270
FPS = 60
#

# Cor do player e da tela de fundo.
COR_FUNDO = (20, 25, 35)
COR_PLAYER = (0, 200, 255)
COR_CHAO = (60, 80, 110)
COR_PLATAFORMA = (90, 130, 160)
COR_ANCORAGEM = (230, 200, 70)  # argolas onde o gancho prende
COR_AGARRE = (120, 70, 80)  # faixas das paredes escaláveis com as garras
#

# Físicas do player e mecanicas.
GRAVIDADE = 900
VEL_PULO = -325
VEL_MAX_QUEDA = 550
TEMPO_DESCER = 0.2
VEL_DESCER = 75
VEL_CORTE_PULO = -160
TEMPO_COYOTE = 0.1
VEL_DASH = 180
TEMPO_DASH = 0.4
DASH_COOLDOWN = 0.37
COR_PLAYER_DASH = (190, 245, 255)
PULOS_NO_AR = 1
VEL_PULO_DUPLO = -290
TEMPO_INVENCIVEL_DASH = 0.2
VIDA_MAXIMA = 100
TEMPO_INVENCIVEL_DANO = 1
TEMPO_BUFFER_PULO = 0.1

# Gancho (segurar E perto de uma argola, depois de coletar o item)
# Valores ajustados para os vãos de 240 px do CorredorGancho (argola a 202 px
# acima dos pés na beirada): dá para prender já da beirada e soltar no pilar.
ALCANCE_GANCHO = 250       # distância máxima (px) entre o player e a argola
CORDA_MIN = 50             # corda mais curta possível (não encosta na argola)
CORDA_MAX = 175            # comprimento máximo; acima disso a corda recolhe
VEL_RECOLHER_CORDA = 300   # px/s com que a corda recolhe até CORDA_MAX
ACEL_BALANCO = 300         # aceleração horizontal de A/D enquanto balança
VEL_MAX_BALANCO = 380      # limite de velocidade pendurado
ACEL_AR_IMPULSO = 520      # freio ao apertar contra o impulso depois de soltar
ARRASTO_AR_IMPULSO = 90    # freio leve sem apertar nada depois de soltar
COR_CORDA = (210, 190, 140)

# Garras (escalar paredes marcadas, depois de coletar o item)
VEL_SUBIR_PAREDE = 95      # W/seta para cima
VEL_DESCER_PAREDE = 140    # S/seta para baixo
VEL_TOPO_PAREDE = -240     # impulso ao chegar no topo da parede (sobe na borda)
TEMPO_SEM_AGARRE = 0.2     # depois de pular da parede, não agarra de novo logo

# Combate - revólver ultrassônico (disparos EMP)
MUNICAO_MAX = 6            # balas no tambor
CADENCIA_TIRO = 0.22       # tempo mínimo entre um tiro e outro (s)
TEMPO_RECARGA = 1.1        # tempo para recarregar o tambor inteiro (s)
VEL_TIRO = 420             # velocidade da bala (px/s)
TEMPO_VIDA_TIRO = 0.7      # quanto tempo a bala existe antes de sumir (alcance = VEL * TEMPO)
TAM_TIRO = 4               # tamanho (px) da hitbox da bala
DANO_TIRO = 1              # dano de vida por bala
SOBRECARGA_TIRO = 25       # quanto cada bala enche a barra de sobrecarga EMP do inimigo (0 a 100)
COR_TIRO = (120, 230, 255)        # ciano neon (cor "tecnológica" do Bullseye)
COR_TIRO_NUCLEO = (235, 255, 255) # centro mais claro da bala
TEMPO_IMPACTO = 0.12       # duração do faiscado quando a bala bate em algo (s)
# mira automática estilo Dead Cells: o player só mira para os lados, mas se tiver um inimigo
# na frente dentro deste "cone", o tiro é redirecionado sozinho para ele
ALCANCE_AUTOMIRA = 230     # distância máxima (px) para a mira travar em um inimigo
ANGULO_AUTOMIRA = 50       # abertura do cone (graus para cima ou para baixo da horizontal)
COR_ALVO_MIRA = (255, 90, 90)  # cor das marcações em volta do inimigo travado

# Combate - lâmina retrátil (combo de 3 golpes no botão direito do mouse)
LAMINA_DURACAO = 0.13 # duração de cada golpe ativo e do feixe visual (s)
LAMINA_INTERVALO = 0.16 # tempo mínimo entre um golpe e o próximo dentro do combo (s)
LAMINA_JANELA_COMBO = 0.45 # tempo máximo após um golpe para continuar o combo (s)
LAMINA_COOLDOWN_COMBO = 0.55 # tempo de espera após o 3º golpe para iniciar outra sequência (s)
LAMINA_ALCANCE = 28 # alcance horizontal da hitbox nos golpes 1 e 2 (px)
LAMINA_ALCANCE_FINAL = 36 # alcance horizontal maior no 3º golpe (px)
LAMINA_ALTURA = 30 # altura da hitbox do corte (px)
DANO_LAMINA = 1 # dano dos golpes 1 e 2
DANO_LAMINA_FINAL = 2 # dano do 3º golpe (finalizador do combo)
COR_LAMINA = (60, 185, 255) # azul-ciano do feixe externo da lâmina
COR_LAMINA_NUCLEO = (220, 248, 255) # brilho claro no centro do feixe
HITSTOP_LAMINA = 0.055 # duração da travada (hit stop) ao acertar golpe normal (s)
HITSTOP_LAMINA_FINAL = 0.095 # travada mais forte no 3º golpe ou crítico (s)
HITSTOP_ESCALA = 0.06 # velocidade do jogo durante o hit stop (quase congelado, sem zerar dt)

# Inimigos (valores base)
COR_INIMIGO = (220, 60, 60)  # inimigo de cor vermelha
VEL_INIMIGO = 65  # velocidade do inimigo
COR_ATIRADOR = (180, 70, 230)
COR_PROJETIL_INIMIGO = (255, 220, 60)
VEL_PROJETIL_INIMIGO = 190
COR_BOMBARDEIRO = (180, 90, 220)
VEL_BOMBARDEIRO = 70
LARGURA_BARRA_INIMIGO = 20
ALTURA_BARRA_INIMIGO = 3
OFFSET_BARRA_INIMIGO = 6       # distância (px) acima da cabeça do inimigo
COR_BARRA_INIMIGO_FUNDO = (10, 12, 18)
COR_BARRA_INIMIGO_VIDA = (220, 60, 60)
COR_BARRA_INIMIGO_BORDA = (150, 160, 180)
TEMPO_ESPERA_FAIXA_INIMIGO = 0.35  
VEL_FAIXA_DANO_INIMIGO = 3
COR_CACADOR = (200, 90, 40)
VEL_CACADOR = 70
COR_KAMIKAZE = (220, 60, 160)
VEL_KAMIKAZE = VEL_INIMIGO * 3.5
FASE2_VIDA = 0.66                   # abaixo de 66% da vida entra na fase 2
FASE3_VIDA = 0.33                   # abaixo de 33% entra na fase 3
TEMPO_INTRO = 2.2                   # tempo da entrada (a barra enche nesse tempo; chefe invulnerável)
MULT_VEL = (1.0, 1.25, 1.5)         # multiplicador de velocidade de corrida por fase
COOLDOWN_ATAQUE = (2.0, 1.5, 1.0)   # tempo correndo entre ataques, por fase
PULO_CURTO = 380                    # velocidade do pulinho enquanto corre (ajuste conforme sua GRAVIDADE)
PULO_ALTO = 560                     # velocidade do pulo esmagador
VEL_INVESTIDA = 520                 # px/s durante a investida
COMPRIMENTO_LASER = 560             # alcance do laser (px)
ALCANCE_LAMINA = 60                 # tamanho da hitbox do golpe de lâmina (px na frente do chefe)
COR_LAMINA = (220, 225, 235)
CORES_FASE = None                   # definido no __init__ (usa a cor base na fase 1)
_fonte = None                       # fonte da barra grande (criada na primeira vez que desenhar)


# cor do menu do jogo
COR_TITULO = (230, 230, 255)
COR_TEXTO = (150, 160, 180)
COR_SELECIONADO = (255, 210, 80)

# Colecionáveis (GERAL )
TAM_COLETAVEL = 16          # tamanho (px) do quadradinho do item (moeda)

# Sucata (moeda de troca)
COR_SUCATA = (255, 200, 60)  # cor amarela para a moeda
VALOR_SUCATA = 1           # quanto cada sucata (moeda) vale
# mensagem que aparece ao coletar a sucata
MSG_SUCATA = "Sucata coletada"
# tamanho da letra (o canvas é pequeno: 480x270)
TAM_FONTE_HUD = 14
MARGEM_HUD = 6 # distância entre o HUD e a borda da tela
TAM_ICONE_HUD = 16 # tamanho do ícone da sucata no HUD (separado do tamanho do item)

# Item de cura
COR_CURA = (90, 230, 140)  # cor verde do item de cura
VALOR_CURA = 25            # quanto de vida o item recupera (provisório)
MSG_CURA = "Cura guardada" # mensagem que aparece ao coletar o item de cura

# Armadura (protege a vida: um golpe quebra a armadura e a vida não perde nada)
COR_ARMADURA = (60, 140, 255)   # azul, igual à barra de armadura do HUD
ARMADURA_DURABILIDADE = 1       # quantos golpes a armadura aguenta (provisório)
MSG_ARMADURA = "Armadura guardada"
MSG_ARMADURA_QUEBROU = "Armadura quebrou"

# item da armadura no chão (é uma peça, então é maior que os outros colecionáveis)
LARGURA_ITEM_ARMADURA = 16
ALTURA_ITEM_ARMADURA = 16

# armadura equipada no corpo do player. as medidas são proporções do rect do player
COR_ARMADURA_BORDA = (90, 200, 255)  # cor do contorno em volta do personagem armado
TOM_ARMADURA = (0, 25, 60, 0)        # leve tom azul no sprite (R, G, B, 0). pra desligar: (0, 0, 0, 0)

# Itens de habilidade (coletados uma vez por partida)
TAM_ITEM_HABILIDADE = 12
COR_GANCHO = (230, 200, 70)
COR_GARRAS = (235, 120, 130)
MSG_GANCHO = "Gancho obtido!"
DICA_GANCHO = "Segure E perto de uma argola. A/D balança, solte E para se lançar."
MSG_GARRAS = "Garras obtidas!"
DICA_GARRAS = "Segure a direção contra paredes marcadas. W sobe, S desce."
TEMPO_AVISO_HABILIDADE = 4.5  # segundos que a instrução fica na tela

# Drop da sucata: quando um inimigo morre por dano, ele solta de um valor mínimo e máximo de sucatas, sendo representadas, respectivamente por tuplas.
# a chave do dicionario do drop das sucaras é o nome da classe do inimigo no arquivo inimigos.py
DROP_SUCATA = {
    "Kamikaze": (1, 1),
    "Atirador": (2, 2),
    "Patrulheiro": (2, 3),
    "Bombardeiro": (2, 3),
    "Cacador": (3, 4),
}
DROP_PULO = -140     # define um impulso pra cima quando a sucata sai do inimigo quando ele morrer
DROP_ESPALHA = 60    # espalha aleatoriamente as sucatas pra um lado ou pro outro (px/s), pra não nascerem empilhadas

# Mercador (NPC que troca sucata por itens)
CUSTO_CURA = 3 # define o custo para se obter a cura
CUSTO_ARMADURA = 6 # define o custo para se obter a armadura
COR_MERCADOR = (200, 160, 90)   # define um placeholder para o mercador
LARGURA_NPC = 20
ALTURA_NPC = 34
ALCANCE_INTERACAO = 48   # distância em px do mercador em realação ao player para aparecer a a disponbilidade de falr com o mercador ao aperat "F"

# Inventário
MAX_ITEM_INVENTARIO = 9            # define a quantidade máxima de itens que cabe no inventário 
LARGURA_SLOT = 44                  # define a caixinha de cada item
ALTURA_SLOT = 54                   # define a altura da caixinnha quie vai ficar o item. Aparece a imagem em cima e a quantidade embaixo
TAM_IMG_INVENTARIO = 32            # define o tamanho das imagens dos itens, elas são 32x32, então aparecem no tamanho original
COR_SLOT_INVENTARIO = (28, 34, 48) # define a cor de fundo de cada caixinha

# texto flutuante (aparece ao coletar um item)
TEMPO_TEXTO = 2 # quanto tempo o texto fica na tela
VEL_TEXTO = 30 # quão rápido ele sobe

# HUD (interface)
COR_HUD_TEXTO = (220, 235, 245)  # cor do texto (branco azulado)

# HUD do player (retrato + barras)
TAM_RETRATO = 28                  # quadrado que guarda o retrato (placeholder por enquanto)
COR_RETRATO = COR_PLAYER          # cor do retrato é a mesma cor do player, até definirmoso design
COR_HUD_BORDA = (150, 160, 180)   # cor da borda do retrato e das barras
COR_HUD_FUNDO = (10, 12, 18)      # cor do fundo escuro atrás das barras
LARGURA_BARRA = 80
ALTURA_BARRA_VIDA = 10      # altura da barra da vida (a principal)
ALTURA_BARRA_ARMADURA = 5   # altura da armadura (ela fica embaixo da barra da vida)
ESPACO_BARRAS = 2           # espaço entre a barra de vida e a de armadura
ESPACO_HUD = 4 # define o espaço entre os elementos do HUD
COR_BARRA_VIDA = (220, 60, 60)    # cor vermelha para a barra de vida
COR_BARRA_ARMADURA = (60, 140, 255)
# faixa de dano (o rastro claro que fica na barra quando toma dano)
COR_FAIXA_DANO = (255, 220, 200)  # cor clara para a faixa de dano
TEMPO_ESPERA_FAIXA = 0.5          # define quanto tempo a faixa fica parada antes de descer (s)
VEL_FAIXA_DANO = 30               # define a velocidade a qual ela desce (pontos de vida por segundo)

# alinhamento vertical do bloco do HUD (em px, contados a partir do topo da moldura do retrato)
Y_BARRA_VIDA = -2      # a imagem da vida sobe 2 px, porque as 2 primeiras linhas dela são vazias
Y_BARRA_ARMADURA = 13  # a armadura começa logo depois da vida, com 2 px de espaço
Y_ICONE_SUCATA = 30    # o ícone termina na base da moldura (30 + 16 = 46)

# HUD com as molduras em PNG (assets/hud/)
# espaco = a parte vazia de cada moldura, em (x, y, largura, altura) dentro da imagem.
# é lá dentro que o código desenha o fundo e o preenchimento da barra
ESPACO_BARRA_VIDA = (9, 8, 46, 5)
ESPACO_BARRA_ARMADURA = (11, 6, 42, 5)
ESPACO_MOLDURA = (10, 10, 26, 26)
TAM_MOLDURA_RETRATO = 46    # a moldura do retrato é um quadrado de 46x46
ALTURA_MOLDURA_BARRA = 16   # cada moldura de barra tem 16 de altura (64x16)

# Minimapa (canto superior direito; segurar Tab expande)
MINIMAPA_LARGURA = 84   # tamanho (px) da caixa compacta
MINIMAPA_ALTURA = 48
MINIMAPA_ESCALA = 1 / 30  # 1 px do minimapa compacto = 30 px da sala
COR_MINIMAPA_FUNDO = (10, 12, 18)
COR_MINIMAPA_BORDA = (150, 160, 180)
COR_MINIMAPA_SALA = (45, 55, 75)
COR_MINIMAPA_SALA_ATUAL = (240, 240, 255)  # contorno da sala atual
COR_MINIMAPA_SOLIDO = (90, 110, 140)
COR_MINIMAPA_PLATAFORMA = (150, 190, 215)
COR_MINIMAPA_PASSAGEM = (80, 220, 120)  # verde: portas, aberturas e buracos
COR_MINIMAPA_PLAYER = (255, 30, 30)     # ponto vermelho do player

# Mapa / salas
LARGURA_SALA_LATERAL = LARGURA * 3  # salas de teste com 3 telas de largura
ALTURA_CHAO = 20  # espessura do chão das salas
MARGEM_ENTRADA = 16  # distância (px) da borda onde o player aparece ao entrar numa sala
ESPESSURA_PAREDE = 16  # espessura das paredes e tetos das salas
ALTURA_PORTA = 60  # altura da passagem nas paredes laterais com saída

# --- números de dano ---
COR_TEXTO_DANO = (255, 255, 255)
TEMPO_TEXTO_DANO = 0.7
VEL_TEXTO_DANO = 40

COR_TEXTO_CRITICO = (255, 210, 60)
TEMPO_TEXTO_CRITICO = 1.0
VEL_TEXTO_CRITICO = 30
ACRESCIMO_FONTE_CRITICO = 6   # quanto a fonte do crítico é maior que a do HUD

CHANCE_CRITICO = 0.15         # 15% de chance
MULT_CRITICO = 2              # dano dobrado no crítico

# Dicas de atalhos (canto inferior direito, acima do nome da sala). H esconde/mostra.
# cada item é (tecla, o que faz). pra adicionar outro atalho é só pôr mais uma linha aqui.
ATALHOS_HUD = [
    ("I", "Abrir inventário"),
    ("TAB", "Mapa"),
    ("ESC", "Pausa"),
    ("H", "Ocultar dicas"),
]
COR_TECLA_ATALHO = (255, 210, 80)  # cor da tecla (amarelo)