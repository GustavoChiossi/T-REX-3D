# Iluminação local (ambiente, difusa, especular), cálculo de normais e sombreamento

from vec3d import *

# calcula a iluminação RGB local (ambiente + difusa + especular de Phong)
def iluminacao(P, N, Pluz, S, ka, kd, ks, n, ila, il):
    L = normalizar(sub(Pluz, P))
    nl = prod_escalar(N, L)
    cor_ilu = [] # recebe RGB da cor final

    if nl > 0: # superfície virada pro sol
        R = sub(escalar(N, 2 * nl), L)
        rs = max(0.0, prod_escalar(R, S)) # não pode ser negativo
        esp_fator = rs ** n
    else: # de costas, brilho vale 0
        esp_fator = 0.0

    for c in range(3): # c=0 vermelho, c=1 verde, c=2 azul
        amb = ila[c] * ka[c]
        if nl > 0:
            dif = il[c] * kd[c] * nl
            esp = il[c] * ks[c] * esp_fator
        else: # novamente, de costas = 0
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

# retorna apenas 1 cor de 1 triângulo
def cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il):
    N = normal_face(v0, v1, v2)
    P = centroide(v0, v1, v2)
    return iluminacao(P, N, luz, S, ka, kd, ks, n, ila, il)

 # tratamento das cores dos canais R, G e B
def para_255(cor):
    r, g, b = (round(max(0, min(255, c))) for c in cor)
    # evita colisão acidental com FUNDO_TRANSPARENTE = (255, 0, 255)
    if r == 255 and g == 0 and b == 255:
        b = 254
    return (r, g, b)

# todos os triângulos
def cores_constante(vertices, triangulos, luz, S, ka, kd, ks, n, ila, il):
    cores = [] # cores do triângulo, uma cor por triângulo
    for a, b, c in triangulos:
        v0, v1, v2 = vertices[a], vertices[b], vertices[c]
        N = normal_face(v0, v1, v2)
        if prod_escalar(N, S) <= 0: # se não está virado para o observador
            cores.append(None)      # guarda None
            continue
        # calcula cor do triângulo, trata o valor e guarda na lista
        cor_ilu = cor_constante(v0, v1, v2, luz, S, ka, kd, ks, n, ila, il)
        cores.append(para_255(cor_ilu))
    return cores

# normal unitária média por vértice (compartilhando faces adjacentes)
def normal_vertice(vertices, triangulos): # calcula o constante
    # cria lista com vetor zerado para cada vértice
    somas = [Vec3d(0.0, 0.0, 0.0) for _ in vertices]
    for a, b, c in triangulos:
        # calcula onde cada triângulo aponta, soma essa direção nos 3 vértices dele
        N = normal_face(vertices[a], vertices[b], vertices[c])
        somas[a] = soma(somas[a], N)
        somas[b] = soma(somas[b], N)
        somas[c] = soma(somas[c], N)
    return [normalizar(s) for s in somas] # normaliza as somas de vértice da lista somas[]

def cores_gouraud(vertices, triangulos, normais, luz, S, ka, kd, ks, n, ila, il):
    cores_v = [ # para cada vértice, pega o ponto e a normal, chama iluminação e corta/arredonda
        para_255(iluminacao(vertices[i], normais[i], luz, S, ka, kd, ks, n, ila, il))
        for i in range(len(vertices))
    ]
    resultado = [] # uma entrada por triângulo
    for a, b, c in triangulos:
        N = normal_face(vertices[a], vertices[b], vertices[c])
        if prod_escalar(N, S) <= 0:
            resultado.append(None)
        else:
            resultado.append((cores_v[a], cores_v[b], cores_v[c]))
    return resultado
