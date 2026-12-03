# rasterizador scanline FillPoly com Z-buffer e sombreamentos Constante, Gouraud e Phong

import math
import numpy as np
import pygame
from alvyray import LONGE, PERTO
from config import HEIGHT, WIDTH
from cores import FUNDO_TRANSPARENTE
from sombreamento import *
from vec3d import Vec3d, prod_escalar

cor_buf = np.full((HEIGHT, WIDTH, 3), FUNDO_TRANSPARENTE, dtype=np.uint8)   # buffer de cor
z_buf = np.full((HEIGHT, WIDTH), np.inf, dtype=np.float32)                  # z-buffer

# retângulo sujo [x0, y0, x1, y1]: região desenhada no frame atual (ajuda a limpar a tela inteira)
_dirty = [0, 0, WIDTH - 1, HEIGHT - 1]

# modifica o retângulo para incluir área nova
def marcar_dirty(x0, y0, x1, y1):
    _dirty[:] = min(_dirty[0], x0), min(_dirty[1], y0), max(_dirty[2], x1), max(_dirty[3], y1)

# limpa apenas a região suja do frame anterior
def limpar():
    x0, y0, x1, y1 = _dirty # verifica se o retângulo é válido
    if x0 <= x1 and y0 <= y1:
        cor_buf[y0 : y1 + 1, x0 : x1 + 1] = FUNDO_TRANSPARENTE
        z_buf[y0 : y1 + 1, x0 : x1 + 1] = np.inf
    _dirty[:] = WIDTH, HEIGHT, -1, -1

# transfere somente a área desenhada do buffer para a tela do Pygame
def blitar_buffer(screen):
    x0, y0, x1, y1 = _dirty
    if x0 > x1 or y0 > y1:
        return
    superficie = pygame.surfarray.make_surface(cor_buf[y0 : y1 + 1, x0 : x1 + 1].swapaxes(0, 1))
    superficie.set_colorkey(FUNDO_TRANSPARENTE)
    screen.blit(superficie, (x0, y0))

def _evitar_colorkey(rgb): # troca (255, 0, 255) por (255, 0, 254), p pixel não sumir no colorkey
    rgb[(rgb[:, 0] == 255) & (rgb[:, 1] == 0) & (rgb[:, 2] == 255), 2] = 254
    return rgb

# tratamento das cores R G B
def _para_rgb(val):
    return _evitar_colorkey(np.clip(np.rint(val), 0, 255).astype(np.uint8))

# escreve pixels pré-computados no Z-buffer e buffer de cor compartilhados
def escrever_pixels_zbuffer(ys, xs, zs, rgb, bbox):
    marcar_dirty(*bbox) # marca área usada
    m = zs < z_buf[ys, xs]
    z_buf[ys[m], xs[m]] = zs[m]
    cor_buf[ys[m], xs[m]] = rgb[m]

def spans_arestas_triangulo(pontos, attrs_por_vertice=None): # inicio e fim de cada linha, junto com valores que carregam (z e extras)
    """
    Calcula, scanline a scanline, os cruzamentos de um triângulo.
    Retorna spans (y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, attrs_esq, attrs_dir),
    com attrs = None quando não há atributos por vértice.
    """
    y_min = max(min(p[1] for p in pontos), 0)
    y_max = min(max(p[1] for p in pontos), HEIGHT - 1)
    if y_min > y_max:
        return []

    # Cada aresta: (y_ini, y_fim, y_a, [x, z, attrs...], [incrementos por linha])
    arestas = []
    for i in range(3):
        pa, pb = pontos[i], pontos[(i + 1) % 3] # cantos da aresta (AB, BC, CA)
        aa = attrs_por_vertice[i] if attrs_por_vertice else ()
        ab = attrs_por_vertice[(i + 1) % 3] if attrs_por_vertice else ()
        if pa[1] > pb[1]: # garante pa como o canto de cima (com y menor)
            pa, pb, aa, ab = pb, pa, ab, aa
        if pa[1] == pb[1]:
            continue  # aresta horizontal nunca cruza uma scanline
        yi0, yi1 = max(pa[1], y_min), min(pb[1], y_max + 1) # não conta linha da base (evitar de contar 2 vezes)
        if yi0 >= yi1:
            continue
        inv_dy = 1.0 / (pb[1] - pa[1])
        ini = (pa[0], pa[2], *aa)
        fim = (pb[0], pb[2], *ab)
        arestas.append((yi0, yi1, pa[1], ini, [(f - v) * inv_dy for v, f in zip(ini, fim)]))

    if len(arestas) < 2:
        return []

    spans = []
    for y in range(y_min, y_max + 1):
        cruz = [] # onde o triângulo encosta na linha
        for y0, y1, ya, ini, inc in arestas:
            if y0 <= y < y1: # onde a aresta passa por essa linha
                dy = y - ya  # quantas linhas do topo até ela
                cruz.append([v + dy * t for v, t in zip(ini, inc)]) # valor atual = valor do topo + descidas × incremento
                if len(cruz) == 2: # triângulo tem no max 2 cruzamentos por linha
                    break
        if len(cruz) < 2:
            continue
        esq, dir_ = sorted(cruz, key=lambda c: c[0]) # ordena, esq = menor, dir = maior
        x_ini = max(math.ceil(esq[0]), 0)            # primeiro pixel inteiro dentro
        x_fim = min(math.floor(dir_[0]), WIDTH - 1)  # ultimo pixel inteiro dentro
        if x_ini <= x_fim:
            a_esq = tuple(esq[2:]) if attrs_por_vertice else None
            a_dir = tuple(dir_[2:]) if attrs_por_vertice else None
            spans.append((y, x_ini, x_fim, esq[0], dir_[0], esq[1], dir_[1], a_esq, a_dir))
    return spans

def avaliar_phong_vetorial(Px, Py, Pz, Nx, Ny, Nz, luz, S, ka, kd, ks, n_exp, ila, il):
    """
    Iluminação RGB (ambiente + difusa + especular) por pixel, em lote.
    ka, kd, ks podem ser (3,) ou (N, 3); n_exp pode ser escalar ou (N,).
    """
    Lx, Ly, Lz = luz.x - Px, luz.y - Py, luz.z - Pz
    inv_l = 1.0 / np.maximum(np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz), 1e-8)
    Lx, Ly, Lz = Lx * inv_l, Ly * inv_l, Lz * inv_l

    nl = Nx * Lx + Ny * Ly + Nz * Lz
    pos = nl > 0.0
    dif = np.where(pos, nl, 0.0) # trata números negativos para 0
    rs = (2.0 * nl * Nx - Lx) * S.x + (2.0 * nl * Ny - Ly) * S.y + (2.0 * nl * Nz - Lz) * S.z
    esp = np.where(pos, np.maximum(0.0, rs), 0.0) ** np.asarray(n_exp)

    ka, kd, ks = np.asarray(ka), np.asarray(kd), np.asarray(ks)
    ila, il = np.asarray(ila), np.asarray(il)
    return _para_rgb(ila * ka + il * (kd * dif[:, None] + ks * esp[:, None]))

def _rasterizar_lote(itens, attrs_de): # processa lote inteiro de forma vetorizada
    """
    Parte comum aos três modos: gera os spans de todos os triângulos do lote,
    expande em pixels, resolve o Z-buffer e interpola os atributos.
    Retorna (ys, xs, A, item_id) dos pixels vencedores, ou None.
    A tem um atributo interpolado por coluna (ou zero colunas).
    """
    # a0 = atributos extras
    # ta = qto cada atributo extra muda por pixel
    ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, a0_l, ta_l, id_l = ([] for _ in range(9)) # "colunas"
    for idx, item in enumerate(itens):
        # p cada triangulo, calcula os spans
        for y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, a_esq, a_dir in spans_arestas_triangulo(
            item[0],       # 3 cantos do triângulo já em pixel
            attrs_de(item) # atributos (p gouraud e phong)
        ):
            inv_dx = 1.0 / (x_dir - x_esq) if x_dir != x_esq else 0.0 # se span tem largura 0, usa zero para não dar erro na div
            ys_l.append(y) # linha que está o span
            x0_l.append(x_ini) # primeiro pixel inteiro
            cnt_l.append(x_fim - x_ini + 1) # quanto pixels tem
            xesq_l.append(x_esq) # x da ponta esquerda
            zesq_l.append(z_esq) # z da ponta esquerda
            tz_l.append((z_dir - z_esq) * inv_dx) # qto z muda a cada pixel
            a0_l.append(a_esq or ()) # extras na ponta esquerda
            # qto cada extra muda a cada pixel
            ta_l.append(tuple((d - e) * inv_dx for e, d in zip(a_esq, a_dir)) if a_esq else ())
            id_l.append(idx) # de qual triângulo

    if not cnt_l: # caso tenha nenhum span visível, não tem o que fazer
        return None

    counts = np.array(cnt_l, dtype=np.int32)
    span = np.repeat(np.arange(len(cnt_l)), counts)  # span de cada pixel
    offsets = np.cumsum(counts) - counts
    xs = np.arange(int(counts.sum()), dtype=np.int32) - offsets[span] + np.array(x0_l, dtype=np.int32)[span]
    ys = np.array(ys_l, dtype=np.int32)[span]
    marcar_dirty(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))

    dx = xs.astype(np.float32) - np.array(xesq_l, dtype=np.float32)[span]
    zs = np.array(zesq_l, dtype=np.float32)[span] + dx * np.array(tz_l, dtype=np.float32)[span]

    # descarta o que já está atrás; minimum.at resolve pixels disputados no mesmo lote (zbuffer)
    m = zs < z_buf[ys, xs]
    ys, xs, dx, zs, span = ys[m], xs[m], dx[m], zs[m], span[m]
    np.minimum.at(z_buf, (ys, xs), zs)
    win = zs == z_buf[ys, xs]
    if not win.any():
        return None
    ys, xs, dx, span = ys[win], xs[win], dx[win], span[win]

    A0 = np.array(a0_l, dtype=np.float32).reshape(len(cnt_l), -1)
    TA = np.array(ta_l, dtype=np.float32).reshape(len(cnt_l), -1)
    A = A0[span] + dx[:, None] * TA[span]
    return ys, xs, A, np.array(id_l, dtype=np.int32)[span]

# itens: (pontos, cor)
def _rasterizar_lote_constante(itens):
    res = _rasterizar_lote(itens, lambda it: None)
    if res is not None:
        ys, xs, _, ids = res
        cor_buf[ys, xs] = np.array([it[1] for it in itens], dtype=np.uint8)[ids]

# itens: (pontos, (cor0, cor1, cor2)) - interpola a cor dos vértices
def _rasterizar_lote_gouraud(itens):
    res = _rasterizar_lote(itens, lambda it: [tuple(map(float, c)) for c in it[1]])
    if res is not None:
        ys, xs, A, _ = res
        cor_buf[ys, xs] = _para_rgb(A)

# itens: (pontos, posições no mundo, normais, (ka, kd, ks, n)) - ilumina por pixel
def _rasterizar_lote_phong(itens, luz, S, ila, il):
    res = _rasterizar_lote(
        itens,
        lambda it: [(m[0], m[1], m[2], nv.x, nv.y, nv.z) for m, nv in zip(it[1], it[2])],
    )
    if res is None:
        return
    ys, xs, A, ids = res
    Px, Py, Pz, Nx, Ny, Nz = A.T
    inv_n = 1.0 / np.maximum(np.sqrt(Nx * Nx + Ny * Ny + Nz * Nz), 1e-8) # renormaliza

    mats = [it[3] for it in itens]
    if all(m == mats[0] for m in mats):
        ka, kd, ks, n = mats[0]
    else:
        ka, kd, ks, n = (np.array([m[k] for m in mats], dtype=np.float32)[ids] for k in range(4))
    cor_buf[ys, xs] = avaliar_phong_vetorial(
        Px, Py, Pz, Nx * inv_n, Ny * inv_n, Nz * inv_n, luz, S, ka, kd, ks, n, ila, il
    )

def _rasterizar(modo, itens, luz_pos, S_olho, ila, il):
    if modo == "constante":
        _rasterizar_lote_constante(itens)
    elif modo == "gouraud":
        _rasterizar_lote_gouraud(itens)
    elif modo == "phong":
        _rasterizar_lote_phong(itens, luz_pos, S_olho, ila, il)

# agrupa triângulos de vários objetos em uma única passada de Z-buffer
class LoteRaster:
    def __init__(self, modo):
        self.modo = modo
        self.itens = []

    def finalizar(self, luz_pos, S_olho, ila, il):
        if self.itens:
            _rasterizar(self.modo, self.itens, luz_pos, S_olho, ila, il)
            self.itens.clear()

def desenhar_objeto_3d(
    visao, verts_mundo, triangulos, material, modo, luz_pos, S_olho, ila, il,
    arestas_out=None, lote=None,
):
    """
    Pipeline completo para uma malha 3D:
    1) Projeção ortográfica Alvy Ray Smith (SRU -> SRT)
    2) Recorte trivial no volume canônico
    3) Ocultação de faces traseiras (N . S <= 0)
    4) Sombreamento Constante, Gouraud ou Phong com FillPoly + Z-buffer
    """
    pts = visao.projetar_lista(verts_mundo)
    verts_vec = [Vec3d(v[0], v[1], v[2]) for v in verts_mundo]

    # etapas 2 e 3: guarda só os triângulos dentro do volume e de frente para o olho.
    visiveis = []
    for idx, (a, b, c) in enumerate(triangulos):
        cod_and = pts[a][3] & pts[b][3] & pts[c][3]
        cod_or = pts[a][3] | pts[b][3] | pts[c][3]
        if cod_and != 0 or (cod_or & (PERTO | LONGE)):
            continue
        if prod_escalar(normal_face(verts_vec[a], verts_vec[b], verts_vec[c]), S_olho) <= 0.0:
            continue
        p_tri = [tuple(pts[v][:3]) for v in (a, b, c)]
        visiveis.append((idx, (a, b, c), p_tri))
        if arestas_out is not None:
            arestas_out.append([(p[0], p[1]) for p in p_tri])

    if not visiveis:
        return

    # etapa 4: monta os itens do modo de sombreamento.
    mat = (material.ka, material.kd, material.ks, material.n)
    if material.emissivo:
        modo = "constante"
        cor_em = para_255(material.cor_emissiva)
        itens = [(p_tri, cor_em) for _, _, p_tri in visiveis]
        lote = None  # emissivos (sol/lua) sempre são desenhados na hora
    elif modo == "constante":
        cores = cores_constante(verts_vec, triangulos, luz_pos, S_olho, *mat, ila, il)
        itens = [(p_tri, cores[idx]) for idx, _, p_tri in visiveis]
    elif modo == "gouraud":
        normais = normal_vertice(verts_vec, triangulos)
        cores = cores_gouraud(verts_vec, triangulos, normais, luz_pos, S_olho, *mat, ila, il)
        itens = [(p_tri, cores[idx]) for idx, _, p_tri in visiveis]
    else:
        normais = normal_vertice(verts_vec, triangulos)
        itens = [
            (p_tri, tuple(verts_mundo[v] for v in tri), tuple(normais[v] for v in tri), mat)
            for _, tri, p_tri in visiveis
        ]

    if lote is not None:
        lote.itens.extend(itens)
    else:
        _rasterizar(modo, itens, luz_pos, S_olho, ila, il)
