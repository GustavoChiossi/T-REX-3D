"""Entidade Astro (ciclo Dia/Noite com Sol e Lua em trajetória parabólica 3D)."""

from alvyray import mat_escala, mat_mul_varias, mat_translacao, vec_mat
from config import (
    RAIO_ASTRO,
    VEL_ASTRO_X,
    X_BORDA_ASTRO,
    Y_BASE_ASTRO,
    Y_TOPO_ASTRO,
    Z_ASTRO,
)
from cores import AZUL_CLARO, AZUL_ESCURO, MAT_LUA, MAT_SOL
from malhas import MALHA_ASTRO
from raster import desenhar_objeto_3d
from vec3d import Vec3d


def _lerp(a, b, t):
    return a + (b - a) * t


def _lerp_cor(c1, c2, t):
    return tuple(int(round(_lerp(c1[i], c2[i], t))) for i in range(3))


class Astro:
    """Sol ou Lua que percorre o céu em parábola da direita para a esquerda e ilumina a cena."""

    def __init__(self, eh_sol=True):
        self.eh_sol = eh_sol
        self.material = MAT_SOL if eh_sol else MAT_LUA
        self.nome = "Sol (Dia)" if eh_sol else "Lua (Noite)"
        self.xv = 0.0
        self.yv = Y_TOPO_ASTRO
        self.a = (Y_TOPO_ASTRO - Y_BASE_ASTRO) / (X_BORDA_ASTRO ** 2)
        self.pos = (X_BORDA_ASTRO, Y_BASE_ASTRO, Z_ASTRO)
        self.selecionado = True
        self.reset(0.0)

    def reset(self, progresso_inicial=0.0):
        x = _lerp(X_BORDA_ASTRO, -X_BORDA_ASTRO, progresso_inicial)
        self._atualizar_pos(x)
        self.selecionado = True

    def _atualizar_pos(self, x):
        y = self.yv - self.a * ((x - self.xv) ** 2)
        self.pos = (x, y, Z_ASTRO)

    def update(self, dt):
        novo_x = self.pos[0] - VEL_ASTRO_X * dt
        self._atualizar_pos(novo_x)
        if novo_x <= -X_BORDA_ASTRO:
            self.selecionado = False

    def estado_iluminacao(self):
        elevacao = max(
            0.0,
            min(1.0, (self.pos[1] - Y_BASE_ASTRO) / (Y_TOPO_ASTRO - Y_BASE_ASTRO)),
        )
        t = elevacao ** 0.55
        if self.eh_sol:
            ila = _lerp_cor((95, 80, 70), (135, 135, 135), t)
            il = _lerp_cor((230, 155, 100), (255, 250, 230), t)
            cor_ceu = _lerp_cor((230, 155, 110), AZUL_CLARO, elevacao ** 0.4)
            alpha_nuvens = 225
        else:
            ila = _lerp_cor((45, 52, 78), (68, 78, 112), t)
            il = _lerp_cor((120, 140, 195), (175, 195, 245), t)
            cor_ceu = _lerp_cor(AZUL_ESCURO, (28, 52, 98), t)
            alpha_nuvens = 110

        return {
            "pos_vec": Vec3d(*self.pos),
            "ila": ila,
            "il": il,
            "cor_ceu": cor_ceu,
            "alpha_nuvens": alpha_nuvens,
            "nome": self.nome,
        }

    def desenhar(self, visao, modo, luz_pos, S_olho, ila, il):
        M = mat_mul_varias(
            mat_escala(RAIO_ASTRO, RAIO_ASTRO, RAIO_ASTRO),
            mat_translacao(*self.pos),
        )
        verts, faces = MALHA_ASTRO
        verts_mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        desenhar_objeto_3d(
            visao,
            verts_mundo,
            faces,
            self.material,
            modo,
            luz_pos,
            S_olho,
            ila,
            il,
        )
