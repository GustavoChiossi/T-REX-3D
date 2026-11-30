"""Iluminação local (ambiente, difusa, especular), cálculo de normais e sombreamento."""

from vec3d import Vec3d, escalar, normalizar, prod_escalar, prod_vetorial, soma, sub


def iluminacao(P, N, Pluz, S, ka, kd, ks, n, ila, il):
    """Calcula a iluminação RGB local (ambiente + difusa + especular de Phong)."""
    L = normalizar(sub(Pluz, P))
    nl = prod_escalar(N, L)
    cor_ilu = []

    if nl > 0:
        R = sub(escalar(N, 2 * nl), L)
        rs = max(0.0, prod_escalar(R, S))
        esp_fator = rs ** n
    else:
        esp_fator = 0.0

    for c in range(3):
        amb = ila[c] * ka[c]
        if nl > 0:
            dif = il[c] * kd[c] * nl
            esp = il[c] * ks[c] * esp_fator
        else:
            dif = 0.0
            esp = 0.0
        cor_ilu.append(amb + dif + esp)

    return tuple(cor_ilu)


def normal_face(v0, v1, v2):
    n = prod_vetorial(sub(v1, v0), sub(v2, v0))
    return normalizar(n)


def centroide(v0, v1, v2):
    return Vec3d(
        (v0.x + v1.x + v2.x) / 3.0,
        (v0.y + v1.y + v2.y) / 3.0,
        (v0.z + v1.z + v2.z) / 3.0,
    )


def cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il):
    N = normal_face(v0, v1, v2)
    P = centroide(v0, v1, v2)
    return iluminacao(P, N, luz, S, ka, kd, ks, n, ila, il)


def para_255(cor):
    r, g, b = (round(max(0, min(255, c))) for c in cor)
    # Evita colisão acidental com FUNDO_TRANSPARENTE = (255, 0, 255)
    if r == 255 and g == 0 and b == 255:
        b = 254
    return (r, g, b)


def cores_constante(vertices, triangulos, luz, S, ka, kd, ks, n, ila, il):
    cores = []
    for a, b, c in triangulos:
        v0, v1, v2 = vertices[a], vertices[b], vertices[c]
        N = normal_face(v0, v1, v2)
        if prod_escalar(N, S) <= 0:
            cores.append(None)
            continue
        cor_ilu = cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il)
        cores.append(para_255(cor_ilu))
    return cores


def normal_vertice(vertices, triangulos):
    """Normal unitária média por vértice (compartilhando faces adjacentes)."""
    somas = [Vec3d(0.0, 0.0, 0.0) for _ in vertices]
    for a, b, c in triangulos:
        N = normal_face(vertices[a], vertices[b], vertices[c])
        somas[a] = soma(somas[a], N)
        somas[b] = soma(somas[b], N)
        somas[c] = soma(somas[c], N)
    return [normalizar(s) for s in somas]


def cores_gouraud(vertices, triangulos, normais, luz, S, ka, kd, ks, n, ila, il):
    cores_v = [
        para_255(iluminacao(vertices[i], normais[i], luz, S, ka, kd, ks, n, ila, il))
        for i in range(len(vertices))
    ]
    resultado = []
    for a, b, c in triangulos:
        N = normal_face(vertices[a], vertices[b], vertices[c])
        if prod_escalar(N, S) <= 0:
            resultado.append(None)
        else:
            resultado.append((cores_v[a], cores_v[b], cores_v[c]))
    return resultado
