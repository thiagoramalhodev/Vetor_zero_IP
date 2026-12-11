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


class CutsceneFinal:
    """Cutscene final em 6 cenas 960x540 com crossfade suave, movimento de câmera
    (subindo pelas copas do manguezal até o céu azul vibrante) e tela de encerramento."""

    DURACAO_CENA = 3.8      # segundos por cena
    DURACAO_TRANSICAO = 1.2 # segundos de crossfade entre cenas
    DURACAO_FIM = 4.0       # tempo exibindo o logo sobre o céu azul antes de liberar/encerrar

    def __init__(self, pasta="assets/cutscene_final"):
        self.pasta = PASTA_RAIZ / pasta
        if not self.pasta.is_dir():
            self.pasta = PASTA_RAIZ.parent / pasta
        self.cenas = []
        if self.pasta.is_dir():
            for p in sorted(self.pasta.glob("cena_*.png")):
                self.cenas.append(pg.image.load(str(p)).convert())

        # logo opcional para o encerramento sobre o céu azul
        self.logo = None
        caminho_logo = PASTA_RAIZ / "assets" / "logo_vetor_zero.png"
        if caminho_logo.is_file():
            self.logo = pg.image.load(str(caminho_logo)).convert_alpha()

        caminho_fonte = PASTA_RAIZ / "assets" / "fontes" / "VT323-Regular.ttf"
        if caminho_fonte.is_file():
            self.fonte_fim = pg.font.Font(str(caminho_fonte), 42)
            self.fonte_aviso = pg.font.Font(str(caminho_fonte), 26)
        else:
            self.fonte_fim = pg.font.Font(None, 42)
            self.fonte_aviso = pg.font.Font(None, 26)

        self.duracao_total = (
            max(1, len(self.cenas)) * self.DURACAO_CENA + self.DURACAO_FIM
            if self.cenas else 0.0
        )
        self.reset()

    @property
    def tem_cenas(self):
        return len(self.cenas) > 0

    def reset(self):
        self.tempo = 0.0
        self.terminou = not self.tem_cenas

    def processar_evento(self, evento):
        if evento.type == pg.KEYDOWN and self.tempo >= 0.8:
            if evento.key in (pg.K_ESCAPE, pg.K_SPACE, pg.K_RETURN, pg.K_KP_ENTER):
                # ENTER só encerra quando já chegou na cena final do céu; ESC/Espaço pula a qualquer hora
                if evento.key in (pg.K_ESCAPE, pg.K_SPACE) or self.tempo >= len(self.cenas) * self.DURACAO_CENA - 1.0:
                    self.terminou = True
                    return True
        return False

    def update(self, dt):
        if self.terminou or not self.tem_cenas:
            return
        self.tempo += dt
        if self.tempo >= self.duracao_total + 1.5:
            self.terminou = True

    def _desenhar_cena(self, destino, surf, progresso, indice, alpha=255):
        """Aplica um leve zoom/pan cinematográfico (nas cenas 4-6 a câmera sobe em direção ao céu)."""
        dw, dh = destino.get_size()
        sw, sh = surf.get_size()
        # leve zoom de 1.00 -> 1.08 para dar vida à cena
        zoom = 1.0 + 0.08 * max(0.0, min(1.0, progresso))
        crop_w = int(sw / zoom)
        crop_h = int(sh / zoom)
        cx = (sw - crop_w) // 2
        if indice >= 3:
            # câmera sobe suavemente (de baixo para cima) nas cenas do manguezal até o céu azul
            cy = int((sh - crop_h) * (1.0 - max(0.0, min(1.0, progresso))))
        else:
            cy = (sh - crop_h) // 2
        sub = surf.subsurface((cx, cy, crop_w, crop_h))
        escalada = pg.transform.smoothscale(sub, (dw, dh))
        if alpha < 255:
            escalada.set_alpha(alpha)
        destino.blit(escalada, (0, 0))

    def draw(self, janela):
        janela.fill((0, 0, 0))
        if not self.tem_cenas:
            return

        jw, jh = janela.get_size()
        esc = min(jw / 960, jh / 540)
        w, h = max(1, round(960 * esc)), max(1, round(540 * esc))
        ox, oy = (jw - w) // 2, (jh - h) // 2
        quadro = pg.Surface((w, h))

        n = len(self.cenas)
        tempo_cenas = n * self.DURACAO_CENA
        t_clamped = min(self.tempo, tempo_cenas - 0.001)
        idx = min(n - 1, int(t_clamped // self.DURACAO_CENA))
        t_local = t_clamped - idx * self.DURACAO_CENA
        prog = t_local / self.DURACAO_CENA

        self._desenhar_cena(quadro, self.cenas[idx], prog, idx, 255)

        # crossfade suave para a próxima cena no final de cada cena
        if idx < n - 1 and t_local > self.DURACAO_CENA - self.DURACAO_TRANSICAO:
            f = (t_local - (self.DURACAO_CENA - self.DURACAO_TRANSICAO)) / self.DURACAO_TRANSICAO
            alpha = max(0, min(255, round(255 * f)))
            self._desenhar_cena(quadro, self.cenas[idx + 1], f * 0.15, idx + 1, alpha)

        # fade-in inicial do preto (1.0s)
        if self.tempo < 1.0:
            veu = pg.Surface((w, h))
            veu.fill((0, 0, 0))
            veu.set_alpha(round(255 * (1.0 - self.tempo)))
            quadro.blit(veu, (0, 0))

        janela.blit(quadro, (ox, oy))

        # no céu azul final, exibe apenas o nome/logo do jogo + dica para voltar ao menu
        inicio_fim = tempo_cenas - 0.8
        if self.tempo >= inicio_fim:
            a_fim = max(0, min(255, round(255 * (self.tempo - inicio_fim) / 1.4)))
            if self.logo is not None:
                lw = round(w * 0.52)
                lh = round(self.logo.get_height() * lw / self.logo.get_width())
                logo_esc = pg.transform.smoothscale(self.logo, (lw, lh))
                logo_esc.set_alpha(a_fim)
                janela.blit(logo_esc, (ox + (w - lw) // 2, oy + int(h * 0.36)))
            else:
                titulo = self.fonte_fim.render("VETOR ZERO", True, (255, 255, 255))
                sombra = self.fonte_fim.render("VETOR ZERO", True, (15, 35, 60))
                titulo.set_alpha(a_fim)
                sombra.set_alpha(a_fim)
                tx = ox + (w - titulo.get_width()) // 2
                ty = oy + int(h * 0.42)
                janela.blit(sombra, (tx + 2, ty + 2))
                janela.blit(titulo, (tx, ty))

            dica = self.fonte_aviso.render("Pressione ENTER ou ESC para voltar ao menu", True, (240, 248, 255))
            caixa_d = pg.Surface((dica.get_width() + 20, dica.get_height() + 10), pg.SRCALPHA)
            caixa_d.fill((10, 20, 35, round(155 * (a_fim / 255))))
            dica.set_alpha(a_fim)
            caixa_d.blit(dica, (10, 5))
            janela.blit(caixa_d, (ox + (w - caixa_d.get_width()) // 2, oy + int(h * 0.68)))
        elif self.tempo >= 1.2:
            texto = self.fonte_aviso.render("Pular [ESC / Espaço]", True, (230, 240, 250))
            margem = 14
            caixa = pg.Surface((texto.get_width() + 14, texto.get_height() + 8), pg.SRCALPHA)
            caixa.fill((0, 0, 0, 130))
            caixa.blit(texto, (7, 4))
            janela.blit(caixa, (ox + w - caixa.get_width() - margem,
                                oy + h - caixa.get_height() - margem))
