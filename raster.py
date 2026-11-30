"""Rasterizador scanline FillPoly com Z-buffer e sombreamentos Constante, Gouraud e Phong."""

import math

import numpy as np
import pygame

from alvyray import LONGE, PERTO
from config import HEIGHT, WIDTH
from cores import FUNDO_TRANSPARENTE
from sombreamento import (
    cores_constante,
    cores_gouraud,
    normal_face,
    normal_vertice,
    para_255,
)
from vec3d import Vec3d, prod_escalar

cor_buf = np.full((HEIGHT, WIDTH, 3), FUNDO_TRANSPARENTE, dtype=np.uint8)
z_buf = np.full((HEIGHT, WIDTH), np.inf, dtype=np.float32)

_dirty = [0, 0, WIDTH - 1, HEIGHT - 1]


def marcar_dirty(x0, y0, x1, y1):
    if x0 < _dirty[0]:
        _dirty[0] = x0
    if y0 < _dirty[1]:
        _dirty[1] = y0
    if x1 > _dirty[2]:
        _dirty[2] = x1
    if y1 > _dirty[3]:
        _dirty[3] = y1


def limpar():
    """Limpa apenas a região suja do frame anterior para manter 60 FPS."""
    x0, y0, x1, y1 = _dirty
    if x0 <= x1 and y0 <= y1:
        cor_buf[y0 : y1 + 1, x0 : x1 + 1] = FUNDO_TRANSPARENTE
        z_buf[y0 : y1 + 1, x0 : x1 + 1] = np.inf
    _dirty[0], _dirty[1], _dirty[2], _dirty[3] = WIDTH, HEIGHT, -1, -1


def blitar_buffer(screen):
    """Transfere somente a área desenhada do buffer para a tela do Pygame."""
    x0, y0, x1, y1 = _dirty
    if x0 > x1 or y0 > y1:
        return
    regiao = cor_buf[y0 : y1 + 1, x0 : x1 + 1].swapaxes(0, 1)
    superficie = pygame.surfarray.make_surface(regiao)
    superficie.set_colorkey(FUNDO_TRANSPARENTE)
    screen.blit(superficie, (x0, y0))


def _evitar_colorkey(rgb):
    colisao = (rgb[:, 0] == 255) & (rgb[:, 1] == 0) & (rgb[:, 2] == 255)
    if colisao.any():
        rgb[colisao, 2] = 254
    return rgb


def escrever_pixels_zbuffer(ys, xs, zs, rgb, bbox):
    """Escreve pixels pré-computados no Z-buffer e buffer de cor compartilhados."""
    marcar_dirty(*bbox)
    zb = z_buf[ys, xs]
    m = zs < zb
    if not m.any():
        return
    if m.all():
        z_buf[ys, xs] = zs
        cor_buf[ys, xs] = rgb
    else:
        ys_m, xs_m = ys[m], xs[m]
        z_buf[ys_m, xs_m] = zs[m]
        cor_buf[ys_m, xs_m] = rgb[m]


def spans_arestas_triangulo(pontos, attrs_por_vertice=None):
    """
    Calcula cruzamentos scanline a scanline para um triângulo.
    Trata explicitamente 0, 3 ou 6 atributos por vértice sem generator overhead.
    """
    p0, p1, p2 = pontos
    y_min = p0[1]
    if p1[1] < y_min:
        y_min = p1[1]
    if p2[1] < y_min:
        y_min = p2[1]
    if y_min < 0:
        y_min = 0

    y_max = p0[1]
    if p1[1] > y_max:
        y_max = p1[1]
    if p2[1] > y_max:
        y_max = p2[1]
    if y_max > HEIGHT - 1:
        y_max = HEIGHT - 1

    if y_min > y_max:
        return []

    n_attr = 0 if attrs_por_vertice is None else len(attrs_por_vertice[0])
    arestas = []
    for i in range(3):
        i2 = 0 if i == 2 else i + 1
        pa, pb = pontos[i], pontos[i2]
        if attrs_por_vertice is not None:
            aa, ab = attrs_por_vertice[i], attrs_por_vertice[i2]
        else:
            aa = ab = None

        if pa[1] > pb[1]:
            pa, pb = pb, pa
            aa, ab = ab, aa

        if pa[1] == pb[1]:
            continue

        yi0 = pa[1] if pa[1] > y_min else y_min
        yi1 = pb[1] if pb[1] < y_max + 1 else y_max + 1
        if yi0 >= yi1:
            continue

        inv_dy = 1.0 / (pb[1] - pa[1])
        tx = (pb[0] - pa[0]) * inv_dy
        tz = (pb[2] - pa[2]) * inv_dy

        if n_attr == 0:
            arestas.append((yi0, yi1, pa[1], pa[0], tx, pa[2], tz))
        elif n_attr == 3:
            arestas.append((
                yi0, yi1, pa[1], pa[0], tx, pa[2], tz,
                aa[0], (ab[0] - aa[0]) * inv_dy,
                aa[1], (ab[1] - aa[1]) * inv_dy,
                aa[2], (ab[2] - aa[2]) * inv_dy,
            ))
        else:
            arestas.append((
                yi0, yi1, pa[1], pa[0], tx, pa[2], tz,
                aa[0], (ab[0] - aa[0]) * inv_dy,
                aa[1], (ab[1] - aa[1]) * inv_dy,
                aa[2], (ab[2] - aa[2]) * inv_dy,
                aa[3], (ab[3] - aa[3]) * inv_dy,
                aa[4], (ab[4] - aa[4]) * inv_dy,
                aa[5], (ab[5] - aa[5]) * inv_dy,
            ))

    if len(arestas) < 2:
        return []

    spans = []
    ceil = math.ceil
    floor = math.floor

    if n_attr == 0:
        for y in range(y_min, y_max + 1):
            c0 = c1 = None
            for e in arestas:
                if e[0] <= y < e[1]:
                    dy = y - e[2]
                    item = (e[3] + dy * e[4], e[5] + dy * e[6])
                    if c0 is None:
                        c0 = item
                    else:
                        c1 = item
                        break
            if c1 is None:
                continue
            if c0[0] > c1[0]:
                c0, c1 = c1, c0
            x_esq, z_esq = c0
            x_dir, z_dir = c1
            x_ini = ceil(x_esq)
            if x_ini < 0:
                x_ini = 0
            x_fim = floor(x_dir)
            if x_fim > WIDTH - 1:
                x_fim = WIDTH - 1
            if x_ini <= x_fim:
                spans.append((y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, None, None))
    elif n_attr == 3:
        for y in range(y_min, y_max + 1):
            c0 = c1 = None
            for e in arestas:
                if e[0] <= y < e[1]:
                    dy = y - e[2]
                    item = (
                        e[3] + dy * e[4],
                        e[5] + dy * e[6],
                        (e[7] + dy * e[8], e[9] + dy * e[10], e[11] + dy * e[12]),
                    )
                    if c0 is None:
                        c0 = item
                    else:
                        c1 = item
                        break
            if c1 is None:
                continue
            if c0[0] > c1[0]:
                c0, c1 = c1, c0
            x_esq, z_esq, a_esq = c0
            x_dir, z_dir, a_dir = c1
            x_ini = ceil(x_esq)
            if x_ini < 0:
                x_ini = 0
            x_fim = floor(x_dir)
            if x_fim > WIDTH - 1:
                x_fim = WIDTH - 1
            if x_ini <= x_fim:
                spans.append((y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, a_esq, a_dir))
    else:
        for y in range(y_min, y_max + 1):
            c0 = c1 = None
            for e in arestas:
                if e[0] <= y < e[1]:
                    dy = y - e[2]
                    item = (
                        e[3] + dy * e[4],
                        e[5] + dy * e[6],
                        (
                            e[7] + dy * e[8],
                            e[9] + dy * e[10],
                            e[11] + dy * e[12],
                            e[13] + dy * e[14],
                            e[15] + dy * e[16],
                            e[17] + dy * e[18],
                        ),
                    )
                    if c0 is None:
                        c0 = item
                    else:
                        c1 = item
                        break
            if c1 is None:
                continue
            if c0[0] > c1[0]:
                c0, c1 = c1, c0
            x_esq, z_esq, a_esq = c0
            x_dir, z_dir, a_dir = c1
            x_ini = ceil(x_esq)
            if x_ini < 0:
                x_ini = 0
            x_fim = floor(x_dir)
            if x_fim > WIDTH - 1:
                x_fim = WIDTH - 1
            if x_ini <= x_fim:
                spans.append((y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, a_esq, a_dir))

    return spans


def _expandir_spans_e_zbuffer(ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, bbox):
    """Expande spans em pixels, resolve Z-buffer atômico e retorna índices vencedores."""
    marcar_dirty(*bbox)
    counts = np.array(cnt_l, dtype=np.int32)
    ys = np.repeat(np.array(ys_l, dtype=np.int32), counts)
    offsets = np.cumsum(counts) - counts
    xs = (
        np.arange(int(counts.sum()), dtype=np.int32)
        - np.repeat(offsets, counts)
        + np.repeat(np.array(x0_l, dtype=np.int32), counts)
    )
    dx = xs.astype(np.float32) - np.repeat(np.array(xesq_l, dtype=np.float32), counts)
    zs = np.repeat(np.array(zesq_l, dtype=np.float32), counts) + dx * np.repeat(
        np.array(tz_l, dtype=np.float32), counts
    )

    m0 = zs < z_buf[ys, xs]
    if not m0.any():
        return None

    ys = ys[m0]
    xs = xs[m0]
    dx = dx[m0]
    zs = zs[m0]

    np.minimum.at(z_buf, (ys, xs), zs)
    win = zs == z_buf[ys, xs]
    if not win.any():
        return None

    mask = np.flatnonzero(m0)[win]
    return counts, ys[win], xs[win], dx[win], mask


def _rasterizar_lote_constante(tris_constante):
    """Rasterização em lote para triângulos de cor constante com Z-buffer."""
    ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, id_l = [], [], [], [], [], [], []
    tabela_cores = []
    xmin_o, ymin_o, xmax_o, ymax_o = WIDTH, HEIGHT, -1, -1

    for idx_cor, (pontos, cor) in enumerate(tris_constante):
        tabela_cores.append(cor)
        for y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, _, _ in spans_arestas_triangulo(pontos):
            if x_ini < xmin_o:
                xmin_o = x_ini
            if x_fim > xmax_o:
                xmax_o = x_fim
            if y < ymin_o:
                ymin_o = y
            if y > ymax_o:
                ymax_o = y
            inv_dx = 1.0 / (x_dir - x_esq) if x_dir != x_esq else 0.0
            ys_l.append(y)
            x0_l.append(x_ini)
            cnt_l.append(x_fim - x_ini + 1)
            xesq_l.append(x_esq)
            zesq_l.append(z_esq)
            tz_l.append((z_dir - z_esq) * inv_dx)
            id_l.append(idx_cor)

    if not cnt_l:
        return

    res = _expandir_spans_e_zbuffer(
        ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, (xmin_o, ymin_o, xmax_o, ymax_o)
    )
    if res is None:
        return
    counts, ys, xs, _, mask = res
    ids = np.repeat(np.array(id_l, dtype=np.int32), counts)[mask]
    cores_arr = np.array(tabela_cores, dtype=np.uint8)
    cor_buf[ys, xs] = cores_arr[ids]


def fillpoly(pontos, cor):
    """FillPoly scanline com interpolação incremental de Z e teste de Z-buffer."""
    _rasterizar_lote_constante([(pontos, cor)])


def _rasterizar_lote_gouraud(tris_gouraud):
    """Rasterização em lote para triângulos com interpolação linear de cor (Gouraud)."""
    ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l = [], [], [], [], [], []
    r0_l, g0_l, b0_l, tr_l, tg_l, tb_l = [], [], [], [], [], []
    xmin_o, ymin_o, xmax_o, ymax_o = WIDTH, HEIGHT, -1, -1

    for pontos, cores in tris_gouraud:
        attrs = [
            (float(cores[0][0]), float(cores[0][1]), float(cores[0][2])),
            (float(cores[1][0]), float(cores[1][1]), float(cores[1][2])),
            (float(cores[2][0]), float(cores[2][1]), float(cores[2][2])),
        ]
        for y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, c_esq, c_dir in spans_arestas_triangulo(
            pontos, attrs
        ):
            if x_ini < xmin_o:
                xmin_o = x_ini
            if x_fim > xmax_o:
                xmax_o = x_fim
            if y < ymin_o:
                ymin_o = y
            if y > ymax_o:
                ymax_o = y
            inv_dx = 1.0 / (x_dir - x_esq) if x_dir != x_esq else 0.0
            ys_l.append(y)
            x0_l.append(x_ini)
            cnt_l.append(x_fim - x_ini + 1)
            xesq_l.append(x_esq)
            zesq_l.append(z_esq)
            tz_l.append((z_dir - z_esq) * inv_dx)

            r0_l.append(c_esq[0]); tr_l.append((c_dir[0] - c_esq[0]) * inv_dx)
            g0_l.append(c_esq[1]); tg_l.append((c_dir[1] - c_esq[1]) * inv_dx)
            b0_l.append(c_esq[2]); tb_l.append((c_dir[2] - c_esq[2]) * inv_dx)

    if not cnt_l:
        return

    res = _expandir_spans_e_zbuffer(
        ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, (xmin_o, ymin_o, xmax_o, ymax_o)
    )
    if res is None:
        return
    counts, ys, xs, dx, mask = res

    R = np.repeat(np.array(r0_l, dtype=np.float32), counts)[mask] + dx * np.repeat(
        np.array(tr_l, dtype=np.float32), counts
    )[mask]
    G = np.repeat(np.array(g0_l, dtype=np.float32), counts)[mask] + dx * np.repeat(
        np.array(tg_l, dtype=np.float32), counts
    )[mask]
    B = np.repeat(np.array(b0_l, dtype=np.float32), counts)[mask] + dx * np.repeat(
        np.array(tb_l, dtype=np.float32), counts
    )[mask]

    rgb = np.empty((ys.shape[0], 3), dtype=np.uint8)
    rgb[:, 0] = np.clip(np.rint(R), 0, 255).astype(np.uint8)
    rgb[:, 1] = np.clip(np.rint(G), 0, 255).astype(np.uint8)
    rgb[:, 2] = np.clip(np.rint(B), 0, 255).astype(np.uint8)
    cor_buf[ys, xs] = _evitar_colorkey(rgb)


def fillpoly_gouraud(pontos, cores):
    """FillPoly scanline com interpolação incremental de Z e cor RGB (Gouraud)."""
    _rasterizar_lote_gouraud([(pontos, cores)])


def avaliar_phong_vetorial(Px, Py, Pz, Nx, Ny, Nz, luz, S, ka, kd, ks, n_exp, ila, il):
    """Avalia a função de iluminação RGB (amb + dif + esp) por pixel em lote vetorial."""
    Lx = luz.x - Px
    Ly = luz.y - Py
    Lz = luz.z - Pz
    inv_l = 1.0 / np.maximum(np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz), 1e-8)
    Lx = Lx * inv_l
    Ly = Ly * inv_l
    Lz = Lz * inv_l

    nl = Nx * Lx + Ny * Ly + Nz * Lz
    pos = nl > 0.0
    dif = np.where(pos, nl, 0.0)

    Rx = 2.0 * nl * Nx - Lx
    Ry = 2.0 * nl * Ny - Ly
    Rz = 2.0 * nl * Nz - Lz
    rs = np.where(pos, np.maximum(0.0, Rx * S.x + Ry * S.y + Rz * S.z), 0.0)
    esp = rs ** n_exp

    rgb = np.empty((Px.shape[0], 3), dtype=np.uint8)
    for c in range(3):
        val = ila[c] * ka[c] + il[c] * (kd[c] * dif + ks[c] * esp)
        rgb[:, c] = np.clip(np.rint(val), 0, 255).astype(np.uint8)
    return _evitar_colorkey(rgb)


def _rasterizar_lote_phong(tris_phong, luz, S, ka, kd, ks, n_exp, ila, il):
    """Rasterização scanline de Phong em lote com interpolação de posição 3D e normais."""
    ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l = [], [], [], [], [], []
    px0, py0, pz0, tpx, tpy, tpz = [], [], [], [], [], []
    nx0, ny0, nz0, tnx, tny, tnz = [], [], [], [], [], []
    mat_id_l = []
    mats = []
    xmin_o, ymin_o, xmax_o, ymax_o = WIDTH, HEIGHT, -1, -1

    for item in tris_phong:
        if len(item) == 4:
            pontos, mundos, normais, mat_info = item
        else:
            pontos, mundos, normais = item
            mat_info = (ka, kd, ks, n_exp)
        if not mats or mats[-1] != mat_info:
            mats.append(mat_info)
        m_id = len(mats) - 1

        attrs = [
            (mundos[k][0], mundos[k][1], mundos[k][2], normais[k].x, normais[k].y, normais[k].z)
            for k in range(3)
        ]
        for y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, a_esq, a_dir in spans_arestas_triangulo(
            pontos, attrs
        ):
            if x_ini < xmin_o:
                xmin_o = x_ini
            if x_fim > xmax_o:
                xmax_o = x_fim
            if y < ymin_o:
                ymin_o = y
            if y > ymax_o:
                ymax_o = y

            inv_dx = 1.0 / (x_dir - x_esq) if x_dir != x_esq else 0.0
            ys_l.append(y)
            x0_l.append(x_ini)
            cnt_l.append(x_fim - x_ini + 1)
            xesq_l.append(x_esq)
            zesq_l.append(z_esq)
            tz_l.append((z_dir - z_esq) * inv_dx)
            mat_id_l.append(m_id)

            px0.append(a_esq[0]); tpx.append((a_dir[0] - a_esq[0]) * inv_dx)
            py0.append(a_esq[1]); tpy.append((a_dir[1] - a_esq[1]) * inv_dx)
            pz0.append(a_esq[2]); tpz.append((a_dir[2] - a_esq[2]) * inv_dx)
            nx0.append(a_esq[3]); tnx.append((a_dir[3] - a_esq[3]) * inv_dx)
            ny0.append(a_esq[4]); tny.append((a_dir[4] - a_esq[4]) * inv_dx)
            nz0.append(a_esq[5]); tnz.append((a_dir[5] - a_esq[5]) * inv_dx)

    if not cnt_l:
        return

    res = _expandir_spans_e_zbuffer(
        ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l, (xmin_o, ymin_o, xmax_o, ymax_o)
    )
    if res is None:
        return
    counts, ys, xs, dx, mask = res

    Px = np.repeat(np.array(px0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tpx, dtype=np.float32), counts)[mask]
    Py = np.repeat(np.array(py0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tpy, dtype=np.float32), counts)[mask]
    Pz = np.repeat(np.array(pz0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tpz, dtype=np.float32), counts)[mask]

    Nx = np.repeat(np.array(nx0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tnx, dtype=np.float32), counts)[mask]
    Ny = np.repeat(np.array(ny0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tny, dtype=np.float32), counts)[mask]
    Nz = np.repeat(np.array(nz0, dtype=np.float32), counts)[mask] + dx * np.repeat(np.array(tnz, dtype=np.float32), counts)[mask]

    inv_n = 1.0 / np.maximum(np.sqrt(Nx * Nx + Ny * Ny + Nz * Nz), 1e-8)
    Nx *= inv_n
    Ny *= inv_n
    Nz *= inv_n

    if len(mats) == 1:
        m_ka, m_kd, m_ks, m_n = mats[0]
        cor_buf[ys, xs] = avaliar_phong_vetorial(
            Px, Py, Pz, Nx, Ny, Nz, luz, S, m_ka, m_kd, m_ks, m_n, ila, il
        )
    else:
        m_ids = np.repeat(np.array(mat_id_l, dtype=np.int32), counts)[mask]
        ka_arr = np.array([m[0] for m in mats], dtype=np.float32)[m_ids]
        kd_arr = np.array([m[1] for m in mats], dtype=np.float32)[m_ids]
        ks_arr = np.array([m[2] for m in mats], dtype=np.float32)[m_ids]
        n_arr = np.array([m[3] for m in mats], dtype=np.float32)[m_ids]

        Lx = luz.x - Px
        Ly = luz.y - Py
        Lz = luz.z - Pz
        inv_l = 1.0 / np.maximum(np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz), 1e-8)
        Lx *= inv_l
        Ly *= inv_l
        Lz *= inv_l

        nl = Nx * Lx + Ny * Ly + Nz * Lz
        pos = nl > 0.0
        dif = np.where(pos, nl, 0.0)
        Rx = 2.0 * nl * Nx - Lx
        Ry = 2.0 * nl * Ny - Ly
        Rz = 2.0 * nl * Nz - Lz
        rs = np.where(pos, np.maximum(0.0, Rx * S.x + Ry * S.y + Rz * S.z), 0.0)
        esp = rs ** n_arr

        ila_arr = np.array(ila, dtype=np.float32)
        il_arr = np.array(il, dtype=np.float32)
        val = ila_arr * ka_arr + il_arr * (kd_arr * dif[:, None] + ks_arr * esp[:, None])
        rgb = np.clip(np.rint(val), 0, 255).astype(np.uint8)
        cor_buf[ys, xs] = _evitar_colorkey(rgb)


def fillpoly_phong(pontos, mundos, normais, luz, S, ka, kd, ks, n_exp, ila, il):
    """Preenche um único triângulo usando sombreamento Phong."""
    _rasterizar_lote_phong([(pontos, mundos, normais)], luz, S, ka, kd, ks, n_exp, ila, il)


class LoteRaster:
    """Agrupa triângulos de múltiplos objetos dinâmicos em uma única passada Z-buffer."""

    def __init__(self, modo):
        self.modo = modo
        self.itens = []

    def finalizar(self, luz_pos, S_olho, ila, il):
        if not self.itens:
            return
        if self.modo == "constante":
            _rasterizar_lote_constante(self.itens)
        elif self.modo == "gouraud":
            _rasterizar_lote_gouraud(self.itens)
        elif self.modo == "phong":
            _rasterizar_lote_phong(self.itens, luz_pos, S_olho, None, None, None, None, ila, il)
        self.itens.clear()


def desenhar_objeto_3d(
    visao,
    verts_mundo,
    triangulos,
    material,
    modo,
    luz_pos,
    S_olho,
    ila,
    il,
    arestas_out=None,
    lote=None,
):
    """
    Executa o pipeline completo para uma malha 3D:
    1) Projeção ortográfica Alvy Ray Smith (SRU -> SRT)
    2) Recorte no volume canônico
    3) Ocultação de faces traseiras (N . S <= 0)
    4) Sombreamento Constante, Gouraud ou Phong com FillPoly + Z-buffer
    """
    pts = visao.projetar_lista(verts_mundo)
    verts_vec = [Vec3d(v[0], v[1], v[2]) for v in verts_mundo]

    visiveis = []
    for idx_tri, tri in enumerate(triangulos):
        cod_and = 0xFF
        cod_or = 0
        for v_idx in tri:
            cod = pts[v_idx][3]
            cod_and &= cod
            cod_or |= cod
        if cod_and != 0 or (cod_or & (PERTO | LONGE)):
            continue
        visiveis.append((idx_tri, tri))

    if not visiveis:
        return

    if material.emissivo:
        cor_em = para_255(material.cor_emissiva)
        lote_em = []
        for _, (a, b, c) in visiveis:
            N = normal_face(verts_vec[a], verts_vec[b], verts_vec[c])
            if prod_escalar(N, S_olho) <= 0.0:
                continue
            p_tri = [
                (pts[a][0], pts[a][1], pts[a][2]),
                (pts[b][0], pts[b][1], pts[b][2]),
                (pts[c][0], pts[c][1], pts[c][2]),
            ]
            lote_em.append((p_tri, cor_em))
            if arestas_out is not None:
                arestas_out.append([(p[0], p[1]) for p in p_tri])
        if lote_em:
            _rasterizar_lote_constante(lote_em)
        return

    if modo == "constante":
        cores = cores_constante(
            verts_vec,
            triangulos,
            luz_pos,
            S_olho,
            material.ka,
            material.kd,
            material.ks,
            material.n,
            ila,
            il,
        )
        lote_const = []
        for idx_tri, (a, b, c) in visiveis:
            cor = cores[idx_tri]
            if cor is None:
                continue
            p_tri = [
                (pts[a][0], pts[a][1], pts[a][2]),
                (pts[b][0], pts[b][1], pts[b][2]),
                (pts[c][0], pts[c][1], pts[c][2]),
            ]
            lote_const.append((p_tri, cor))
            if arestas_out is not None:
                arestas_out.append([(p[0], p[1]) for p in p_tri])
        if lote_const:
            if lote is not None:
                lote.itens.extend(lote_const)
            else:
                _rasterizar_lote_constante(lote_const)

    elif modo == "gouraud":
        normais = normal_vertice(verts_vec, triangulos)
        cores = cores_gouraud(
            verts_vec,
            triangulos,
            normais,
            luz_pos,
            S_olho,
            material.ka,
            material.kd,
            material.ks,
            material.n,
            ila,
            il,
        )
        lote_gouraud = []
        for idx_tri, (a, b, c) in visiveis:
            cor_tri = cores[idx_tri]
            if cor_tri is None:
                continue
            p_tri = [
                (pts[a][0], pts[a][1], pts[a][2]),
                (pts[b][0], pts[b][1], pts[b][2]),
                (pts[c][0], pts[c][1], pts[c][2]),
            ]
            lote_gouraud.append((p_tri, cor_tri))
            if arestas_out is not None:
                arestas_out.append([(p[0], p[1]) for p in p_tri])
        if lote_gouraud:
            if lote is not None:
                lote.itens.extend(lote_gouraud)
            else:
                _rasterizar_lote_gouraud(lote_gouraud)

    elif modo == "phong":
        normais = normal_vertice(verts_vec, triangulos)
        mat_info = (material.ka, material.kd, material.ks, material.n)
        lote_phong = []
        for _, (a, b, c) in visiveis:
            N = normal_face(verts_vec[a], verts_vec[b], verts_vec[c])
            if prod_escalar(N, S_olho) <= 0.0:
                continue
            p_tri = [
                (pts[a][0], pts[a][1], pts[a][2]),
                (pts[b][0], pts[b][1], pts[b][2]),
                (pts[c][0], pts[c][1], pts[c][2]),
            ]
            m_tri = (verts_mundo[a], verts_mundo[b], verts_mundo[c])
            n_tri = (normais[a], normais[b], normais[c])
            lote_phong.append((p_tri, m_tri, n_tri, mat_info))
            if arestas_out is not None:
                arestas_out.append([(p[0], p[1]) for p in p_tri])
        if lote_phong:
            if lote is not None:
                lote.itens.extend(lote_phong)
            else:
                _rasterizar_lote_phong(
                    lote_phong,
                    luz_pos,
                    S_olho,
                    material.ka,
                    material.kd,
                    material.ks,
                    material.n,
                    ila,
                    il,
                )
