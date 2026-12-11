from pathlib import Path
import pygame as pg

PASTA_RAIZ = Path(__file__).parent
FPS_CUTSCENE = 15  # ~31s para os 469 frames (confortável para leitura dos diálogos)


class Cutscene:
    """Reprodutor de cutscene por sequência de PNGs com carregamento sob demanda.
    Carrega apenas o frame atual na memória (evita consumir ~1 GB de RAM com ~470 frames 960x540)
    e renderiza direto na janela preservando a nitidez dos textos em 16:9."""

    def __init__(self, pasta="bullseye_cutscene_frames", fps=FPS_CUTSCENE):
        self.pasta = PASTA_RAIZ / pasta
        if not self.pasta.is_dir():
            self.pasta = PASTA_RAIZ.parent / pasta
        self.fps = fps
        self.tempo_frame = 1.0 / fps
        if self.pasta.is_dir():
            self.arquivos = sorted(
                p for p in self.pasta.iterdir()
                if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg")
            )
        else:
            self.arquivos = []

        self.fonte_aviso = pg.font.Font(None, 26)
        self._indice_carregado = -1
        self._surf_bruta = None
        self._surf_escalada = None
        self._tam_escalado = None
        self.reset()

    @property
    def tem_frames(self):
        return len(self.arquivos) > 0

    def reset(self):
        self.indice = 0
        self.timer = 0.0
        self.tempo_total = 0.0
        self.terminou = not self.tem_frames
        self._indice_carregado = -1
        self._surf_bruta = None
        self._surf_escalada = None
        self._tam_escalado = None

    def processar_evento(self, evento):
        """Retorna True se o jogador apertou ESC ou Espaço para pular a cutscene."""
        if evento.type == pg.KEYDOWN and self.tempo_total >= 0.35:
            if evento.key in (pg.K_ESCAPE, pg.K_SPACE):
                self.terminou = True
                return True
        return False

    def update(self, dt):
        if self.terminou or not self.tem_frames:
            return
        self.tempo_total += dt
        self.timer += dt
        while self.timer >= self.tempo_frame:
            self.timer -= self.tempo_frame
            self.indice += 1
            if self.indice >= len(self.arquivos):
                self.indice = len(self.arquivos) - 1
                self.terminou = True
                break

    def _carregar_frame_atual(self):
        if not self.tem_frames:
            return None
        if self._indice_carregado != self.indice:
            caminho = str(self.arquivos[self.indice])
            self._surf_bruta = pg.image.load(caminho).convert()
            self._indice_carregado = self.indice
            self._surf_escalada = None
            self._tam_escalado = None
        return self._surf_bruta

    def draw(self, janela):
        janela.fill((0, 0, 0))
        img = self._carregar_frame_atual()
        if img is None:
            return

        jw, jh = janela.get_size()
        iw, ih = img.get_size()
        esc = min(jw / iw, jh / ih)
        w, h = max(1, round(iw * esc)), max(1, round(ih * esc))

        if self._surf_escalada is None or self._tam_escalado != (w, h):
            if (w, h) == (iw, ih):
                self._surf_escalada = img
            else:
                self._surf_escalada = pg.transform.smoothscale(img, (w, h))
            self._tam_escalado = (w, h)

        ox = (jw - w) // 2
        oy = (jh - h) // 2
        janela.blit(self._surf_escalada, (ox, oy))

        # aviso discreto para pular após 1 segundo
        if self.tempo_total >= 1.0:
            texto = self.fonte_aviso.render("Pular [ESC / Espaço]", True, (210, 220, 235))
            margem = 14
            caixa = pg.Surface((texto.get_width() + 14, texto.get_height() + 8), pg.SRCALPHA)
            caixa.fill((0, 0, 0, 140))
            caixa.blit(texto, (7, 4))
            janela.blit(caixa, (ox + w - caixa.get_width() - margem,
                                oy + h - caixa.get_height() - margem))
