# buffers e fillpoly

import numpy as np
import math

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