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
VELOCIDADE_X_INICIAL = -10
VELOCIDADE_X = VELOCIDADE_X_INICIAL

# Ativação ou não dos colliders
COLLIDERS = True

# Comportamento do Sol / Lua
RAIO_SOL = 50
VEL_SOL_X = -5
SOL_Y_BASE = 250
SOL_Y_TOPO = 100

# Comportamento da pontuação
MULTIPLICADOR_INICIAL = 1
INCREMENTO_MULTIPLICADOR = 2.5
TEMPO_THRESHOLD = 5   # segundos para aumentar o multiplicador
INTERVALO_PONTOS = 0.1 # segundos para somar ponto

# ============================================================ 
class Jogador:
    def __init__(self):
        largura = TAM_JOGADOR_X * 2
        altura = TAM_JOGADOR_Y * 2

        self.rect = pygame.Rect(100, CHAO_Y - altura, largura, altura)

        self.vel_y = 0
        self.no_chao = True
        self.vivo = True

        self.collider_ativo = COLLIDERS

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
    def __init__(self, tam_x, tam_y):
        largura = tam_x * 2
        altura = tam_y * 2

        self.rect = pygame.Rect(WIDTH - 200, CHAO_Y - altura, largura, altura)
        self.collider_ativo = COLLIDERS
        self.reset()

    def reset(self):
        self.rect.right = WIDTH    # Volta para a cena pela direita 
        self.rect.bottom = CHAO_Y  # Volta na altura do chon

        self.vel_y = 0
        self.no_chao = True
        self.vivo = True
        self.selecionado = True
        self.vel_x = VELOCIDADE_X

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
                self.selecionado = False

    def draw(self):
        # Desenha o jogadô baseado na posição do self.rect
        pygame.draw.rect(screen, COR_INIMIGO, self.rect, 0, 25)

        if self.collider_ativo:
            # Desenha os colliders
            pygame.draw.rect(screen, PRETO, self.rect, 2)


class Sol:
    def __init__(self, cor):
        self.cor = cor

        self.xv = WIDTH / 2
        self.yv = SOL_Y_TOPO
        self.a = (SOL_Y_BASE - SOL_Y_TOPO) / (WIDTH / 2 + RAIO_SOL) ** 2

        self.reset()

    def reset(self):
        self.centro = pygame.Vector2(WIDTH + RAIO_SOL, SOL_Y_BASE)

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


class Score:

    def __init__(self, fonte, pos, cor=BRANCO):
        self.fonte = fonte
        self.pos = pos
        self.cor = cor
        self.high_score = 0.0
        self.reset()

    def reset(self):
        self.pontos = 0.0
        self.multiplicador = MULTIPLICADOR_INICIAL
        self.tempo_ponto = 0.0
        self.tempo_threshold = 0.0

    def update(self, dt):
        # dt é a variação do tempo des do ultimo frame
        self.tempo_ponto += dt
        self.tempo_threshold += dt

        if self.tempo_ponto >= INTERVALO_PONTOS:
            self.tempo_ponto -= INTERVALO_PONTOS
            self.pontos += 1 * self.multiplicador

            if self.pontos > self.high_score:
                self.high_score = self.pontos
        
        if self.tempo_threshold >= TEMPO_THRESHOLD:
            self.tempo_threshold -= TEMPO_THRESHOLD
            self.multiplicador += INCREMENTO_MULTIPLICADOR
            aumenta_vel_inimigos()
        
    def draw(self):
        # :06d formata o inteiro com 6 dígitos preenchidos com zero (000000)
        texto = f'HI {int(self.high_score):06d} | Pontuação: {int(self.pontos):06d} (x{self.multiplicador:.1f})'
        desenhar_texto(texto, self.fonte, self.pos, self.cor, alinhamento='direita')

def desenhar_texto(texto, fonte, pos, cor=BRANCO, alinhamento = 'esquerda'):
    # True deixa as letras suaves
    superficie = fonte.render(str(texto), True, cor)

    if alinhamento == "centro":
        rect = superficie.get_rect(center=pos)
    elif alinhamento == "direita":
        rect = superficie.get_rect(topright=pos)
    else:
        rect = superficie.get_rect(topleft=pos)

    screen.blit(superficie, rect)

def aumenta_vel_inimigos():
    global VELOCIDADE_X
    VELOCIDADE_X -= INCREMENTO_MULTIPLICADOR

def reiniciar_jogo():
    global JOGADOR, IDX_INIMIGO, IDX_ASTRO, VELOCIDADE_X

    VELOCIDADE_X = VELOCIDADE_X_INICIAL
    JOGADOR = Jogador()

    IDX_INIMIGO = random.randint(0, len(INIMIGO) - 1)
    INIMIGO[IDX_INIMIGO].reset()

    IDX_ASTRO = 0
    ASTROS[IDX_ASTRO].reset()

    SCORE.reset()

# Cria a tela do jogo e define o relogio
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Define o título da janela
pygame.display.set_caption('Cenário')

# Define os inimigos e jogador
INIMIGO = [
    Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y),
    Inimigo(TAM_INIMIGO_X + 25, TAM_INIMIGO_Y),
    Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y + 25),
    Inimigo(TAM_INIMIGO_X - 25, TAM_INIMIGO_Y),
    Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y - 25),
    Inimigo(TAM_INIMIGO_X + 25, TAM_INIMIGO_Y + 25),
    Inimigo(TAM_INIMIGO_X - 25, TAM_INIMIGO_Y - 25),
]

JOGADOR = Jogador()

# Apresenta o conteúdo desenhado na screen
pygame.display.flip()

# Cria o overlay para escurecer a tela
overlay_morte = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
# RGBA -> A é a opacidade
overlay_morte.fill((150, 0, 0, 140))

# Escolhe qual inimigo inicia criado
IDX_INIMIGO = random.randint(0, len(INIMIGO) - 1)

ASTROS = [
    Sol(AMARELO),
    Sol(CINZA),
]
IDX_ASTRO = 0

FONTE_SCORE = pygame.font.SysFont("consolas", 32, bold=True) # Fonte monoespaçada
SCORE = Score(FONTE_SCORE, (WIDTH - 20, 20))

dt = 0

# Rodar até apertar o botão de fechar
running = True
while running:
    # 1. Eventos
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if JOGADOR.vivo:
                    JOGADOR.jump()

                else:
                    reiniciar_jogo()

    # 2 att do jogador
    JOGADOR.update(INIMIGO[IDX_INIMIGO])

    if INIMIGO[IDX_INIMIGO].selecionado:
        # 2. ATT do Inimigo
        INIMIGO[IDX_INIMIGO].update()
    else:
        IDX_INIMIGO = random.randint(0, len(INIMIGO) - 1)

        # Reseta o inimigo para não ficar "lixo" -> depois de esgotar a lista de inimigos
        # ele simplemente para de gerar se não resetar
        INIMIGO[IDX_INIMIGO].reset()

    if JOGADOR.vivo:

        SCORE.update(dt)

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

    # 3.2 Desenha o astro (Sol / Lua) atrás do chão
    ASTROS[IDX_ASTRO].draw()

    # 3.3 Desenha o chão
    pygame.draw.rect(screen, VERDE, (0, HEIGHT - 100, WIDTH, 100))
    pygame.draw.rect(screen, VERDE_ESCURO, (0, CHAO_Y - 25, WIDTH, 50))

    # 3.4 Desenha o jogador e o inimigo
    JOGADOR.draw()
    INIMIGO[IDX_INIMIGO].draw()

    SCORE.draw()

    if not JOGADOR.vivo:
        #.blit "cola" o overlay em cima da tela
        screen.blit(overlay_morte, (0, 0))



    # Atualiza a tela e a 60 FPS
    pygame.display.flip()
    dt = clock.tick(60) / 1000
