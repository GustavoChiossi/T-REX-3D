# janela pygame, jogador, sol (fonte de luz) e cenario

import pygame
import math
from raster import *

pygame.init()

WIDTH = 1280
HEIGHT = 720
CHAO_Y = HEIGHT - 125
TAM_JOGADOR_X = 100
TAM_JOGADOR_Y = 100
POS_SOL = (WIDTH - 50, 50, 300)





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

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('Cenário estático')
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # desenha cenario
    screen.fill((51, 153, 255))
    pygame.draw.rect(screen, (0, 255, 0), (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.rect(screen, (0, 153, 0), (0, CHAO_Y - 25, WIDTH, 50))
    
    # limpa buffers do raster
    limpar()
    
    # desenha o jogador (esfera) com rasterizacao
    centro = JOGADOR.get_centro()
    vertices = gerar_esfera(centro, RAIO, ANEIS, FATIAS)
    
    for tri in triangulos:
        pts = [srt(vertices[k]) for k in tri]
        fillpoly(pts, (128, 0, 128))

    # desenha o sol 3d com rasterizacao
    vertices_sol = gerar_esfera(POS_SOL, 30, ANEIS, FATIAS)
    for tri in triangulos:
        pts = [srt(vertices_sol[k]) for k in tri]
        fillpoly(pts, (255, 255, 0))

    # converte buffer numpy p superficie pygame
    superficie = pygame.surfarray.make_surface(cor_buf.swapaxes(0, 1))
    
    superficie.set_colorkey(FUNDO)  # define a cor de fundo como transparente
    
    # desenha raster por cima do cenario
    screen.blit(superficie, (0, 0))
    
    pygame.display.flip()