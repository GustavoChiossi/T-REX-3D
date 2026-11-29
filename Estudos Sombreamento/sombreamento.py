# iluminacao, calculos de normais, cores, metodos de sombreamento

from vec3d import *

# iluminacao: ambiente, difusa, especular
def iluminacao(P, N, Pluz, S, ka, kd, ks, n, ila, il):
    L = normalizar(sub(Pluz, P))
    nl = prod_escalar(N, L)
    cor_ilu = []

    for c in range(3):
        amb = ila[c] * ka[c]
        dif = 0.0
        esp = 0.0

        if nl > 0:
            dif = il[c] * kd[c] * nl
            R = sub(escalar(N, 2 * nl), L)
            rs = max(0.0, prod_escalar(R, S))
            esp = il[c] * ks[c] * (rs ** n)
        cor_ilu.append(amb + dif + esp)

    return tuple(cor_ilu)

# == constante
def normal_face(v0, v1, v2):
    n = prod_vetorial(sub(v1, v0), sub(v2, v0))
    return normalizar(n)

def centroide(v0, v1, v2):
    return Vec3d((v0.x + v1.x + v2.x) / 3, (v0.y + v1.y + v2.y) / 3, (v0.z + v1.z + v2.z) / 3)

def cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il):
    N = normal_face(v0, v1, v2)
    P = centroide(v0, v1, v2)
    return iluminacao(P, N, luz, S, ka, kd, ks, n, ila, il)

def para_255(cor):
    return tuple(round(max(0, min(255, c))) for c in cor)

def cores_constante(vertices, triangulos, luz, S, ka, kd, ks, n, ila, il):
    cores = []

    for tri in triangulos:
        a, b, c = tri
        v0 = vertices[a]
        v1 = vertices[b]
        v2 = vertices[c]

        N = normal_face(v0, v1, v2)

        if prod_escalar(N, S) <= 0:
            cores.append(None)
            continue

        cor_ilu = cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il)
        cores.append(para_255(cor_ilu))

    return cores

# == gouraud
def normal_vertice(vertices, triangulos):
    somas = [Vec3d(0, 0, 0) for _ in vertices]
    for a, b, c in triangulos:
        N = normal_face(vertices[a], vertices[b], vertices[c])
        for idx in (a, b, c):
            somas[idx] = soma(somas[idx], N)
    return [normalizar(s) for s in somas]

def cores_gouraud(vertices, triangulos, normais, luz, S, ka, kd, ks, n, ila, il):
    # 1) calcula uma cor por vertice usando sua normal
    cores_v = [para_255(iluminacao(vertices[i], normais[i], luz, S, ka, kd, ks, n, ila, il))
        for i in range(len(vertices))
    ]

    # 2) calcula as cores de cada triangulo
    resultado = []

    for a, b, c in triangulos:
        N = normal_face(vertices[a], vertices[b], vertices[c])
        if prod_escalar(N, S) <= 0: # verifica se a face esta de costas
            resultado.append(None)
        else:
            resultado.append((cores_v[a], cores_v[b], cores_v[c]))
    return resultado
