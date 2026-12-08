import pygame


def load_strip(caminho, n_frames):
    """Carrega uma tira horizontal de frames e devolve uma lista de imagens.
    Precisa ser chamada DEPOIS de pygame.display.set_mode()."""
    folha = pygame.image.load(caminho).convert_alpha()
    larg_frame = folha.get_width() // n_frames
    alt_frame = folha.get_height()
    return [folha.subsurface((i * larg_frame, 0, larg_frame, alt_frame))
            for i in range(n_frames)]


class Animation:
    """Troca de frame conforme o tempo passa (dt em segundos)."""

    def __init__(self, frames, fps=10, loop=True):
        self.frames = frames
        self.tempo_frame = 1 / fps
        # True: repete (corrida). False: toca uma vez (máscara)
        self.loop = loop
        self.reset()

    def reset(self):
        self.indice = 0
        self.timer = 0.0
        self.terminou = False

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.tempo_frame:
            self.timer -= self.tempo_frame
            self.indice += 1
            if self.indice >= len(self.frames):
                if self.loop:
                    self.indice = 0
                else:
                    self.indice = len(self.frames) - 1
                    self.terminou = True

    @property
    def imagem(self):
        return self.frames[self.indice]
