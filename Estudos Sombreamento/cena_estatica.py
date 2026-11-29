# janela pygame, jogador, sol (fonte de luz) e cenario

import pygame
import math
from raster import *
from sombreamento import *
from vec3d import *

pygame.init()

WIDTH = 1280
HEIGHT = 720
CHAO_Y = HEIGHT - 125
TAM_JOGADOR_X = 100
TAM_JOGADOR_Y = 100
POS_SOL = (WIDTH - 800, 50, -300)

class Jogador:
    def __init__(self):
        largura = TAM_JOGADOR_X
        altura = TAM_JOGADOR_Y
        self.rect = pygame.Rect((WIDTH // 2 - largura // 2, CHAO_Y - altura, largura, altura))
        self.vel_y = 0
        self.no_chao = True

    def get_centro(self):
        return (self.rect.centerx, self.rect.centery, 0)

JOGADOR = Jogador()

def gerar_esfera(centro, RAIO, ANEIS, FATIAS):
    vertices = []
    for i in range(ANEIS + 1):
        fi = math.pi * i / ANEIS                # vai de 0 (topo) ate pi (base)
        for j in range(FATIAS):
            teta = 2 * math.pi * j / FATIAS     # vai de 0 ate quase 2*pi
            x = centro[0] + RAIO * math.sin(fi) * math.cos(teta)
            y = centro[1] - RAIO * math.cos(fi) # topo = y menor
            z = centro[2] + RAIO * math.sin(fi) * math.sin(teta)
            vertices.append((x, y, z))
    return vertices

def gerar_triangulos(ANEIS, FATIAS):
    triangulos = []
    for i in range(ANEIS):
        for j in range(FATIAS):
            a = i * FATIAS + j
            b = i * FATIAS + (j + 1) % FATIAS
            c = (i + 1) * FATIAS + j
            d = (i + 1) * FATIAS + (j + 1) % FATIAS
            triangulos.append((a, c, b))
            triangulos.append((b, c, d))
    return triangulos

# gerar geometria da esfera
RAIO = 50
ANEIS = 20
FATIAS = 30
triangulos = gerar_triangulos(ANEIS, FATIAS)

# converter vertices da esfera para Vec3d
centro = JOGADOR.get_centro()
vertices = gerar_esfera(centro, RAIO, ANEIS, FATIAS)
vertices = [Vec3d(x, y, z) for x, y, z in vertices]

# parametros da iluminacao
luz = Vec3d(*POS_SOL)
S = Vec3d(0, 0, -1)  # direcao da camera

# para esfera na cor roxa (128, 0, 128)
ka  = (0.3, 0.0, 0.3)
kd  = (0.5, 0.0, 0.5)
ks  = (0.3, 0.3, 0.3)
n = 40
ila = (100, 100, 100)
il  = (255, 255, 255)

# calcular normais dos vertices para o gouraud
normais = normal_vertice(vertices, triangulos)

# modos de sombreamento
modos = ["constante", "gouraud", "phong"]
modo = "constante"

# calcular cores conforme o modo selecionado
def calcular_cores():
    if modo == "constante":
        return cores_constante(vertices, triangulos, luz, S, ka, kd, ks, n, ila, il)

    elif modo == "gouraud":
        return cores_gouraud(vertices, triangulos, normais, luz, S, ka, kd, ks, n, ila, il)

    # phong calcula durante a rasterizacao, pixel por pixel
    elif modo == "phong":
        return None

cores = calcular_cores()

# configuracao do botao de sombreamento
fonte = pygame.font.SysFont(None, 28)
botao_rect = pygame.Rect(WIDTH - 220, 15, 200, 40)

def trocar_modo():
    global modo, cores

    indice = modos.index(modo)
    modo = modos[(indice + 1) % len(modos)]

    cores = calcular_cores()

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('Cenário estático')
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_c:
                modo = "constante"
                cores = calcular_cores()

            elif event.key == pygame.K_g:
                modo = "gouraud"
                cores = calcular_cores()

            elif event.key == pygame.K_p:
                modo = "phong"
                cores = calcular_cores()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and botao_rect.collidepoint(event.pos):
                trocar_modo()

    # desenha cenario
    screen.fill((51, 153, 255))
    pygame.draw.rect(screen, (0, 255, 0), (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.rect(screen, (0, 153, 0), (0, CHAO_Y - 25, WIDTH, 50))

    # limpa buffers do raster
    limpar()

    # desenha o jogador conforme o modo de sombreamento
    centro = JOGADOR.get_centro()
    vertices_tela = gerar_esfera(centro, RAIO, ANEIS, FATIAS)

    # converter vertices para Vec3d para os calculos de iluminacao
    vertices = [Vec3d(x, y, z) for x, y, z in vertices_tela]

    if modo == "phong":
        for tri in triangulos:
            a, b, c = tri
            N = normal_face(vertices[a], vertices[b], vertices[c])

            if prod_escalar(N, S) <= 0:
                continue

            pts = [srt(vertices_tela[k]) for k in tri]
            normais_tri = [normais[k] for k in tri]

            fillpoly_phong(pts, normais_tri, luz, S, ka, kd, ks, n, ila, il)

    else:
        for tri, cor in zip(triangulos, cores):
            if cor is None:
                continue

            pts = [srt(vertices_tela[k]) for k in tri]
            if modo == "constante":
                fillpoly(pts, cor)
            elif modo == "gouraud":
                fillpoly_gouraud(pts, cor)

    # desenha o sol
    vertices_sol = gerar_esfera(POS_SOL, 30, ANEIS, FATIAS)
    for tri in triangulos:
        pts = [srt(vertices_sol[k]) for k in tri]
        fillpoly(pts, (255, 255, 0))

    # converte buffer numpy p superficie pygame
    superficie = pygame.surfarray.make_surface(cor_buf.swapaxes(0, 1))

    superficie.set_colorkey(FUNDO)  # define a cor de fundo como transparente

    # desenha raster por cima do cenario
    screen.blit(superficie, (0, 0))

    # desenha o botao de troca de sombreamento
    pygame.draw.rect(screen, (40, 40, 40), botao_rect)
    pygame.draw.rect(screen, (255, 255, 255), botao_rect, 2)

    texto_botao = fonte.render("sombreamento", True, (255, 255, 255))
    screen.blit(texto_botao, (botao_rect.x + 30, botao_rect.y + 10))

    # mostra o modo atual
    texto_modo = fonte.render(f"modo: {modo}", True, (255, 255, 255))
    screen.blit(texto_modo, (20, 20))

    pygame.display.flip()
