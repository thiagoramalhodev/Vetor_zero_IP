import os

import pygame as pg

from settings import COR_FUNDO, COR_CHAO, COR_PLATAFORMA

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "tema_datacenter")

# ---- ajustes (mexa aqui) ------------------------------------------------
MS_QUADRO = 140        # duracao de cada quadro do fundo animado (ms)
N_QUADROS = 8          # quadros por animacao (igual ao gerar_tema.py)
LARG_FUNDO, ALT_FUNDO = 192, 270
# -------------------------------------------------------------------------

CY, CYD, CYK = (80, 220, 240), (44, 122, 150), (24, 58, 70)
RED, REDM, REDD = (255, 44, 52), (150, 22, 36), (92, 14, 28)
CHAVE = (255, 0, 255)  # cor transparente das camadas em cache

_pronto = False
_fallback = False
_fundos = {}
_painel = None
_topo = None
_plat = {}
_cache_salas = {}
_cache_plat = {}
_tempo_fixo = None     # usado so para gerar imagens de teste


def _agora():
    return _tempo_fixo if _tempo_fixo is not None else pg.time.get_ticks()


def _carregar():
    """Carrega as imagens na primeira vez que for preciso (depois do set_mode)."""
    global _pronto, _fallback, _painel, _topo
    if _pronto:
        return
    _pronto = True
    if not os.path.isdir(PASTA):
        _fallback = True
        print("[tema] pasta", PASTA, "nao encontrada: usando cores simples.")
        return
    _painel = pg.image.load(os.path.join(PASTA, "painel.png")).convert()
    _topo = pg.image.load(os.path.join(PASTA, "topo_piso.png")).convert()
    for nome in ("meio", "esq", "dir"):
        _plat[nome] = pg.image.load(os.path.join(PASTA, f"plat_{nome}.png")).convert_alpha()
    for nome in ("a1", "a2", "b", "c"):
        folha = pg.image.load(os.path.join(PASTA, f"fundo_{nome}.png")).convert()
        _fundos[nome] = [folha.subsurface((i * LARG_FUNDO, 0, LARG_FUNDO, ALT_FUNDO))
                         for i in range(N_QUADROS)]


# =========================================================================
# FUNDO ANIMADO
# =========================================================================
def _variante(i, j, sal):
    h = (i * 73856093) ^ (j * 19349663) ^ (sal * 83492791)
    r = (h & 0xFFFF) % 16
    if r < 2:
        return "b"            # o olho de Vetor Zero (raro)
    if r < 3:
        return "c"            # o jardim impossivel (mais raro ainda)
    return "a1" if r % 2 else "a2"


def desenhar_fundo(tela, sala):
    _carregar()
    if _fallback:
        tela.fill(COR_FUNDO)
        return
    quadro = (_agora() // MS_QUADRO) % N_QUADROS
    sal = sala.largura * 31 + sala.altura * 17
    for ty in range(0, sala.altura, ALT_FUNDO):
        for tx in range(0, sala.largura, LARG_FUNDO):
            i, j = tx // LARG_FUNDO, ty // ALT_FUNDO
            frames = _fundos[_variante(i, j, sal)]
            tela.blit(frames[(quadro + i * 3 + j) % N_QUADROS], (tx, ty))


# =========================================================================
# SOLIDOS (chao, teto, paredes, blocos)
# =========================================================================
def _tipo(r):
    if r.height <= 24 and r.width >= 3 * r.height:
        return "laje"
    if r.width <= 20 and r.height >= 2 * r.width:
        return "parede"
    if 12 <= r.height <= 90 and 18 <= r.width <= 220:
        return "rack"
    return "bloco"


def _faixas(flags, inicio):
    """Converte uma lista de True/False em trechos (a, b) contiguos."""
    runs, a = [], None
    for k, ok in enumerate(flags + [False]):
        if ok and a is None:
            a = k
        elif not ok and a is not None:
            runs.append((inicio + a, inicio + k))
            a = None
    return runs


def _expostos(r, solidos):
    """Quais trechos de cada lado do retangulo nao encostam em outro solido."""
    def livre(x, y):
        return not any(o is not r and o.collidepoint(x, y) for o in solidos)

    return {
        "topo": _faixas([livre(x, r.top - 1) for x in range(r.left, r.right)], r.left),
        "base": _faixas([livre(x, r.bottom) for x in range(r.left, r.right)], r.left),
        "esq": _faixas([livre(r.left - 1, y) for y in range(r.top, r.bottom)], r.top),
        "dir": _faixas([livre(r.right, y) for y in range(r.top, r.bottom)], r.top),
    }


def _preencher(surf, r, tile, tam):
    surf.set_clip(r)
    x0, y0 = r.left - r.left % tam, r.top - r.top % tam
    for y in range(y0, r.bottom, tam):
        for x in range(x0, r.right, tam):
            surf.blit(tile, (x, y))
    surf.set_clip(None)


def _pintar(surf, r, tipo, exp, anim):
    leds, pulsos, faixas = anim

    # ---- corpo
    if tipo == "rack":
        surf.fill((14, 22, 34), r)
        pg.draw.rect(surf, (36, 54, 72), r, 1)
        for yy in range(r.top + 3, r.bottom - 3, 4):
            surf.fill((9, 14, 22), (r.left + 2, yy + 2, r.width - 4, 1))
            for xx in range(r.left + 4, r.right - 4, 6):
                surf.fill((20, 30, 44), (xx, yy, 2, 1))
                k = (xx * 7 + yy * 13) % 20
                if k < 6:
                    leds.append((xx, yy, "b", k, 2 + k % 3))
                elif k < 9:
                    leds.append((xx, yy, "d", 0, 0))
                elif k == 9:
                    leds.append((xx, yy, "r", 0, 0))
    else:
        _preencher(surf, r, _painel, 64)

    # ---- topo exposto: a superficie em que se anda
    for a, b in exp["topo"]:
        if b - a < 2:
            continue
        if tipo in ("laje", "bloco"):
            surf.set_clip(pg.Rect(a, r.top, b - a, min(6, r.height)))
            x0 = a - a % 32
            for x in range(x0, b, 32):
                surf.blit(_topo, (x, r.top))
            surf.set_clip(None)
        else:
            surf.fill((150, 186, 206), (a, r.top, b - a, 1))
            surf.fill((96, 130, 152), (a, r.top + 1, b - a, 1))

    # ---- base exposta: sombra + faixa de luz de servico
    for a, b in exp["base"]:
        if b - a < 2 or r.height < 6:
            continue
        surf.fill((8, 12, 20), (a, r.bottom - 2, b - a, 2))
        if tipo in ("laje", "parede", "bloco") and r.height >= 8 and b - a >= 8:
            for x in range(a, b):
                if (x // 4) % 2 == 0:
                    surf.set_at((x, r.bottom - 4), CYK)
            if b - a >= 40:
                faixas.append((a, b, r.bottom - 4))

    # ---- laterais expostas
    for a, b in exp["esq"]:
        surf.fill((74, 104, 126) if tipo != "rack" else (36, 54, 72), (r.left, a, 1, b - a))
    for a, b in exp["dir"]:
        surf.fill((12, 18, 28), (r.right - 1, a, 1, b - a))
        if tipo == "parede" and b - a >= 24 and r.width >= 12:
            # calha de dados na face voltada para dentro da sala
            x = r.right - 6
            surf.fill((12, 18, 28), (x, a + 2, 4, b - a - 4))
            for y in range(a + 2, b - 2, 4):
                surf.fill((26, 40, 56), (x, y, 4, 1))
            surf.fill(CYK, (x + 1, a + 2, 1, b - a - 4))
            pulsos.append((x + 1, a + 2, b - 2))
    for a, b in exp["esq"]:
        if tipo == "parede" and b - a >= 24 and r.width >= 12:
            x = r.left + 2
            surf.fill((12, 18, 28), (x, a + 2, 4, b - a - 4))
            for y in range(a + 2, b - 2, 4):
                surf.fill((26, 40, 56), (x, y, 4, 1))
            surf.fill(CYK, (x + 2, a + 2, 1, b - a - 4))
            pulsos.append((x + 2, a + 2, b - 2))


def _camada(sala):
    chave = id(sala)
    if chave in _cache_salas:
        return _cache_salas[chave]
    surf = pg.Surface((sala.largura, sala.altura)).convert()
    surf.fill(CHAVE)
    anim = ([], [], [])
    solidos = list(sala.solidos)
    for r in solidos:
        _pintar(surf, r, _tipo(r), _expostos(r, solidos), anim)
    surf.set_colorkey(CHAVE)
    _cache_salas[chave] = (surf, anim)
    return _cache_salas[chave]


def desenhar_solidos(tela, sala):
    _carregar()
    if _fallback:
        for s in sala.solidos:
            pg.draw.rect(tela, COR_CHAO, s)
        return
    surf, (leds, pulsos, faixas) = _camada(sala)
    tela.blit(surf, (0, 0))
    t = _agora()
    for (x, y, tipo, fase, dur) in leds:       # LEDs dos racks
        if tipo == "b":
            k = (t // 130 + fase) % 8
            c = CY if k == 0 else (CYD if k < dur else CYK)
        elif tipo == "d":
            c = CYK
        else:
            c = REDM if (t // 400 + x) % 7 else RED
        tela.fill(c, (x, y, 2, 1))
    for (x, y0, y1) in pulsos:                 # pulsos de dados nas calhas
        for n in range((y1 - y0) // 40 + 1):
            y = y1 - 1 - ((t // 22 + n * 40 + x * 5) % max(1, (y1 - y0)))
            if y0 <= y < y1:
                tela.fill(CY, (x, y, 1, 3))
                if y + 3 < y1:
                    tela.fill(CYD, (x, y + 3, 1, 2))
    for (a, b, y) in faixas:                   # luz que corre pelas faixas de servico
        comp = b - a
        p = a + (t // 18 + a * 3) % (comp + 30) - 15
        for x in range(p, p + 10):
            if a <= x < b:
                tela.set_at((x, y), CY if x > p + 5 else CYD)


# =========================================================================
# PLATAFORMAS (atravessaveis)
# =========================================================================
def _montar_plat(w, h):
    surf = pg.Surface((w, h), pg.SRCALPHA)
    if w < 16:
        surf.blit(_plat["meio"], (0, 0), (0, 0, w, h))
        return surf
    surf.blit(_plat["esq"], (0, 0))
    x = 8
    while x < w - 8:
        surf.blit(_plat["meio"], (x, 0), (0, 0, min(16, w - 8 - x), 8))
        x += 16
    surf.blit(_plat["dir"], (w - 8, 0))
    return surf


def desenhar_plataforma(tela, r):
    _carregar()
    if _fallback:
        pg.draw.rect(tela, COR_PLATAFORMA, r)
        return
    chave = (r.width, r.height)
    if chave not in _cache_plat:
        _cache_plat[chave] = _montar_plat(r.width, r.height)
    tela.blit(_cache_plat[chave], r.topleft)
    t = _agora()
    for i, x in enumerate(range(r.x + 7, r.right - 8, 16)):   # luzes de baixo piscando
        ligado = ((t // 320 + i + r.x) % 4) != 0
        tela.fill(CY if ligado else CYK, (x, r.y + 6, 2, 1))


# =========================================================================
# EXTRAS para as salas que desenham coisas proprias
# =========================================================================
def desenhar_bloco(tela, r):
    """Um bloco/balcao avulso com o visual de rack (usado no Mercador)."""
    _carregar()
    if _fallback:
        pg.draw.rect(tela, COR_CHAO, r)
        return
    s = pg.Surface(r.size).convert()
    s.fill(CHAVE)
    s.set_colorkey(CHAVE)
    local = pg.Rect(0, 0, r.width, r.height)
    _pintar(s, local, "rack", {"topo": [(0, r.width)], "base": [], "esq": [], "dir": []},
            ([], [], []))
    tela.blit(s, r.topleft)


def desenhar_painel(tela, r):
    """Preenche um retangulo com o painel metalico da parede (ex.: o 'bolsao' do Recanto)."""
    _carregar()
    if _fallback:
        pg.draw.rect(tela, COR_CHAO, r)
        return
    _preencher(tela, r, _painel, 64)
