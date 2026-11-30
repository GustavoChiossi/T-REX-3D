"""Entidade Inimigo ("cacto" representado por esfera facetada que rola e quica)."""

import math
import random

from alvyray import mat_escala, mat_mul_varias, mat_rotacao_z, mat_translacao, vec_mat
from config import ALTURA_QUIQUE, CHANCE_QUICAR, GRAVIDADE_ESFERA, X_SPAWN
from cores import MAT_INIMIGO
from malhas import MALHA_ESFERA
from raster import desenhar_objeto_3d


class Inimigo:
    """Esfera facetada com deslocamento horizontal, rolamento (rotação em Z) e quicadas."""

    def __init__(self, raio):
        self.raio = raio
        self.x = X_SPAWN
        self.z = 0.0
        self.angulo = random.uniform(0.0, 2.0 * math.pi)
        altura = random.uniform(*ALTURA_QUIQUE) if random.random() < CHANCE_QUICAR else 0.0
        self.v_quique = math.sqrt(2.0 * GRAVIDADE_ESFERA * altura)
        self.y = raio
        self.vel_y = self.v_quique
        self.ativo = True
        self.contado = False

    def update(self, dt, velocidade):
        self.x -= velocidade * dt
        self.angulo = (self.angulo + (velocidade / self.raio) * dt) % (2.0 * math.pi)

        if self.v_quique > 0.0:
            self.y += self.vel_y * dt - 0.5 * GRAVIDADE_ESFERA * dt * dt
            self.vel_y -= GRAVIDADE_ESFERA * dt
            if self.y <= self.raio:
                self.y = self.raio
                self.vel_y = self.v_quique
        else:
            self.y = self.raio

        if self.x + self.raio < -X_SPAWN:
            self.ativo = False

    def desenhar(self, visao, modo, luz_pos, S_olho, ila, il, arestas_out=None, lote=None):
        M = mat_mul_varias(
            mat_escala(self.raio, self.raio, self.raio),
            mat_rotacao_z(self.angulo),
            mat_translacao(self.x, self.y, self.z),
        )
        verts, faces = MALHA_ESFERA
        verts_mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        desenhar_objeto_3d(
            visao,
            verts_mundo,
            faces,
            MAT_INIMIGO,
            modo,
            luz_pos,
            S_olho,
            ila,
            il,
            arestas_out=arestas_out,
            lote=lote,
        )
