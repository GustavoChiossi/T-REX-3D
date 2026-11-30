"""Geradores de malhas triangulares 3D com orientação externa garantida (CCW)."""

import math

from alvyray import mat_escala, mat_mul_varias, mat_translacao, vadd, vcross, vdot, vec_mat, vmul, vnormalizar, vsub
from config import SUBDIVISOES_ESFERA


def _garantir_winding_externo(verts, faces, centro_ref):
    """Garante que (v1 - v0) x (v2 - v0) aponte para fora a partir de centro_ref."""
    corrigidas = []
    for a, b, c in faces:
        va, vb, vc = verts[a], verts[b], verts[c]
        normal = vcross(vsub(vb, va), vsub(vc, va))
        centro_face = (
            (va[0] + vb[0] + vc[0]) / 3.0,
            (va[1] + vb[1] + vc[1]) / 3.0,
            (va[2] + vb[2] + vc[2]) / 3.0,
        )
        if vdot(normal, vsub(centro_face, centro_ref)) < 0.0:
            corrigidas.append((a, c, b))
        else:
            corrigidas.append((a, b, c))
    return corrigidas


def _malha_caixa_unitaria():
    """
    Caixa unitária [-1, 1]^3 com 4 vértices independentes por face (24 vértices, 12 triângulos).
    Separar vértices por face preserva quinas vivas de 90° em Gouraud e Phong.
    """
    cantos = [
        (-1.0, -1.0, -1.0),
        (1.0, -1.0, -1.0),
        (1.0, 1.0, -1.0),
        (-1.0, 1.0, -1.0),
        (-1.0, -1.0, 1.0),
        (1.0, -1.0, 1.0),
        (1.0, 1.0, 1.0),
        (-1.0, 1.0, 1.0),
    ]
    quads = [
        (0, 3, 2, 1),  # trás (-z)
        (4, 5, 6, 7),  # frente (+z)
        (0, 1, 5, 4),  # baixo (-y)
        (3, 7, 6, 2),  # cima (+y)
        (0, 4, 7, 3),  # esquerda (-x)
        (1, 2, 6, 5),  # direita (+x)
    ]
    verts = []
    faces = []
    for q in quads:
        base = len(verts)
        for idx in q:
            verts.append(cantos[idx])
        faces.append((base, base + 1, base + 2))
        faces.append((base, base + 2, base + 3))
    faces = _garantir_winding_externo(verts, faces, (0.0, 0.0, 0.0))
    return verts, faces


def malha_cubo():
    """Cubo unitário [-1, 1]^3 triangulado."""
    return _malha_caixa_unitaria()


def malha_esfera(subdivisoes=0):
    """
    Esfera unitária facetada (icosaedro subdividido) com vértices compartilhados
    para cálculo suave das normais nos vértices em Gouraud e Phong.
    """
    t = (1.0 + math.sqrt(5.0)) / 2.0
    verts = [
        (-1, t, 0),
        (1, t, 0),
        (-1, -t, 0),
        (1, -t, 0),
        (0, -1, t),
        (0, 1, t),
        (0, -1, -t),
        (0, 1, -t),
        (t, 0, -1),
        (t, 0, 1),
        (-t, 0, -1),
        (-t, 0, 1),
    ]
    verts = [vnormalizar(v) for v in verts]
    faces = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]

    for _ in range(subdivisoes):
        cache = {}

        def ponto_medio(a, b):
            chave = (min(a, b), max(a, b))
            if chave not in cache:
                m = vnormalizar(vmul(vadd(verts[a], verts[b]), 0.5))
                verts.append(m)
                cache[chave] = len(verts) - 1
            return cache[chave]

        novas = []
        for a, b, c in faces:
            ab, bc, ca = ponto_medio(a, b), ponto_medio(b, c), ponto_medio(c, a)
            novas.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
        faces = novas

    faces = _garantir_winding_externo(verts, faces, (0.0, 0.0, 0.0))
    return verts, faces


def malha_cacto():
    """
    Cacto 3D decorativo construído por primitivas (prismas retangulares) com base em y = 0:
    tronco central + 2 braços laterais assimétricos.
    """
    base_v, base_f = _malha_caixa_unitaria()
    # Partes definidas por (escala_xyz, centro_xyz)
    partes = [
        ((0.28, 1.35, 0.28), (0.0, 1.35, 0.0)),    # tronco principal (altura 2.7)
        ((0.28, 0.18, 0.22), (-0.52, 1.25, 0.0)),  # conector esquerdo
        ((0.20, 0.55, 0.22), (-0.72, 1.65, 0.0)),  # braço vertical esquerdo
        ((0.26, 0.18, 0.22), (0.48, 1.55, 0.0)),   # conector direito
        ((0.20, 0.45, 0.22), (0.68, 1.85, 0.0)),   # braço vertical direito
    ]

    verts = []
    faces = []
    for (sx, sy, sz), (tx, ty, tz) in partes:
        M = mat_mul_varias(mat_escala(sx, sy, sz), mat_translacao(tx, ty, tz))
        offset = len(verts)
        for v in base_v:
            verts.append(vec_mat((v[0], v[1], v[2], 1.0), M)[:3])
        for a, b, c in base_f:
            faces.append((offset + a, offset + b, offset + c))
    return verts, faces


MALHA_CUBO = malha_cubo()
MALHA_ESFERA = malha_esfera(SUBDIVISOES_ESFERA)
MALHA_ASTRO = malha_esfera(1)
MALHA_CACTO = malha_cacto()
