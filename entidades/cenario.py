"""Elementos 3D do cenário: Terreno em ladrilhos e Cactos decorativos em diferentes escalas."""

import numpy as np
import pygame

from alvyray import (
    LONGE,
    PERTO,
    mat_escala,
    mat_mul_varias,
    mat_rotacao_y,
    mat_translacao,
    vec_mat,
)
from config import (
    HEIGHT,
    TERRENO_ESPESSURA,
    TERRENO_X,
    TERRENO_Z_FRENTE,
    TERRENO_Z_FUNDO,
    TILE,
    WIDTH,
)
from cores import MAT_CACTO, MAT_CHAO, MAT_CHAO_FRENTE
from malhas import MALHA_CACTO
from raster import (
    avaliar_phong_vetorial,
    desenhar_objeto_3d,
    escrever_pixels_zbuffer,
    spans_arestas_triangulo,
)
from sombreamento import (
    centroide,
    iluminacao,
    normal_face,
    normal_vertice,
    para_255,
)
from vec3d import Vec3d, prod_escalar


class Terreno:
    """Plano do terreno subdividido em ladrilhos 3D projetados uma vez e iluminados pelo Astro."""

    def __init__(self):
        self.faces_mundo = []
        self.cache = []
        self._gerar()

    def _gerar(self):
        x0, x1 = -TERRENO_X, TERRENO_X
        z0, z1 = TERRENO_Z_FUNDO, TERRENO_Z_FRENTE
        x = x0
        while x < x1 - 1e-6:
            z = z0
            while z < z1 - 1e-6:
                v = [
                    (x, 0.0, z),
                    (x + TILE, 0.0, z),
                    (x + TILE, 0.0, min(z + TILE, z1)),
                    (x, 0.0, min(z + TILE, z1)),
                ]
                self.faces_mundo.append((v, Vec3d(0.0, 1.0, 0.0), MAT_CHAO))
                z += TILE

            v_frente = [
                (x, -TERRENO_ESPESSURA, z1),
                (x + TILE, -TERRENO_ESPESSURA, z1),
                (x + TILE, 0.0, z1),
                (x, 0.0, z1),
            ]
            self.faces_mundo.append((v_frente, Vec3d(0.0, 0.0, 1.0), MAT_CHAO_FRENTE))
            x += TILE

    def preparar(self, visao):
        """Projeta o terreno estático pelo pipeline de Alvy Ray Smith."""
        self.cache = []
        for verts, normal, mat in self.faces_mundo:
            pts = visao.projetar_lista(verts)
            cod_and = 0xFF
            cod_or = 0
            for p in pts:
                cod_and &= p[3]
                cod_or |= p[3]
            if cod_and != 0 or (cod_or & (PERTO | LONGE)):
                continue
            n = len(verts)
            centro = Vec3d(
                sum(v[0] for v in verts) / n,
                sum(v[1] for v in verts) / n,
                sum(v[2] for v in verts) / n,
            )
            poligono = [(p[0], p[1]) for p in pts]
            self.cache.append((poligono, centro, normal, mat))

    def desenhar(self, screen, luz_pos, S_olho, ila, il):
        for poligono, centro, normal, mat in self.cache:
            cor = para_255(
                iluminacao(
                    centro,
                    normal,
                    luz_pos,
                    S_olho,
                    mat.ka,
                    mat.kd,
                    mat.ks,
                    mat.n,
                    ila,
                    il,
                )
            )
            pygame.draw.polygon(screen, cor, poligono)


class CactoDecorativo:
    """Cacto 3D de fundo instanciado com transformações de escala, rotação Y e translação."""

    def __init__(self, x, z, sx, sy, sz, rot_y=0.0):
        M = mat_mul_varias(
            mat_escala(sx, sy, sz),
            mat_rotacao_y(rot_y),
            mat_translacao(x, 0.0, z),
        )
        verts, faces = MALHA_CACTO
        self.verts_mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        self.faces = faces

    def desenhar(self, visao, modo, luz_pos, S_olho, ila, il, arestas_out=None):
        desenhar_objeto_3d(
            visao,
            self.verts_mundo,
            self.faces,
            MAT_CACTO,
            modo,
            luz_pos,
            S_olho,
            ila,
            il,
            arestas_out=arestas_out,
        )


class GrupoCactosFundo:
    """
    Agrupa os CactoDecorativo estáticos do fundo: pré-projeta pelo pipeline Alvy Ray Smith
    e pré-resolve os spans/Z-buffer uma única vez na inicialização, mantendo iluminação
    dinâmica em tempo real nos 3 modos (Constante, Gouraud e Phong).
    """

    def __init__(self, lista_configs):
        self.cactos = [
            CactoDecorativo(x, z, sx, sy, sz, rot_y)
            for x, z, sx, sy, sz, rot_y in lista_configs
        ]
        self.verts_mundo = []
        self.faces = []
        for cacto in self.cactos:
            offset = len(self.verts_mundo)
            self.verts_mundo.extend(cacto.verts_mundo)
            for a, b, c in cacto.faces:
                self.faces.append((offset + a, offset + b, offset + c))

        self.arestas_2d = []
        self.bbox = (0, 0, -1, -1)
        self.ys = None
        self.xs = None
        self.zs = None
        self.faces_const = []
        self.fcx = self.fcy = self.fcz = None
        self.fnx = self.fny = self.fnz = None
        self.tri_vis_idx = None
        self.verts_usados = []
        self.vx = self.vy = self.vz = None
        self.vnx = self.vny = self.vnz = None
        self.verts_vec = []
        self.normais_v = []
        self.va = self.vb = self.vc = None
        self.wa = self.wb = self.wc = None
        self.Px = self.Py = self.Pz = None
        self.Nx = self.Ny = self.Nz = None

    def preparar(self, visao, S_olho):
        """Pré-computa projeção, ocultação de faces traseiras e spans resolvidos por Z-buffer."""
        pts = visao.projetar_lista(self.verts_mundo)
        verts_vec = [Vec3d(v[0], v[1], v[2]) for v in self.verts_mundo]
        normais_v = normal_vertice(verts_vec, self.faces)

        self.verts_vec = verts_vec
        self.normais_v = normais_v
        self.arestas_2d = []
        self.faces_const = []

        ys_l, x0_l, cnt_l, xesq_l, zesq_l, tz_l = [], [], [], [], [], []
        tri_id_l = []
        w0_l, w1_l, tw0_l, tw1_l = [], [], [], []
        px0, py0, pz0, tpx, tpy, tpz = [], [], [], [], [], []
        nx0, ny0, nz0, tnx, tny, tnz = [], [], [], [], [], []
        tri_verts = []
        xmin_o, ymin_o, xmax_o, ymax_o = WIDTH, HEIGHT, -1, -1

        for a, b, c in self.faces:
            cod_and = pts[a][3] & pts[b][3] & pts[c][3]
            cod_or = pts[a][3] | pts[b][3] | pts[c][3]
            if cod_and != 0 or (cod_or & (PERTO | LONGE)):
                continue

            va, vb, vc = verts_vec[a], verts_vec[b], verts_vec[c]
            Nf = normal_face(va, vb, vc)
            if prod_escalar(Nf, S_olho) <= 0.0:
                continue

            tri_idx = len(self.faces_const)
            self.faces_const.append((centroide(va, vb, vc), Nf))
            tri_verts.append((a, b, c))

            p_tri = [
                (pts[a][0], pts[a][1], pts[a][2]),
                (pts[b][0], pts[b][1], pts[b][2]),
                (pts[c][0], pts[c][1], pts[c][2]),
            ]
            self.arestas_2d.append([(p[0], p[1]) for p in p_tri])

            # Interpola (w_a, w_b, nx, ny, nz) via atributo de tamanho 6? Usamos w_a, w_b e P, N
            # 1) Pesos baricêntricos afins no scanline para Gouraud (3 floats: w_a, w_b, 0)
            spans_w = spans_arestas_triangulo(p_tri, [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 0.0)])
            # 2) Mundo + normal para Phong (6 floats)
            attrs_p = [
                (va.x, va.y, va.z, normais_v[a].x, normais_v[a].y, normais_v[a].z),
                (vb.x, vb.y, vb.z, normais_v[b].x, normais_v[b].y, normais_v[b].z),
                (vc.x, vc.y, vc.z, normais_v[c].x, normais_v[c].y, normais_v[c].z),
            ]
            spans_p = spans_arestas_triangulo(p_tri, attrs_p)

            for (_, _, _, _, _, _, _, w_esq, w_dir), (
                y, x_ini, x_fim, x_esq, x_dir, z_esq, z_dir, p_esq, p_dir
            ) in zip(spans_w, spans_p):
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
                tri_id_l.append(tri_idx)

                w0_l.append(w_esq[0]); tw0_l.append((w_dir[0] - w_esq[0]) * inv_dx)
                w1_l.append(w_esq[1]); tw1_l.append((w_dir[1] - w_esq[1]) * inv_dx)

                px0.append(p_esq[0]); tpx.append((p_dir[0] - p_esq[0]) * inv_dx)
                py0.append(p_esq[1]); tpy.append((p_dir[1] - p_esq[1]) * inv_dx)
                pz0.append(p_esq[2]); tpz.append((p_dir[2] - p_esq[2]) * inv_dx)
                nx0.append(p_esq[3]); tnx.append((p_dir[3] - p_esq[3]) * inv_dx)
                ny0.append(p_esq[4]); tny.append((p_dir[4] - p_esq[4]) * inv_dx)
                nz0.append(p_esq[5]); tnz.append((p_dir[5] - p_esq[5]) * inv_dx)

        if not cnt_l:
            return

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

        # Resolve Z-buffer estático interno dos cactos uma única vez
        z_local = np.full((HEIGHT, WIDTH), np.inf, dtype=np.float32)
        np.minimum.at(z_local, (ys, xs), zs)
        win = zs == z_local[ys, xs]

        # Mantém apenas o último vencedor se houver empate exato de Z
        # (escreve índices num grid para deduplicar empates de arestas adjacentes)
        idx_pix = np.flatnonzero(win)
        pix_grid = np.full((HEIGHT, WIDTH), -1, dtype=np.int32)
        pix_grid[ys[idx_pix], xs[idx_pix]] = idx_pix
        finais = pix_grid[ys[idx_pix], xs[idx_pix]]
        unicos = np.unique(finais)

        self.bbox = (xmin_o, ymin_o, xmax_o, ymax_o)
        self.ys = ys[unicos]
        self.xs = xs[unicos]
        self.zs = zs[unicos]
        dx_f = dx[unicos]

        tri_ids = np.repeat(np.array(tri_id_l, dtype=np.int32), counts)[unicos]
        self.tri_vis_idx = tri_ids

        wa = np.repeat(np.array(w0_l, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tw0_l, dtype=np.float32), counts)[unicos]
        wb = np.repeat(np.array(w1_l, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tw1_l, dtype=np.float32), counts)[unicos]
        wc = 1.0 - wa - wb
        self.wa, self.wb, self.wc = wa, wb, wc

        tri_verts_arr = np.array(tri_verts, dtype=np.int32)
        va_orig = tri_verts_arr[tri_ids, 0]
        vb_orig = tri_verts_arr[tri_ids, 1]
        vc_orig = tri_verts_arr[tri_ids, 2]

        usados, inv = np.unique(
            np.concatenate([va_orig, vb_orig, vc_orig]), return_inverse=True
        )
        n_pix = len(unicos)
        self.verts_usados = usados.tolist()
        self.va = inv[:n_pix]
        self.vb = inv[n_pix : 2 * n_pix]
        self.vc = inv[2 * n_pix :]

        self.fcx = np.array([c.x for c, _ in self.faces_const], dtype=np.float32)
        self.fcy = np.array([c.y for c, _ in self.faces_const], dtype=np.float32)
        self.fcz = np.array([c.z for c, _ in self.faces_const], dtype=np.float32)
        self.fnx = np.array([n.x for _, n in self.faces_const], dtype=np.float32)
        self.fny = np.array([n.y for _, n in self.faces_const], dtype=np.float32)
        self.fnz = np.array([n.z for _, n in self.faces_const], dtype=np.float32)

        self.vx = np.array([verts_vec[i].x for i in self.verts_usados], dtype=np.float32)
        self.vy = np.array([verts_vec[i].y for i in self.verts_usados], dtype=np.float32)
        self.vz = np.array([verts_vec[i].z for i in self.verts_usados], dtype=np.float32)
        self.vnx = np.array([normais_v[i].x for i in self.verts_usados], dtype=np.float32)
        self.vny = np.array([normais_v[i].y for i in self.verts_usados], dtype=np.float32)
        self.vnz = np.array([normais_v[i].z for i in self.verts_usados], dtype=np.float32)

        self.Px = np.repeat(np.array(px0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tpx, dtype=np.float32), counts)[unicos]
        self.Py = np.repeat(np.array(py0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tpy, dtype=np.float32), counts)[unicos]
        self.Pz = np.repeat(np.array(pz0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tpz, dtype=np.float32), counts)[unicos]

        Nx = np.repeat(np.array(nx0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tnx, dtype=np.float32), counts)[unicos]
        Ny = np.repeat(np.array(ny0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tny, dtype=np.float32), counts)[unicos]
        Nz = np.repeat(np.array(nz0, dtype=np.float32), counts)[unicos] + dx_f * np.repeat(np.array(tnz, dtype=np.float32), counts)[unicos]
        inv_n = 1.0 / np.maximum(np.sqrt(Nx * Nx + Ny * Ny + Nz * Nz), 1e-8)
        self.Nx = Nx * inv_n
        self.Ny = Ny * inv_n
        self.Nz = Nz * inv_n

    def desenhar(self, modo, luz_pos, S_olho, ila, il, arestas_out=None):
        if self.ys is None:
            return

        if modo == "constante":
            cores_f = avaliar_phong_vetorial(
                self.fcx,
                self.fcy,
                self.fcz,
                self.fnx,
                self.fny,
                self.fnz,
                luz_pos,
                S_olho,
                MAT_CACTO.ka,
                MAT_CACTO.kd,
                MAT_CACTO.ks,
                MAT_CACTO.n,
                ila,
                il,
            )
            rgb = cores_f[self.tri_vis_idx]

        elif modo == "gouraud":
            cores_v = avaliar_phong_vetorial(
                self.vx,
                self.vy,
                self.vz,
                self.vnx,
                self.vny,
                self.vnz,
                luz_pos,
                S_olho,
                MAT_CACTO.ka,
                MAT_CACTO.kd,
                MAT_CACTO.ks,
                MAT_CACTO.n,
                ila,
                il,
            ).astype(np.float32)
            rgb = np.empty((self.ys.shape[0], 3), dtype=np.uint8)
            for c in range(3):
                val = (
                    self.wa * cores_v[self.va, c]
                    + self.wb * cores_v[self.vb, c]
                    + self.wc * cores_v[self.vc, c]
                )
                rgb[:, c] = np.clip(np.rint(val), 0, 255).astype(np.uint8)
            colisao = (rgb[:, 0] == 255) & (rgb[:, 1] == 0) & (rgb[:, 2] == 255)
            if colisao.any():
                rgb[colisao, 2] = 254

        else:
            rgb = avaliar_phong_vetorial(
                self.Px,
                self.Py,
                self.Pz,
                self.Nx,
                self.Ny,
                self.Nz,
                luz_pos,
                S_olho,
                MAT_CACTO.ka,
                MAT_CACTO.kd,
                MAT_CACTO.ks,
                MAT_CACTO.n,
                ila,
                il,
            )

        escrever_pixels_zbuffer(self.ys, self.xs, self.zs, rgb, self.bbox)
        if arestas_out is not None:
            arestas_out.extend(self.arestas_2d)
