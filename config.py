"""Constantes globais do T-Rex Game 3D (tela, câmera ortográfica, física, ciclo e pontuação)."""

import math

from alvyray import vmul, vsub

# Tela
WIDTH = 1280
HEIGHT = 720
FPS = 60

# Câmera fixa (projeção ortográfica em vista frontal com leve inclinação para ver o terreno)
ANGULO_CAMERA = math.radians(12)
PONTO_FOCAL = (0.0, 5.0, 0.0)
DIST_OBSERVADOR = 50.0
_DIR_OLHAR = (0.0, -math.sin(ANGULO_CAMERA), -math.cos(ANGULO_CAMERA))
OBSERVADOR = vsub(PONTO_FOCAL, vmul(_DIR_OLHAR, DIST_OBSERVADOR))
JANELA_SU = 16.0
JANELA_SV = JANELA_SU * HEIGHT / WIDTH
PERTO_N = 10.0
LONGE_F = 130.0

# Mundo (SRU): plano y = 0 representa o terreno
GRAVIDADE = 70.0
FORCA_PULO = 27.7
TEMPO_VOO = 2.0 * FORCA_PULO / GRAVIDADE

# Jogador (cubo 3D na região esquerda)
TAM_JOGADOR = 2.0
POS_X_JOGADOR = -10.0

# Inimigos ("cactos" esféricos facetados que rolam e quicam)
RAIOS_INIMIGO = [0.85, 1.0, 1.15, 1.30]
SUBDIVISOES_ESFERA = 0  # icosaedro (20 faces triangulares)
GRAVIDADE_ESFERA = 40.0
ALTURA_QUIQUE = (0.35, 1.0)
CHANCE_QUICAR = 0.75
X_SPAWN = 19.5
VELOCIDADE_X_INICIAL = 14.0
VELOCIDADE_MAX = 28.0
INCREMENTO_VELOCIDADE = 1.5

# Ciclo Dia/Noite (Sol e Lua em trajetória parabólica 3D, muito mais lenta que obstáculos)
X_BORDA_ASTRO = 20.0
Y_BASE_ASTRO = 3.2
Y_TOPO_ASTRO = 14.0
Z_ASTRO = 12.0
RAIO_ASTRO = 1.3
VEL_ASTRO_X = 1.25
PROGRESSO_INICIAL_ASTRO = 0.25

# Terreno 3D em ladrilhos
TERRENO_X = 26.0
TERRENO_Z_FRENTE = 6.0
TERRENO_Z_FUNDO = -10.0
TERRENO_ESPESSURA = 6.0
TILE = 2.0

# Cactos 3D decorativos no fundo (x, z, sx, sy, sz, rot_y) em diferentes escalas
CACTOS_FUNDO = [
    (-13.5, -4.5, 0.75, 0.70, 0.75, 0.25),
    (-7.2, -7.8, 1.25, 1.30, 1.25, -0.30),
    (-1.0, -5.2, 0.90, 0.95, 0.90, 0.15),
    (4.8, -8.4, 1.35, 1.40, 1.35, -0.20),
    (10.2, -4.2, 0.65, 0.68, 0.65, 0.35),
    (14.0, -6.8, 1.10, 1.15, 1.10, -0.35),
]

# Pontuação e progressão de dificuldade
MULTIPLICADOR_INICIAL = 1.0
INCREMENTO_MULTIPLICADOR = 0.5
TEMPO_THRESHOLD = 8.0
INTERVALO_PONTOS = 0.1
BONUS_OBSTACULO = 10

# Depuração e sombreamento
COLLIDERS_INICIAL = False
ARESTAS_INICIAL = False
MODOS_SOMBREAMENTO = ["Constante", "Gouraud", "Phong"]
