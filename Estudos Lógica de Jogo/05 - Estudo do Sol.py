import pygame
import random

# inicializa o pygame
pygame.init()

# ============================================================
# CORES
# ============================================================

BRANCO = (255, 255, 255) 
PRETO = (0, 0, 0)
AZUL = (0, 122, 204)
AZUL_CLARO = (51, 153, 255)
AZUL_ESCURO = (0, 82, 138)
VERMELHO = (255, 0, 0)
VERMELHO_CLARO = (255, 102, 102)
VERMELHO_ESCURO = (153, 0, 0)
VERDE = (0, 255, 0)
VERDE_CLARO = (102, 255, 102)
VERDE_ESCURO = (0, 153, 0)
AMARELO = (255, 255, 0)
AMARELO_CLARO = (255, 255, 153)
AMARELO_ESCURO = (204, 204, 0)
ROXO = (128, 0, 128)
ROXO_CLARO = (178, 102, 255)
ROXO_ESCURO = (77, 0, 77)
LARANJA = (255, 165, 0)
LARANJA_CLARO = (255, 200, 102)
LARANJA_ESCURO = (204, 102, 0)
CINZA = (128, 128, 128)
CINZA_CLARO = (192, 192, 192)
CINZA_ESCURO = (64, 64, 64)

# ============================================================
# VARIÁVEIS GLOBAIS
# ============================================================
# Constantes da tela
WIDTH = 1280
HEIGHT = 720

# Limites e comportamentos do mundo
CHAO_Y = HEIGHT - 125
GRAVIDADE = 0.8

# Tamanho do jogador (raio - pq ele é uma esfera)
TAM_JOGADOR_X = 50
TAM_JOGADOR_Y = 50
COR_JOGADOR = ROXO

# Comportamento do jogador
FORCA_PULO = -23
MAX_QUEDA = 1000

TAM_INIMIGO_X = 50
TAM_INIMIGO_Y = 70
COR_INIMIGO = VERMELHO_ESCURO

# Comportamento do Inimigo
VELOCIDADE_X = -10

# Ativação ou não dos colliders
COLLIDERS = True

RAIO_SOL = 50

VEL_SOL_X = -10

SOL_Y_BASE = CHAO_Y
SOL_Y_TOPO = 100

# ============================================================ 
class Sol:
    def __init__(self, cor):
        self.cor = cor

        self.xv = WIDTH/2
        self.yv = SOL_Y_TOPO
        self.a = (SOL_Y_BASE - SOL_Y_TOPO) / (WIDTH / 2 + RAIO_SOL) ** 2

        self.reset()
    
    def reset(self):
        self.centro = pygame.Vector2(WIDTH + RAIO_SOL, 350)

        self.vel_x = VEL_SOL_X
        self.selecionado = True
        
    def update(self):
        self.centro.x += self.vel_x
        self.centro.y = self.a * (self.centro.x - self.xv) ** 2 + self.yv
        
        # Saindo do mundo
        if self.centro.x <= -RAIO_SOL:
            self.selecionado = False

    def draw(self):
        pygame.draw.circle(screen, self.cor, self.centro, RAIO_SOL)


# Cria a tela do jogo e define o relogio
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Define o título da janela
pygame.display.set_caption('Cenário')

# Define os inimigos e jogador
ASTROS = [Sol (AMARELO),
          Sol (CINZA)]

IDX_ASTRO = 0

# Apresenta o conteúdo desenhado na screen
pygame.display.flip()


# Rodar até apertar o botão de fechar
running = True
while running:
    # 1. Eventos
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    if ASTROS[IDX_ASTRO].selecionado:
        ASTROS[IDX_ASTRO].update()
    
    else:
        IDX_ASTRO = (IDX_ASTRO + 1) % 2

        ASTROS[IDX_ASTRO].reset()


    # 3. Desenhos

    # 3.1 Desenha o céu
    if IDX_ASTRO == 0:
        screen.fill(AZUL_CLARO)
    else:
        screen.fill(AZUL_ESCURO)

    # 3.2 Desenha o chão 
    pygame.draw.rect(screen, VERDE, (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.rect(screen, VERDE_ESCURO, (0, CHAO_Y - 25, WIDTH, 50))

    ASTROS[IDX_ASTRO].draw()

    # Atualiza a tela e a 60 FPS
    pygame.display.flip()
    clock.tick(60)
