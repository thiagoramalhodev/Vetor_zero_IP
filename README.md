## Membros da Equipe
### Heitor Samuel (hsso)
### Daniel França (dfbdf)
### Thiago Ramalho (trs7)
### Everton Júnior (ejgc)
### Marcelo Duque (mdr3)

---

## Imagens do Jogo
<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/da76d002-d75f-484f-97c6-11a07e5e8ec3" />
Tela inicial



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/4729b7a8-55ce-4d16-ad9f-6cbd66314e83" />
Poção de cura, sucatas e hud de dicas



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/1d2dbb63-8a76-4b36-a75f-053358edef84" />
Mapa do jogo



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/a892a0cd-74cf-47fc-b514-ffb4bc4d6db9" />
Tela de pausa



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/33a42c6f-31f2-41c9-b4ae-4a0552e01973" />
Tela de game over



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/4462ddd7-3f12-45ed-a814-589b8d77d1d9" />
Inimigo caçador robótico e seu projétil



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/cf908310-234c-4b33-803a-432248689cc4" />
Inimigos caranguejo patrulheiro, filhote kamikaze e boi voador 



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/feb5cda1-0a92-48c8-8443-f84a2295f18d" />
Loja do mercador



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/2d3b2960-8b48-4783-a2ef-5a02e20726d5" />
Itens da loja do mercador



<img width="1366" height="767" alt="image" src="https://github.com/user-attachments/assets/7e86ec0a-7a8c-4113-918c-ec1777842c05" />
Player usando o laço para atravessar



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/57723ecc-c738-4176-b1f3-1cf69fc66774" />
Efeito da armadura do player. Na imagem caranguejo patrulheiro e boi voador



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/f4dcb02e-1a8d-4e7f-bdee-c38124670ac1" />
Player usando as garras na parede



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/88cd5cab-09a3-4a1d-8a80-3b2b14929fac" />
Inimigo boi voador e cacto atirador



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/574e3ad9-e060-48ec-a913-a7ed8ad1abaf" />
Laser do Chefão, apenas um dos ataques



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/59f47052-d4a7-4260-b90d-3f85917b4737" />
Chefão Final



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/eec3c9d4-5966-4d69-876e-987076c17cd0" />
Tela de saves



<img width="1366" height="768" alt="image" src="https://github.com/user-attachments/assets/ff330f0a-c596-43a6-a859-0d404173046c" />
Inventário do player



---

## Arquitetura do Projeto

# Vetor Zero: arquitetura do projeto

## Projeto de Introdução à Programação: como o código do jogo foi organizado

## 1. Visão geral do projeto

O Vetor Zero é um jogo de estilo metroidvania 2D de ação e plataforma feito em Python com a biblioteca Pygame. Você controla o Bullseye, um pistoleiro ciborgue, por um mapa de salas conectadas, enfrentando inimigos, pegando itens e módulos equipáveis para chegar até um chefe.

A gente tentou seguir uma ideia simples desde o começo: cada arquivo cuida de uma responsabilidade. Por exemplo: os arquivos do player, dos inimigos e das salas ficam separados, e o main.py junta tudo e faz o jogo rodar.

Outra decisão importante foi a resolução. O jogo é desenhado em uma tela pequena de 480 x 270 pixels (chamada de canvas) e depois ampliada para a janela. Assim, o visual de pixel art fica mais nítido e o jogo continua leve.

## 2. Pastas e arquivos do projeto

Dentro da pasta principal do jogo ficam os arquivos .py, uma pasta assets (imagens, fontes e sons), uma pasta saves (os saves em JSON) e uma pasta separada só com os frames da cutscene.

| Arquivo | O que faz |
|---|---|
| main.py | O arquivo principal do jogo: cria tudo, controla os estados e roda o loop principal. |
| settings.py | Define todas as constantes do jogo (tamanhos, velocidades, cores, valores de dano, custos...). |
| player.py | Define toda a lógica do personagem: movimento, pulo, dash, gancho, garras, tiro, lâmina, vida e armadura. |
| animacao.py | Carrega os sprites das imagens e troca de quadro conforme o tempo. |
| morte.py | Faz a animação de morte do player e a tela "VOCÊ MORREU". |
| inimigos.py | Define a classe base dos inimigos, cada tipo de inimigo, os projéteis e o chefe. |
| levels.py | Define a classe Sala e todas as salas do mapa. |
| mapa.py | Junta as salas em um único mapa, contendo a posição de cada sala, colisões e câmera. |
| tema.py | Define o visual do cenário, como fundo animado, paredes e plataformas. |
| minimapa.py | Define o minimapa no canto da tela, clicando Tab para expandir. |
| colecionaveis.py | Define a lógica da Sucata, cura, armadura e itens de habilidade (os módulos equipáveis do player). |
| hud.py | Define as partes da interface, como retrato do player, barras de vida e armadura, contador de sucata, textos flutuantes ao pegar os itens e dicas. |
| npcs.py e loja.py | Definem a lógica do mercador e a tela da loja para comprar os itens de cura e armadura. |
| inventario.py | Define o inventário onde o player guarda e usa os itens de cura e armadura. |
| menu.py e tela_slots.py | Definem a lógica do menu principal, menu de pausa e escolha dos 3 saves. |
| save.py | Responsável por ler, gravar e apagar os saves em arquivo JSON. |
| cutscene.py | Responsável por tocar a cutscene do começo a partir de uma sequência de imagens. |

Além disso, na pasta assets tem subpastas separadas por tipo: player, boss, colecionaveis, hud, fundo_animado, tema_datacenter, fontes e sons, entre outras.

## 3. O arquivo principal: o main.py

O main.py é responsável por criar os objetos, chamar cada parte no momento certo e desenhar eles. Todo o jogo gira em torno de um while True (que é o loop principal) que repete umas 60 vezes por segundo, sempre nesta ordem:

1. **Eventos:** ele lê o que o jogador fez (como apertar teclas, clicar no mouse, fechar a janela).
2. **Atualização:** ele muda o estado do jogo (como mover o player, os inimigos, coletar itens...).
3. **Desenho:** ele pinta tudo no canvas.
4. **Apresentação:** ele amplia o canvas para a janela e mostra na tela.

Uma variável muito importante é o dt (delta time), que é o tempo que passou desde o último quadro. Todo movimento é feito como velocidade multiplicada por dt, e por isso o jogo anda na mesma velocidade mesmo se o computador for mais lento. A gente também limita o dt, para o personagem não teleportar quando a janela trava ou é minimizada.

### Os estados do jogo

Para o jogo saber o que está acontecendo, o main.py tem uma variável chamada estado. Cada valor dela é uma tela diferente, e o jogo só processa os eventos e atualiza o que faz sentido para aquele estado:

- menu: tela do menu principal.
- slots: tela da escolha de um dos 3 saves.
- cutscene: a cena inicial (só aparece quando inicia o jogo pela 1ª vez).
- jogando: o momento em que está jogando o jogo.
- pausa: tela de menu de pausa (ESC).
- loja: tela da loja do mercador aberta.
- inventario: tela do inventário aberto.

A loja e o inventário funcionam como janelas que ficam por cima do jogo: enquanto estão abertas, o estado deixa de ser jogando e por isso o mundo fica parado, mas ele continua sendo desenhado ao fundo, ficando escurecido. Além disso, a morte do player não é um estado separado: ela acontece dentro de jogando, quando a condição de player.vivo vira falso.

A música também é escolhida pelo estado e pela sala, sendo uma para menus, uma para o mapa e uma para a arena do chefe.

### A tela e a ampliação do jogo

O jogo inteiro é desenhado em 480 x 270. Na hora de mostrar o jogo, a função apresentar() amplia essa imagem por um número inteiro, como: 2x, 3x..., o que mantém os pixels nítidos, e o que sobrar é suavizado. O resto da janela vira uma barra preta e dá para alternar entre tela cheia e janela apertando F11.

## 4. settings.py: armazena as constantes do jogo

Todo valor que pode ser modificado fica no settings.py: como, por exemplo, gravidade, velocidade do dash, vida máxima, dano do tiro, custo dos itens na loja, cores do HUD, tamanho do minimapa e entre outros. O resto dos arquivos importa dele.

A vantagem de criar esse arquivo é que, para balancear o jogo, a gente muda um número em um único lugar, sem precisar procurar no código. Além disso, tem também um modo de desenvolvimento (--dev), que só liga quando o jogo é iniciado com essa opção e libera um voo para testar o mapa.

## 5. O mundo do jogo: salas, mapa e cenário

### levels.py: define as salas

Nele, existe uma classe base chamada Sala. Cada sala tem largura, altura, sólidos (que não dá para atravessar), plataformas (que dá para atravessar de lado e por baixo), inimigos e saídas para outras salas. As saídas são um dicionário, por exemplo {"esquerda": "inicial"}, e um lado que não aparece ali fica fechado.

Cada sala do jogo, como a antecâmara, as alas, a torre, o mercador, o poço, a arena do chefe, etc., é uma classe que herda da classe Sala e só define o seu layout. Salas maiores que a tela fazem a câmera rolar. A sala da arena tem sua própria regra: ela fecha o buraco do chão enquanto o chefe está vivo, para ninguém cair no poço durante a luta.

Todas as salas são criadas uma única vez com a função criar_salas e ficam guardadas em um dicionário. Assim, cada sala guarda o próprio estado, e os inimigos mortos continuam mortos quando você volta.

### mapa.py: responsável por juntar as salas

A gente não escreveu em nenhuma parte a posição de cada sala no mundo, pois a classe Mapa descobre isso sozinha: ela parte da sala inicial e vai juntando as salas vizinhas, alinhando as aberturas (portas laterais alinhadas pelo chão, passagens verticais pelo centro). Ele também:

- Junta as colisões de salas vizinhas na vertical, para conseguir cruzar um buraco ou poço sem bugar.
- Calcula a câmera, que segue o player e para nas bordas da sala, e que perto de uma passagem vertical mostra um pouco da sala de cima ou de baixo.

### tema.py e minimapa.py

O arquivo tema.py cuida somente do visual: como o fundo animado, paredes, chão e plataformas no estilo de um datacenter. Ele carrega as imagens uma vez e guarda uma camada pronta de cada sala, para não redesenhar tudo a cada quadro. Se a pasta de imagens não existir, usa cores simples e o jogo continua funcionando.

O arquivo minimapa.py monta uma imagem do mapa inteiro no começo e depois só desenha o ponto do player por cima. Apertando a tecla Tab, o mapa expande.

## 6. O player

A classe Player tem um retângulo de colisão (no formato de 20 x 35 px) separado do sprite desenhado, e é esse retângulo que colide com o mundo. A movimentação separa o eixo X e o eixo Y: primeiro move na horizontal e resolve as colisões, depois move na vertical e resolve de novo elas.

O personagem tem bastante elementos e fica tudo no mesmo arquivo:

- **Movimento do player:** são eles: correr, pular com altura variável, pulo duplo, coyote time (pular um instante depois de sair da borda) e jump buffer, descer de plataformas e dash, que dá invencibilidade por um tempo.
- **Habilidades que se desbloqueiam:** gancho (apertando a tecla E, prende em argolas) e garras (escalar paredes marcadas), que só funcionam depois de pegar o item no mapa.
- **Combate:** revólver com munição e recarga e mira automática em inimigos próximos, e a lâmina retrátil em combo de 3 golpes. Existe também chance de dano crítico e o hit stop, uma travada rápida do jogo quando o golpe acerta, que dá peso ao combate.
- **Vida e armadura:** o método receber_dano respeita a invencibilidade temporária e, se o player tiver armadura, ela absorve o golpe no lugar da vida.

As animações vêm do arquivo animacao.py: o método load_strip corta uma imagem em tira em vários quadros, e a classe Animation troca de quadro conforme o dt. O arquivo morte.py usa a mesma ideia para a queda do personagem e também desenha a tela de morte (uma janela escura e a mensagem dizendo que morreu).

## 7. Os inimigos

Todos os inimigos herdam da classe base Inimigo, que já traz o que é comum a todos: posição, vida, gravidade, colisão com o cenário, barra de vida (com uma faixa branca que desce devagar quando levam dano) e o método receber_dano. Cada tipo de inimigo só escreve o próprio comportamento:

- **Patrulheiro:** anda de um lado para o outro e causa dano por contato.
- **Atirador:** fica parado e atira, como uma torreta.
- **Bombardeiro:** voador que patrulha no ar e avança em investidas.
- **Caçador:** persegue o player no chão e atira em 8 direções.
- **Kamikaze:** pequeno e rápido, avisa, corre em linha reta e explode.
- **Beliarius Leal Duardo (Chefão):** o chefe final, com entrada, três fases (que mudam conforme a vida cai) e possui vários ataques: laser, golpe de lâmina, investida e pulo com onda de choque. Se ele bater na parede durante a investida, fica atordoado e leva o dobro de dano.

Quando um inimigo leva dano, ele registra o valor numa lista chamada eventos_dano, e o arquivo main.py transforma isso nos números que sobem na tela (os danos críticos aparecem maiores e amarelos). Dessa forma o inimigo não precisa saber nada sobre desenhar texto.

## 8. Colecionáveis, loja/inventário e HUD

Essa parte é responsável por cuidar de tudo o que o jogador pega, guarda e gasta, e de como o jogo mostra isso na tela.

### colecionaveis.py

Todo item herda da classe Colecionavel, que guarda um retângulo, a sua cor, a mensagem que aparece ao pegar ele, a imagem e um atributo booleano chamado coletado. Quando o player encosta em um item, o atributo vira True e o arquivo main.py limpa a lista depois. Se o arquivo de imagem não existir, o item aparece como um quadrado colorido, então o jogo nunca fica quebrado por falta de arte.

Os tipos de colecionáveis são:

- **Sucata:** é a moeda de troca do jogo, serve para trocar por itens de cura e armadura na sala do mercador. A classe SucataSolta é uma sucata com física própria, que se solta ao eliminar um inimigo, cai e para no chão.
- **Cura:** item que recupera 25 pontos de vida, tendo um custo de 3 sucatas.
- **Armadura:** item que protege a vida do player por um golpe, tendo um custo de 6 sucatas.
- **Itens de habilidade (módulos do player):** o gancho, que fica flutuando em pedestais, e as garras, que servem para escalar as paredes para poder ir em direção à sala do chefe.

### Drop das sucatas e obtenção/gasto dos itens

Quando um inimigo morre por dano, o arquivo main.py sorteia quantas sucatas ele solta. A quantidade que cada inimigo solta é definida por um valor mínimo e um máximo, de forma aleatória entre esses valores, sendo de acordo com o seu tipo. Elas ficam em um dicionário chamado DROP_SUCATA no settings.py; os mais perigosos e difíceis soltam mais. Um kamikaze que explode sozinho não solta nada.

A sucata é gasta na loja do mercador, definida nos arquivos npcs.py e loja.py. O mercador aparece como um sprite, que é a imagem da sua loja com as 3 personagens (se a imagem não existir, vira um retângulo colorido). Chegando perto dele aparece a dica "Aperte F para falar", e a tecla F abre a loja. Comprar itens na loja desconta a sucata e manda o item para o inventário do player, sendo feito no arquivo inventario.py, de onde o jogador usa quando quiser, com limite de 10 itens cada para serem armazenados. O item só vai ser gasto se o player realmente precisa. Por exemplo, ele não pode usar a cura se a vida estiver cheia, e também não pode usar a armadura se ela já estiver equipada.

### hud.py

O HUD do jogo é desenhado direto no canvas, por cima do mundo, por isso fica fixo na tela. Ele tem:

- O retrato do personagem dentro de uma moldura.
- A barra de vida, que possui uma faixa de dano: quando o player leva dano a barra cai na hora e uma faixa clara fica para trás e desce lentamente, mostrando quanto foi perdido (isso é feito com uma vida considerada atrasada que vai em direção à vida atual).
- A barra de armadura, que só aparece quando existe armadura.
- O contador de sucata.
- O nome da sala e as dicas de atalhos (sendo a tecla H responsável por ocultar as dicas).

As barras são um desenho simples de proporção (largura total vezes valor atual dividido pelo máximo) feito dentro do espaço interno de uma moldura em PNG, e o HUD só mostra os números. Quem guarda a vida é o player, e quem guarda a sucata é o arquivo main.py.

O arquivo hud.py também tem os textos flutuantes, a mensagem que sobe e some quando pegamos um item, e o aviso fixo que explica como usar as habilidades novas.

## 9. Menus, saves e cutscene

- **menu.py:** desenha o menu principal e o de pausa. A classe usada é a mesma para os dois: o que muda é o título, as opções e a posição delas na tela. O fundo é uma animação feita com uma sequência de imagens, a logo é uma imagem opcional e o texto usa a fonte VT323, carregada de um arquivo. A tela dos saves reaproveita esse mesmo fundo.
- **tela_slots.py:** mostra os 3 saves com a sala, a sucata e o tempo de jogo de cada um, e pergunta antes de apagar um.
- **save.py:** lê e grava arquivos JSON na pasta saves, um por slot. O que é guardado: a sala, o ponto de respawn, sucata, vida, armadura, se tem gancho e garras, o tempo jogado e o inventário. O jogo salva ao atravessar uma sala e ao sair pelo menu de pausa.
- **cutscene.py:** toca a cena inicial da história do jogo a partir de uma sequência de imagens. Ele carrega um quadro por vez (centenas de imagens grandes ocupariam muita memória) e dá para pular com ESC ou Espaço.

## 10. Como as partes do jogo se conectam

Um exemplo para entender como as partes do jogo se juntam: o trajeto de uma sucata.

1. O player atira e o receber_dano do inimigo é chamado, e o dano entra na lista eventos_dano.
2. A vida do inimigo chega a zero e ele marca vivo = False.
3. O arquivo main.py percebe, remove o inimigo da sala e chama soltar_sucata, que cria as SucataSolta.
4. As sucatas caem até o chão, usando as colisões da sala.
5. O player encosta e o main.py soma ao contador, e o hud.py mostra o texto flutuante.
6. No mercador, a sucata é trocada por uma cura, que vai para o inventário.
7. No inventário, o jogador usa a cura, o player.curar sobe a vida e a barra do HUD responde.

Com esse exemplo dá para perceber um padrão: as classes guardam o seu próprio estado e o arquivo main.py faz a conexão entre elas.

## 11. Escolhas que a gente fez (e por quê)

- **Criar constantes no arquivo settings.py:** para balancear o jogo sem mexer em lógica.
- **Usar Herança:** os itens (sucata, cura e armadura) compartilham a classe base, e os inimigos também. Escrevemos o que têm em comum só uma vez.
- **Uma lista de itens por sala:** o que o player pegou ou o que um inimigo soltou fica guardado na sala, não some quando ele sai e volta.
- **Placeholders e plano B:** quase tudo no jogo tem um retângulo colorido (ou cores simples) caso a imagem não exista. Isso deixou a gente testar a mecânica do jogo antes de ter o design final.
- **Arquivos separados por responsabilidade:** isso permitiu dar menos conflito no Git e mais facilidade para achar as partes do código.

---

## Ferramentas Utilizadas
- Linguagem usada: Python.
- Bibliotecas:
- **Pygame:** é a biblioteca principal do projeto. Utilizamos para criar a janela do jogo, receber os comandos do jogador, desenhar os elementos na tela, controlar as animações, reproduzir sons e trabalhar com colisões.
- **math:** utilizamos para realizar cálculos necessários para a lógica do jogo, como cálculos de ângulos e distâncias.
- **os:** usamos para interagir com o sistema operacional e trabalhar com arquivos e pastas do jogo.
- **pathlib:** utilizamos para facilitar a criação e a manipulação de caminhos, permitindo localizar arquivos do projeto, como imagens, fontes e outros recursos.
- **random:** usamos para gerar valores aleatórios, como a variação nos ataques e a quantidade de sucatas deixadas pelos inimigos.
- **sys:** utilizamos para acessar informações e argumentos da inicialização do programa, permitindo, por exemplo, identificar a opção `--dev` e ativar o modo de desenvolvimento.

---

## Divisão do Projeto
- Daniel França - Mecânicas e lógica do Player principal.
- Heitor Samuel - Coletáveis/Colecionáveis e HUD.
- Thiago Ramalho - Câmera do jogo e construção do mapa.
- Marcelo Duque - Mecânicas e lógica de inimigos.
- Everton Júnior - Organização dos códigos, correção de conflitos, menu do game e trilha sonora e efeitos sonoros.

---

## Conceitos Aprendidos em Sala
- Condicionais: usadas para construir boa parte das lógicas do jogo, tudo o que for ação é preciso de condicionais para ditar como acontece.
- Iteradores: usadas principalmente para atualização do jogo conforme a passagem do tempo (a logica das atualizações de frames por segundo)
- Listas: Servem principalmente para serem iteradas, gerar o efeito de animações no jogo quando armazenam imagens, logica de inventario quando armazenam itens, blocos e estruturas quando armazenam formas fisicas, fases/salas, tem otimas utilidades de organizações das estruturas do jogo.
- Tuplas: Usadas principalmente quando passamos uma sequencia de indices ou constantes que não devem ser alteradas, tuplas garantem mais isso do que listas e são mais leves também
- Funções: Organizam o código como nunca antes visto, da pra segmentar em blocos todos códigos dos arquivos que fazem parte do jogo deixando assim mais organizado, bem estruturado e limpo os códigos. 
- Dicionários: Podem servir para listar itens por meio de simbolos ou valores, facilitam na construção do código de modo geral.
- POO (Programação Orientada à Objetos) : Os principais conceitos aplicados foram Classes e objetos, criamos classes como Player, Sala, Mapa, Inimigo e Colecionavel para representar os elementos do jogo e seus comportamentos.
Herança: utilizamos classes-base para compartilhar características e comportamentos. Por exemplo, os diferentes tipos de inimigos herdam da classe Inimigo, assim como os itens herdam da classe Colecionavel.
Atributos e métodos: cada classe possui seus próprios dados e ações. Por exemplo, o Player possui atributos relacionados à vida e à posição, além de métodos para receber dano e realizar outras ações.
De modo geral POO facilita e muita na construção de um jogo pois permite construir lógicas mais complexas com pouca dificuldade e melhor manutenabilidade.

---

## Desafios Enfrentados
- Bugs e mais bugs conforme o desenvolvimento do jogo foi rolando.
- Conflitos de código na hora do merge.
- Alinhamento de design e lore do jogo.
- Tentar manter o código limpo/organizado.

---

## Lições Aprendidas
- Aprendemos à trabalhar com o github e em equipe principalmente.
- Entendemos como lidar com conflitos de código dos outros.
- Aprendemos o básico de desenvolvimento de games e da biblioteca pygame.
- Aprendemos também a produzir designs e sons para o jogo.

---
