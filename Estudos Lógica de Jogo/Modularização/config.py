# Constantes globais do jogo (tela, física, tamanhos, pontuação)
from cores import ROXO, VERMELHO_ESCURO

# Constantes da tela
WIDTH = 1280
HEIGHT = 720
FPS = 60

# Limites e comportamentos do mundo
CHAO_Y = HEIGHT - 125
GRAVIDADE = 0.8

# Jogador (raio, pois ele é desenhado como esfera/elipse)
TAM_JOGADOR_X = 50
TAM_JOGADOR_Y = 50
COR_JOGADOR = ROXO
FORCA_PULO = -23
MAX_QUEDA = 1000

# Inimigo
TAM_INIMIGO_X = 50
TAM_INIMIGO_Y = 70
COR_INIMIGO = VERMELHO_ESCURO
VELOCIDADE_X_INICIAL = -10

# Ativação dos colliders
COLLIDERS = False

# Sol / Lua
RAIO_SOL = 50
VEL_SOL_X = -5
SOL_Y_BASE = 250
SOL_Y_TOPO = 100

# Pontuação e dificuldade
MULTIPLICADOR_INICIAL = 1
INCREMENTO_MULTIPLICADOR = 2.5
TEMPO_THRESHOLD = 5     # segundos para aumentar o multiplicador
INTERVALO_PONTOS = 0.1  # segundos para somar ponto