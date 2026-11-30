"""Entidade Jogador (T-Rex representado por um cubo 3D que salta)."""

from alvyray import mat_escala, mat_mul_varias, mat_translacao, vec_mat
from config import FORCA_PULO, GRAVIDADE, POS_X_JOGADOR, TAM_JOGADOR
from cores import MAT_JOGADOR
from malhas import MALHA_CUBO
from raster import desenhar_objeto_3d


class Jogador:
    def __init__(self):
        self.lado = TAM_JOGADOR
        self.x = POS_X_JOGADOR
        self.z = 0.0
        self.reset()

    def reset(self):
        self.y = 0.0
        self.vel_y = 0.0
        self.no_chao = True
        self.vivo = True

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False

    def update(self, dt):
        if not self.vivo or self.no_chao:
            return
        self.y += self.vel_y * dt - 0.5 * GRAVIDADE * dt * dt
        self.vel_y -= GRAVIDADE * dt
        if self.y <= 0.0:
            self.y = 0.0
            self.vel_y = 0.0
            self.no_chao = True

    def caixa(self):
        """Caixa delimitadora 3D (AABB) para detecção de colisão e depuração."""
        h = self.lado / 2.0
        return (
            self.x - h,
            self.x + h,
            self.y,
            self.y + self.lado,
            self.z - h,
            self.z + h,
        )

    def checar_colisao(self, esfera):
        """Colisão 3D esfera x AABB (ponto da caixa mais próximo do centro da esfera)."""
        x0, x1, y0, y1, z0, z1 = self.caixa()
        cx = min(max(esfera.x, x0), x1)
        cy = min(max(esfera.y, y0), y1)
        cz = min(max(esfera.z, z0), z1)
        dx = esfera.x - cx
        dy = esfera.y - cy
        dz = esfera.z - cz
        r = esfera.raio * 0.90  # pequena tolerância para esfera facetada
        return dx * dx + dy * dy + dz * dz < r * r

    def desenhar(self, visao, modo, luz_pos, S_olho, ila, il, arestas_out=None, lote=None):
        h = self.lado / 2.0
        M = mat_mul_varias(
            mat_escala(h, h, h),
            mat_translacao(self.x, self.y + h, self.z),
        )
        verts, faces = MALHA_CUBO
        verts_mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        desenhar_objeto_3d(
            visao,
            verts_mundo,
            faces,
            MAT_JOGADOR,
            modo,
            luz_pos,
            S_olho,
            ila,
            il,
            arestas_out=arestas_out,
            lote=lote,
        )
