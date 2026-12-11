import pygame as pg
from settings import LARGURA, ALTURA

# lado por onde se entra na sala vizinha, dado o lado por onde se saiu
OPOSTO = {"esquerda": "direita", "direita": "esquerda", "cima": "baixo", "baixo": "cima"}


def enquadrar_x(esquerda, direita, centro):
    if direita - esquerda < LARGURA:
        return (esquerda + direita - LARGURA) // 2
    return max(esquerda, min(centro - LARGURA // 2, direita - LARGURA))


class Mapa:
    def __init__(self, salas, sala_inicial):
        self.salas = salas
        self._aberturas = {
            (nome, lado): self._abertura(sala, lado)
            for nome, sala in salas.items() for lado in sala.saidas
        }
        self.origens = self._montar_layout(sala_inicial)
        self.limites_salas = {
            nome: pg.Rect(*self.origens[nome], sala.largura, sala.altura)
            for nome, sala in salas.items()
        }
        self.limites = self.limites_salas[sala_inicial].unionall(
            list(self.limites_salas.values()))
        self.passagens = self._montar_passagens()
        self._colisoes = {nome: self._montar_colisoes(nome) for nome in salas}
        self._agarres = {nome: self._montar_agarres(nome) for nome in salas}

    # ---------- montagem do mapa ----------

    # trecho aberto (sem sólido) de uma borda da sala, como (início, fim).
    # é por esse trecho que o player atravessa a saída daquele lado.
    def _abertura(self, sala, lado):
        if lado in ("esquerda", "direita"):
            x = 0 if lado == "esquerda" else sala.largura - 1
            pontos = [(x, i) for i in range(sala.altura)]
        else:
            y = 0 if lado == "cima" else sala.altura - 1
            pontos = [(i, y) for i in range(sala.largura)]
        livre = [not any(s.collidepoint(p) for s in sala.solidos) for p in pontos]

        # pega o maior trecho livre contínuo
        melhor, inicio = (0, 0), None
        tamanho_melhor = 0
        for i, ok in enumerate(livre + [False]):
            if ok and inicio is None:
                inicio = i
            elif not ok and inicio is not None:
                if i - inicio > tamanho_melhor:
                    melhor, tamanho_melhor = (inicio, i), i - inicio
                inicio = None
        return melhor

    # posiciona cada sala ao lado da vizinha, encaixando as passagens:
    # portas laterais alinhadas pelo chão, passagens verticais pelo centro.
    def _montar_layout(self, sala_inicial):
        origens = {sala_inicial: (0, 0)}
        fila = [sala_inicial]
        while fila:
            nome = fila.pop(0)
            a = self.salas[nome]
            ax, ay = origens[nome]
            for lado, destino in a.saidas.items():
                if destino in origens:
                    continue
                b = self.salas[destino]
                ga = self._aberturas[nome, lado]
                gb = self._aberturas[destino, OPOSTO[lado]]
                if lado in ("esquerda", "direita"):
                    bx = ax + a.largura if lado == "direita" else ax - b.largura
                    by = ay + ga[1] - gb[1]
                else:
                    by = ay - b.altura if lado == "cima" else ay + a.altura
                    bx = ax + (ga[0] + ga[1]) // 2 - (gb[0] + gb[1]) // 2
                origens[destino] = (bx, by)
                fila.append(destino)
        return origens

    # cada passagem é o trecho comum entre a abertura de uma sala e a da vizinha.
    # retorna (x, y, divisa_vertical, comprimento) em coordenadas do mundo.
    def _montar_passagens(self):
        passagens, vistas = [], set()
        for nome, (ax, ay) in self.origens.items():
            a = self.salas[nome]
            for lado, destino in a.saidas.items():
                par = frozenset((nome, destino))
                if par in vistas or destino not in self.origens:
                    continue
                vistas.add(par)
                bx, by = self.origens[destino]
                ga = self._aberturas[nome, lado]
                gb = self._aberturas[destino, OPOSTO[lado]]
                if lado in ("esquerda", "direita"):
                    x = ax + a.largura if lado == "direita" else ax
                    y0, y1 = max(ay + ga[0], by + gb[0]), min(ay + ga[1], by + gb[1])
                    passagens.append((x, y0, True, y1 - y0))
                else:
                    y = ay if lado == "cima" else ay + a.altura
                    x0, x1 = max(ax + ga[0], bx + gb[0]), min(ax + ga[1], bx + gb[1])
                    passagens.append((x0, y, False, x1 - x0))
        return passagens

    def deslocamento(self, origem, destino):
        # Converte coordenadas locais entre salas sem mudar a posição no mundo.
        ox, oy = self.origens[origem]
        dx, dy = self.origens[destino]
        return ox - dx, oy - dy

    def vizinhas_verticais(self, nome):
        return ((lado, destino) for lado, destino in self.salas[nome].saidas.items()
                if lado in ("cima", "baixo"))

    def _montar_colisoes(self, nome):
        sala = self.salas[nome]
        solidos, plataformas = list(sala.solidos), list(sala.plataformas)
        for _, destino in self.vizinhas_verticais(nome):
            vizinha = self.salas[destino]
            dx, dy = self.deslocamento(destino, nome)
            solidos.extend(r.move(dx, dy) for r in vizinha.solidos)
            plataformas.extend(r.move(dx, dy) for r in vizinha.plataformas)
        return solidos, plataformas

    def colisoes(self, nome):
        return self._colisoes[nome]

    def atualizar_colisoes(self, nome):
        """Recalcula as colisões cacheadas da sala (ex.: quando o buraco da arena fecha/abre)."""
        self._colisoes[nome] = self._montar_colisoes(nome)
        for _, destino in self.vizinhas_verticais(nome):
            self._colisoes[destino] = self._montar_colisoes(destino)

    # paredes escaláveis da sala e das vizinhas de cima/baixo (no sistema da sala),
    # para a escalada continuar ao cruzar a divisa (ex: topo do poço -> arena).
    def _montar_agarres(self, nome):
        agarres = list(self.salas[nome].paredes_agarre)
        for _, destino in self.vizinhas_verticais(nome):
            dx, dy = self.deslocamento(destino, nome)
            agarres.extend(r.move(dx, dy) for r in self.salas[destino].paredes_agarre)
        return agarres

    def agarres(self, nome):
        return self._agarres[nome]

    def camera(self, nome, jogador):
        sala = self.limites_salas[nome]
        x = sala.x + jogador.centerx
        y = sala.y + jogador.centery
        camera_x = enquadrar_x(sala.left, sala.right, x)
        topo, fundo = sala.top, sala.bottom

        for lado, destino in self.vizinhas_verticais(nome):
            vizinha = self.limites_salas[destino]
            inicio, fim = self._aberturas[nome, lado]
            distancia_x = max(inicio - jogador.centerx, jogador.centerx - fim, 0)
            proximidade_x = max(0, 1 - distancia_x / (LARGURA / 4))
            divisa = sala.top if lado == "cima" else sala.bottom
            proximidade_y = max(0, 1 - abs(y - divisa) / (ALTURA / 2))

            # Perto do buraco, as duas salas compartilham o enquadramento.
            if lado == "cima":
                topo -= vizinha.height * proximidade_x
            else:
                fundo += vizinha.height * proximidade_x
            comum_esq = max(sala.left, vizinha.left)
            comum_dir = min(sala.right, vizinha.right)
            camera_divisa = enquadrar_x(comum_esq, comum_dir, x)
            camera_x += (camera_divisa - camera_x) * proximidade_x * proximidade_y

        camera_y = max(topo, min(y - ALTURA // 2, fundo - ALTURA))
        return pg.Rect(round(camera_x), round(camera_y), LARGURA, ALTURA)
