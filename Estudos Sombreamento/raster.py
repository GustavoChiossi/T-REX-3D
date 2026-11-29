# raster dos triangulos, interpolacao de z, zbuffer, preenchimento de pixels

import math
import numpy as np
from sombreamento import *

WIDTH = 1280
HEIGHT = 720
FUNDO = (255, 0, 255)
XMIN, XMAX = 0, WIDTH - 1
YMIN, YMAX = 0, HEIGHT - 1

cor_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
z_buf = np.full((HEIGHT, WIDTH), np.inf)

# preenche a cor com fundo e o z com infinito
def limpar():
    cor_buf[:, :] = FUNDO
    z_buf[:, :] = np.inf

# y cresce de cima p baixo
def srt(p):
    x = (p[0] - XMIN) / (XMAX - XMIN) * (WIDTH - 1)
    y = (p[1] - YMIN) / (YMAX - YMIN) * (HEIGHT - 1)

    return (int(math.floor(x + 0.5)), int(math.floor(y + 0.5)), p[2])

# como base o do trabalho 1, mas adaptado p triangulos e com interpolacao de z
def fillpoly(pontos, cor):
    y_min = min(p[1] for p in pontos)
    y_max = max(p[1] for p in pontos)
    y_min = max(y_min, 0)
    y_max = min(y_max, HEIGHT - 1)

    # Percorrer as linhas horizontais
    for y in range(y_min, y_max + 1):
        lista = []

        # Percorrer as arestas do triangulo
        for i in range(len(pontos)):
            atual = pontos[i]
            prox = pontos[(i + 1) % len(pontos)]

            if atual[1] < prox[1]:
                p1, p2 = atual, prox
            else:
                p1, p2 = prox, atual

            if p1[1] == p2[1]:
                continue

            Tx = (p2[0] - p1[0]) / (p2[1] - p1[1])
            Tz = (p2[2] - p1[2]) / (p2[1] - p1[1])

            inicio = max(p1[1], y_min)
            fim = min(p2[1], y_max + 1)
            x = p1[0] + (y - p1[1]) * Tx
            z = p1[2] + (y - p1[1]) * Tz

            if inicio <= y < fim:
                lista.append((x, z))

        # ordenar cruzamentos pelo x
        lista.sort(key=lambda p: p[0])

        # Preencher intervalos entre pares
        for j in range(0, len(lista) - 1, 2):
            (x_esq, z_esq), (x_dir, z_dir) = lista[j], lista[j + 1]
            x_ini = math.ceil(x_esq)
            x_fim = math.floor(x_dir)
            Tz_span = 0.0

            if x_dir != x_esq:
                Tz_span = (z_dir - z_esq) / (x_dir - x_esq)

            for x in range(x_ini, x_fim + 1):
                z = z_esq + (x - x_esq) * Tz_span

                if 0 <= x < WIDTH and 0 <= y < HEIGHT and z < z_buf[y, x]:
                    z_buf[y, x] = z
                    cor_buf[y, x] = cor

def fillpoly_gouraud(pontos, cores):
    y_min = min(p[1] for p in pontos)
    y_max = max(p[1] for p in pontos)
    y_min = max(y_min, 0)
    y_max = min(y_max, HEIGHT - 1)

    # percorrer as linhas horizontais
    for y in range(y_min, y_max + 1):
        lista = []

        # percorrer as arestas do triangulo
        for i in range(len(pontos)):
            atual = pontos[i]
            prox = pontos[(i + 1) % len(pontos)]

            cor_atual = cores[i]
            cor_prox = cores[(i + 1) % len(cores)]

            if atual[1] < prox[1]:
                p1, p2 = atual, prox
                c1, c2 = cor_atual, cor_prox
            else:
                p1, p2 = prox, atual
                c1, c2 = cor_prox, cor_atual

            if p1[1] == p2[1]:
                continue

            Ty = (p2[1] - p1[1])
            Tx = (p2[0] - p1[0]) / Ty
            Tz = (p2[2] - p1[2]) / Ty
            Tc = [(c2[k] - c1[k]) / Ty for k in range(3)]

            inicio = max(p1[1], y_min)
            fim = min(p2[1], y_max + 1)

            x = p1[0] + (y - p1[1]) * Tx
            z = p1[2] + (y - p1[1]) * Tz
            cor = [c1[k] + (y - p1[1]) * Tc[k] for k in range(3)]

            if inicio <= y < fim:
                lista.append((x, z, cor, Tx, Tz, Tc))

        # ordenar cruzamentos pelo x
        lista.sort(key=lambda p: p[0])

        # preencher intervalos entre pares
        for j in range(0, len(lista) - 1, 2):
            esq = lista[j]
            dir = lista[j + 1]

            x_esq, z_esq, cor_esq, Tx_esq, Tz_esq, Tc_esq = esq
            x_dir, z_dir, cor_dir, Tx_dir, Tz_dir, Tc_dir = dir

            x_ini = math.ceil(x_esq)
            x_fim = math.floor(x_dir)

            Tz_span = 0.0
            Tc_span = [0.0, 0.0, 0.0]

            if x_dir != x_esq:
                Tz_span = (z_dir - z_esq) / (x_dir - x_esq)
                Tc_span = [(cor_dir[k] - cor_esq[k]) / (x_dir - x_esq) for k in range(3)]

            for x in range(x_ini, x_fim + 1):
                z = z_esq + (x - x_esq) * Tz_span
                cor = [cor_esq[k] + (x - x_esq) * Tc_span[k] for k in range(3)]

                if 0 <= x < WIDTH and 0 <= y < HEIGHT and z < z_buf[y, x]:
                    z_buf[y, x] = z
                    cor_buf[y, x] = tuple(int(max(0, min(255, c))) for c in cor)

def fillpoly_phong(pontos, normais, luz, S, ka, kd, ks, n, ila, il):
    y_min = min(p[1] for p in pontos)
    y_max = max(p[1] for p in pontos)
    y_min = max(y_min, 0)
    y_max = min(y_max, HEIGHT - 1)

    # percorrer as linhas horizontais
    for y in range(y_min, y_max + 1):
        lista = []

        # percorrer as arestas do triangulo
        for i in range(len(pontos)):
            atual = pontos[i]
            prox = pontos[(i + 1) % len(pontos)]

            N_atual = normais[i]
            N_prox = normais[(i + 1) % len(normais)]

            if atual[1] < prox[1]:
                p1, p2 = atual, prox
                N1, N2 = N_atual, N_prox
            else:
                p1, p2 = prox, atual
                N1, N2 = N_prox, N_atual

            if p1[1] == p2[1]:
                continue

            Ty = p2[1] - p1[1]
            Tx = (p2[0] - p1[0]) / Ty
            Tz = (p2[2] - p1[2]) / Ty

            TN = escalar(sub(N2, N1), 1 / Ty)

            inicio = max(p1[1], y_min)
            fim = min(p2[1], y_max + 1)

            x = p1[0] + (y - p1[1]) * Tx
            z = p1[2] + (y - p1[1]) * Tz
            N = soma(N1, escalar(TN, y - p1[1]))

            if inicio <= y < fim:
                lista.append((x, z, N))

        # ordenar cruzamentos pelo x
        lista.sort(key=lambda p: p[0])

        # preencher intervalos entre pares
        for j in range(0, len(lista) - 1, 2):
            esq = lista[j]
            dir = lista[j + 1]

            x_esq, z_esq, N_esq = esq
            x_dir, z_dir, N_dir = dir

            x_ini = math.ceil(x_esq)
            x_fim = math.floor(x_dir)

            Tz_span = 0.0
            TN_span = Vec3d(0, 0, 0)

            if x_dir != x_esq:
                Tz_span = (z_dir - z_esq) / (x_dir - x_esq)
                TN_span = escalar(sub(N_dir, N_esq), 1 / (x_dir - x_esq))

            for x in range(x_ini, x_fim + 1):
                z = z_esq + (x - x_esq) * Tz_span
                N = soma(N_esq, escalar(TN_span, x - x_esq))

                if 0 <= x < WIDTH and 0 <= y < HEIGHT and z < z_buf[y, x]:
                    # normalizar a normal interpolada
                    N = normalizar(N)

                    # calcular a iluminacao para o pixel
                    P = Vec3d(x, y, z)
                    cor = iluminacao(P, N, luz, S, ka, kd, ks, n, ila, il)

                    z_buf[y, x] = z
                    cor_buf[y, x] = para_255(cor)
