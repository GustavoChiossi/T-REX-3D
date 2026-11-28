import pygame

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
FORCA_PULO = -20
MAX_QUEDA = 14

TAM_INIMIGO_X = 50
TAM_INIMIGO_Y = 70
COR_INIMIGO = VERMELHO_ESCURO

# Comportamento do Inimigo
VELOCIDADE_X = -10

# ============================================================

class Jogador:
    def __init__(self, collider_ativo = False):
        largura = TAM_JOGADOR_X * 2
        altura = TAM_JOGADOR_Y * 2

        self.rect = pygame.Rect(100, CHAO_Y - altura, largura, altura)

        self.vel_y = 0
        self.no_chao = True
        self.vivo = True

        self.collider_ativo = collider_ativo

    def __del__ (self):
        self.vivo = False

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False
    
    def checar_colisao(self, inimigo):
        return self.rect.colliderect(inimigo.rect)

    def update(self, inimigo):
        if self.vivo:
            # Aplica a gravidade considerando a vel maxima de queda
            self.vel_y = min(self.vel_y + GRAVIDADE, MAX_QUEDA)
            self.rect.y += self.vel_y

            # Colisão com o chao
            if self.rect.bottom >= CHAO_Y:
                self.rect.bottom = CHAO_Y 
                self.vel_y = 0
                self.no_chao = True
            
            # Cehca colisão
            if (self.checar_colisao(inimigo)):
                self.vivo = False
                del self
                inimigo.vivo = False
                del inimigo

   
    def draw(self):
        # Desenha o jogadô baseado na posição do self.rect
        pygame.draw.ellipse(screen, COR_JOGADOR, self.rect)

        if self.collider_ativo:
            # Desenha os colliders
            pygame.draw.rect(screen, PRETO, self.rect, 2)

class Inimigo:
    def __init__(self, collider_ativo = False):
        largura = TAM_INIMIGO_X * 2
        altura = TAM_INIMIGO_Y * 2

        self.rect = pygame.Rect(WIDTH - 200, CHAO_Y - altura, largura, altura)

        self.vel_y = 0
        self.no_chao = True
        self.vivo = True
        self.vel_x = VELOCIDADE_X

        self.collider_ativo = collider_ativo
    
    def __del__(self):
        self.vivo = False

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False
    
    def update(self):
        if self.vivo:
            # Aplica a gravidade considerando a vel maxima de queda
            self.vel_y = min(self.vel_y + GRAVIDADE, MAX_QUEDA)
            self.rect.y += self.vel_y
            self.rect.x += self.vel_x


            # Colisão com o chao
            if self.rect.bottom >= CHAO_Y:
                self.rect.bottom = CHAO_Y 
                self.vel_y = 0
                self.no_chao = True

            # Saindo do mundo 
            if self.rect.right <= 0:
                self.rect.right = WIDTH

    def draw(self):
        # Desenha o jogadô baseado na posição do self.rect
        pygame.draw.rect(screen, COR_INIMIGO, self.rect, 0, 25)

        if self.collider_ativo:
            # Desenha os colliders
            pygame.draw.rect(screen, PRETO, self.rect, 2)

# Cria a tela do jogo e define o relogio
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Define o título da janela
pygame.display.set_caption('Cenário')

# Desenho da esfera (personagem)
JOGADOR = Jogador(True)

INIMIGO = Inimigo(True)

# Apresenta o conteúdo desenhado na screen
pygame.display.flip()

# Cria o overlay para escurecer a tela
overlay_morte = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
# RGBA -> A é a opacidade
overlay_morte.fill((150, 0, 0, 140))

# Rodar até apertar o botão de fechar
running = True
while running:
    # 1. Eventos
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                JOGADOR.jump()

    # 2. ATT do jogadô e Inimigo
    JOGADOR.update(INIMIGO)

    INIMIGO.update()

    # 3. Desenhos

    # 3.1 Desenha o céu
    screen.fill(AZUL_CLARO)

    # 3.2 Desenha o chão 
    pygame.draw.rect(screen, VERDE, (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.rect(screen, VERDE_ESCURO, (0, CHAO_Y - 25, WIDTH, 50))

    # 3.3 Desenha o jogadô
    JOGADOR.draw()

    INIMIGO.draw()

    if not JOGADOR.vivo:
        #.blit "cola" o overlay em cima da tela
        screen.blit(overlay_morte, (0, 0))

    # Atualiza a tela e a 60 FPS
    pygame.display.flip()
    clock.tick(60)
