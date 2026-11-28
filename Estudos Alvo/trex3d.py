"""
trex3d.py - T-Rex Game 3D (Trabalho 2 de Computação Gráfica - UNIOESTE 2026)

Cubo (T-Rex) pula esferas facetadas que rolam e quicam, sob um Sol que cruza o
céu e serve de fonte de luz. Toda a geometria passa pelo pipeline de
Alvy Ray Smith (arquivo alvyray.py), da mesma forma que na planilha AlvoRaio.xlsx.

CONTROLES
    ESPAÇO  começa / pula / reinicia
    C       mostra / esconde os colliders
    F       mostra / esconde as arestas das faces
    ESC     sai

Para rodar:   python trex3d.py        (precisa de:  pip install pygame)
"""

import math
import random
import sys

import pygame

from alvyray import (Visualizacao, PERTO, LONGE,
                     vsub, vadd, vmul, vdot, vcross, vnormalizar,
                     mat_mul_varias, mat_escala, mat_rotacao_z,
                     mat_translacao, vec_mat)

pygame.init()

# ============================================================
# CORES
# ============================================================
BRANCO = (255, 255, 255)
PRETO = (0, 0, 0)
AZUL_CLARO = (51, 153, 255)
VERMELHO_ESCURO = (153, 0, 0)
VERDE_ESCURO = (0, 153, 0)
AMARELO = (255, 255, 0)
CINZA_ESCURO = (64, 64, 64)

# ============================================================
# VARIÁVEIS GLOBAIS
# ============================================================
# Constantes da tela
WIDTH = 1280
HEIGHT = 720
FPS = 60

# ---------------- Mundo (SRU): x -> direita, y -> cima, z -> para o observador
# O terreno é o plano y = 0.
GRAVIDADE = 70.0              # gravidade do cubo (unidades/s²)
FORCA_PULO = 27.7             # v0 do pulo -> altura = v0²/(2g) ≈ 5.5 u,  voo ≈ 0.8 s

# Jogador (cubo)
TAM_JOGADOR = 2.0             # aresta do cubo
POS_X_JOGADOR = -10.0         # fica na região esquerda da tela
COR_JOGADOR = (135, 150, 190)

# Inimigos (esferas facetadas)
RAIOS_INIMIGO = [0.8, 1.0, 1.0, 1.25]   # raios possíveis (sorteados)
SUBDIVISOES_ESFERA = 0        # 0 = icosaedro (20 faces)  1 = 80 faces  2 = 320 faces
COR_INIMIGO = (85, 165, 60)
GRAVIDADE_ESFERA = 40.0       # gravidade das quicadas (mais "leve" que a do cubo)
ALTURA_QUIQUE = (0.0, 0.9)    # altura da quicada sorteada entre esses valores
CHANCE_QUICAR = 0.7           # chance de uma esfera quicar (senão só rola)
X_SPAWN = 19.0                # nasce logo além da borda direita da tela

# Comportamento do Inimigo
VELOCIDADE_X = 14.0           # velocidade inicial (unidades/s) -> vai para a esquerda
VELOCIDADE_MAX = 28.0
ACELERACAO = 0.2              # ganho de velocidade por segundo de jogo
TEMPO_VOO = 2 * FORCA_PULO / GRAVIDADE

# Sol
DURACAO_DIA = 80.0            # segundos para cruzar o céu (≈ 25x mais lento que os inimigos)
PROGRESSO_INICIAL = 0.30      # começa no alto, à direita
RAIO_SOL = 1.3
Z_SOL = 16.0                  # na frente do cenário, para iluminar as faces voltadas ao observador

# Terreno
TERRENO_X = 26.0              # metade da largura
TERRENO_Z_FRENTE = 6.0
TERRENO_Z_FUNDO = -10.0
TERRENO_ESPESSURA = 6.0
TILE = 2.0                    # tamanho de cada ladrilho (varia a iluminação ao longo do chão)

# Ativação ou não dos colliders (tecla C)
COLLIDERS = False
ARESTAS = False

# ---------------- Câmera (fixa) ----------------
ANGULO_CAMERA = math.radians(12)           # leve inclinação para ver o chão
PONTO_FOCAL = (0.0, 5.0, 0.0)
DIST_OBSERVADOR = 50.0
_dir_olhar = (0.0, -math.sin(ANGULO_CAMERA), -math.cos(ANGULO_CAMERA))
OBSERVADOR = vsub(PONTO_FOCAL, vmul(_dir_olhar, DIST_OBSERVADOR))

JANELA_SU = 16.0                           # meias-dimensões da janela (razão 16:9)
JANELA_SV = JANELA_SU * HEIGHT / WIDTH
PERTO_N = 10.0
LONGE_F = 130.0


# ============================================================
# MALHAS (modelo)
# ============================================================
def malha_cubo():
    """Cubo unitário [-1,1]³: 8 vértices e 6 faces quadradas."""
    verts = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
             (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4),
             (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]
    return [tuple(map(float, v)) for v in verts], faces


def malha_esfera(subdivisoes=0):
    """Esfera unitária aproximada por faces triangulares (icosaedro subdividido)."""
    t = (1.0 + math.sqrt(5.0)) / 2.0
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
             (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    verts = [vnormalizar(v) for v in verts]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
             (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
             (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]

    for _ in range(subdivisoes):
        cache = {}

        def ponto_medio(a, b):
            chave = (min(a, b), max(a, b))
            if chave not in cache:
                m = vnormalizar(vmul(vadd(verts[a], verts[b]), 0.5))
                verts.append(m)
                cache[chave] = len(verts) - 1
            return cache[chave]

        novas = []
        for a, b, c in faces:
            ab, bc, ca = ponto_medio(a, b), ponto_medio(b, c), ponto_medio(c, a)
            novas += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = novas
    return verts, faces


MALHA_CUBO = malha_cubo()
MALHA_ESFERA = malha_esfera(SUBDIVISOES_ESFERA)
MALHA_SOL = malha_esfera(2)


# ============================================================
# MATERIAIS E ILUMINAÇÃO (sombreamento constante / flat)
# ============================================================
class Material:
    def __init__(self, cor, ka=0.30, kd=0.75, ks=0.0, brilho=20, emissivo=False):
        self.cor = cor
        self.ka = ka          # ambiente
        self.kd = kd          # difusa
        self.ks = ks          # especular
        self.brilho = brilho  # expoente de Phong
        self.emissivo = emissivo


MAT_CUBO = Material(COR_JOGADOR, ka=0.42, kd=0.70, ks=0.15, brilho=10)
MAT_ESFERA = Material(COR_INIMIGO, ka=0.38, kd=0.70, ks=0.55, brilho=18)
MAT_SOL = Material((255, 225, 40), emissivo=True)
MAT_CHAO = Material((245, 195, 115), ka=0.50, kd=0.60)
MAT_CHAO_FRENTE = Material((150, 100, 65), ka=0.50, kd=0.60)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_cor(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def iluminar(centro, normal, mat, luz, dir_olho):
    """
    Cor ÚNICA da face (flat shading) - modelo de Phong avaliado no centro da face:
        I = ka·amb  +  kd·max(0, N·L)  +  ks·max(0, R·V)^n
    A luz é pontual e está na posição do Sol.
    """
    L = vnormalizar(vsub(luz["pos"], centro))
    nl = vdot(normal, L)
    difusa = nl if nl > 0.0 else 0.0

    espec = 0.0
    if difusa > 0.0 and mat.ks > 0.0:
        R = vsub(vmul(normal, 2.0 * nl), L)              # raio refletido
        rv = vdot(R, dir_olho)
        if rv > 0.0:
            espec = rv ** mat.brilho

    lr, lg, lb = luz["cor"]
    inten = luz["intensidade"]
    amb = luz["ambiente"]
    cor = []
    for i, lc in enumerate((lr, lg, lb)):
        v = mat.cor[i] * (mat.ka * amb + mat.kd * difusa * inten * lc) \
            + 255.0 * mat.ks * espec * inten * lc
        cor.append(0 if v < 0 else (255 if v > 255 else int(v)))
    return tuple(cor)


# ============================================================
# PROCESSAMENTO DE UMA MALHA NO PIPELINE
# ============================================================
def processar_malha(visao, luz, verts_mundo, faces, centro_obj, mat, saida):
    """
    Para cada face: normal -> back-face culling -> projeção (pipeline) ->
    recorte -> iluminação -> adiciona à lista de desenho (algoritmo do pintor).
    """
    pts = visao.projetar_lista(verts_mundo)         # p·N [·P ÷w] ·S  de cada vértice
    dir_olho = visao.direcao_para_olho()     # ortográfica: a mesma direção para todo ponto

    for f in faces:
        cod_and = 0xFF
        cod_or = 0
        for i in f:
            c = pts[i][3]
            cod_and &= c
            cod_or |= c
        if cod_and != 0:                 # todos fora do mesmo plano: rejeição trivial
            continue
        if cod_or & (PERTO | LONGE):     # cruza near/far: descarta a face
            continue

        # centro e normal da face (no mundo)
        n_v = len(f)
        cx = cy = cz = 0.0
        for i in f:
            p = verts_mundo[i]
            cx += p[0]; cy += p[1]; cz += p[2]
        centro = (cx / n_v, cy / n_v, cz / n_v)

        a, b, c = verts_mundo[f[0]], verts_mundo[f[1]], verts_mundo[f[2]]
        normal = vcross(vsub(b, a), vsub(c, a))
        if vdot(normal, vsub(centro, centro_obj)) < 0.0:     # aponta para fora do sólido
            normal = (-normal[0], -normal[1], -normal[2])
        normal = vnormalizar(normal)

        # back-face culling
        if vdot(normal, dir_olho) <= 0.0:
            continue

        cor = mat.cor if mat.emissivo else iluminar(centro, normal, mat, luz, dir_olho)
        z_med = sum(pts[i][2] for i in f) / n_v
        saida.append((z_med, cor, [(pts[i][0], pts[i][1]) for i in f]))


# ============================================================
# OBJETOS DO JOGO
# ============================================================
class Sol:
    """Esfera amarela que cruza o céu da direita para a esquerda e é a fonte de luz."""

    def __init__(self):
        self.t = DURACAO_DIA * PROGRESSO_INICIAL
        self.pos = (0.0, 0.0, Z_SOL)
        self._atualizar()

    def _atualizar(self):
        p = self.t / DURACAO_DIA                      # 0..1
        x = lerp(24.0, -24.0, p)                      # direita -> esquerda
        y = 7.0 + 5.0 * math.sin(math.pi * p)         # arco no céu
        self.pos = (x, y, Z_SOL)
        self.elevacao = math.sin(math.pi * p)         # 0 (nascer/pôr) .. 1 (meio-dia)

    def update(self, dt):
        self.t = (self.t + dt) % DURACAO_DIA
        self._atualizar()

    def luz(self):
        e = self.elevacao
        return {
            "pos": self.pos,
            "intensidade": 0.85 + 0.35 * e,
            "ambiente": 0.65 + 0.35 * e,
            "cor": (1.0, lerp(0.62, 0.97, e ** 0.5), lerp(0.40, 0.88, e ** 0.5)),
        }

    def cor_ceu(self):
        return lerp_cor((255, 170, 115), (110, 185, 245), self.elevacao ** 0.35)

    def coletar(self, visao, luz, saida):
        M = mat_mul_varias(mat_escala(RAIO_SOL, RAIO_SOL, RAIO_SOL),
                           mat_translacao(*self.pos))
        verts, faces = MALHA_SOL
        mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        processar_malha(visao, luz, mundo, faces, self.pos, MAT_SOL, saida)


class Terreno:
    """Plano (ladrilhos) + face frontal. Como a câmera é fixa, a projeção é calculada uma vez."""

    def __init__(self):
        self.faces_mundo = []      # (verts, centro, normal, material)
        self.cache = []
        self._gerar()

    def _gerar(self):
        x0, x1 = -TERRENO_X, TERRENO_X
        z0, z1 = TERRENO_Z_FUNDO, TERRENO_Z_FRENTE
        # topo (y = 0), normal +y
        x = x0
        while x < x1 - 1e-6:
            z = z0
            while z < z1 - 1e-6:
                v = [(x, 0, z), (x + TILE, 0, z), (x + TILE, 0, min(z + TILE, z1)),
                     (x, 0, min(z + TILE, z1))]
                self.faces_mundo.append((v, (0.0, 1.0, 0.0), MAT_CHAO))
                z += TILE
            # face frontal (z = z1), normal +z
            v = [(x, -TERRENO_ESPESSURA, z1), (x + TILE, -TERRENO_ESPESSURA, z1),
                 (x + TILE, 0, z1), (x, 0, z1)]
            self.faces_mundo.append((v, (0.0, 0.0, 1.0), MAT_CHAO_FRENTE))
            x += TILE

    def preparar(self, visao):
        """Projeta o terreno uma única vez (a câmera é fixa)."""
        self.cache = []
        for verts, normal, mat in self.faces_mundo:
            pts = visao.projetar_lista(verts)
            cod_and = 0xFF
            cod_or = 0
            for p in pts:
                cod_and &= p[3]
                cod_or |= p[3]
            if cod_and != 0 or (cod_or & (PERTO | LONGE)):
                continue
            n = len(verts)
            centro = (sum(v[0] for v in verts) / n, sum(v[1] for v in verts) / n,
                      sum(v[2] for v in verts) / n)
            poligono = [(p[0], p[1]) for p in pts]
            self.cache.append((poligono, centro, normal, mat))

    def desenhar(self, tela, visao, luz):
        dir_olho = visao.direcao_para_olho()
        for poligono, centro, normal, mat in self.cache:
            cor = iluminar(centro, normal, mat, luz, dir_olho)
            pygame.draw.polygon(tela, cor, poligono)


class Jogador:
    """O T-Rex: um cubo que pula."""

    def __init__(self):
        self.lado = TAM_JOGADOR
        self.x = POS_X_JOGADOR
        self.z = 0.0
        self.reset()

    def reset(self):
        self.y = 0.0               # base do cubo (apoiada no terreno)
        self.vel_y = 0.0
        self.no_chao = True
        self.vivo = True

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False

    def update(self, dt):
        if self.no_chao:
            return
        # integração de Verlet de velocidade: independente do FPS
        self.y += self.vel_y * dt - 0.5 * GRAVIDADE * dt * dt
        self.vel_y -= GRAVIDADE * dt
        if self.y <= 0.0:
            self.y = 0.0
            self.vel_y = 0.0
            self.no_chao = True

    # caixa de colisão (AABB)
    def caixa(self):
        h = self.lado / 2.0
        return (self.x - h, self.x + h, self.y, self.y + self.lado, self.z - h, self.z + h)

    def checar_colisao(self, esfera):
        """Esfera x caixa: ponto da caixa mais próximo do centro da esfera."""
        x0, x1, y0, y1, z0, z1 = self.caixa()
        cx = min(max(esfera.x, x0), x1)
        cy = min(max(esfera.y, y0), y1)
        cz = min(max(0.0, z0), z1)
        dx, dy, dz = esfera.x - cx, esfera.y - cy, 0.0 - cz
        r = esfera.raio * 0.92                   # um pouco de tolerância (esfera facetada)
        return dx * dx + dy * dy + dz * dz < r * r

    def coletar(self, visao, luz, saida):
        h = self.lado / 2.0
        M = mat_mul_varias(mat_escala(h, h, h),
                           mat_translacao(self.x, self.y + h, self.z))
        verts, faces = MALHA_CUBO
        mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        processar_malha(visao, luz, mundo, faces, (self.x, self.y + h, self.z),
                        MAT_CUBO, saida)


class Inimigo:
    """
    Esfera facetada que ROLA (rotação em torno de z) e QUICA.
    Rolamento sem escorregar: a velocidade angular é  w = v / r.
    """

    def __init__(self, raio):
        self.raio = raio
        self.x = X_SPAWN
        self.z = 0.0
        self.angulo = random.uniform(0.0, 2.0 * math.pi)   # fase inicial aleatória
        altura = random.uniform(*ALTURA_QUIQUE) if random.random() < CHANCE_QUICAR else 0.0
        self.v_quique = math.sqrt(2.0 * GRAVIDADE_ESFERA * altura)
        self.y = raio                                      # centro da esfera
        self.vel_y = self.v_quique
        self.ativo = True
        self.contado = False                               # já foi ultrapassado?

    def update(self, dt, velocidade):
        # deslocamento horizontal (da direita para a esquerda)
        self.x -= velocidade * dt

        # ROTAÇÃO: gira no sentido do rolamento (anti-horário visto de frente)
        self.angulo = (self.angulo + (velocidade / self.raio) * dt) % (2.0 * math.pi)

        # QUICADA: pequenos saltos, sempre voltando ao terreno
        if self.v_quique > 0.0:
            self.y += self.vel_y * dt - 0.5 * GRAVIDADE_ESFERA * dt * dt
            self.vel_y -= GRAVIDADE_ESFERA * dt
            if self.y <= self.raio:
                self.y = self.raio
                self.vel_y = self.v_quique
        else:
            self.y = self.raio

        if self.x + self.raio < -X_SPAWN:
            self.ativo = False

    def coletar(self, visao, luz, saida):
        # Matriz de modelo (vetor-linha):  escala · rotação em z · translação
        M = mat_mul_varias(mat_escala(self.raio, self.raio, self.raio),
                           mat_rotacao_z(self.angulo),
                           mat_translacao(self.x, self.y, self.z))
        verts, faces = MALHA_ESFERA
        mundo = [vec_mat((v[0], v[1], v[2], 1.0), M)[:3] for v in verts]
        processar_malha(visao, luz, mundo, faces, (self.x, self.y, self.z),
                        MAT_ESFERA, saida)


# ============================================================
# CENÁRIO 2D FIXO (nuvens = "textura" no infinito)
# ============================================================
def criar_nuvens():
    s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    def nuvem(cx, cy, escala):
        cor = (255, 255, 255, 235)
        for dx, dy, r in [(-46, 8, 24), (-18, -8, 30), (16, -2, 34), (50, 8, 24)]:
            pygame.draw.circle(s, cor, (int(cx + dx * escala), int(cy + dy * escala)),
                               int(r * escala))
        pygame.draw.rect(s, cor, (int(cx - 60 * escala), int(cy + 6 * escala),
                                  int(124 * escala), int(26 * escala)),
                         border_radius=int(13 * escala))

    nuvem(230, 120, 1.0)
    nuvem(560, 210, 0.7)
    nuvem(880, 95, 0.9)
    nuvem(1130, 250, 0.6)
    nuvem(80, 290, 0.55)
    return s


# ============================================================
# COLLIDERS / ARESTAS (depuração)
# ============================================================
def desenhar_colliders(tela, visao, jogador, esferas):
    x0, x1, y0, y1, z0, z1 = jogador.caixa()
    c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    p = [visao.projetar(v) for v in c]
    for a, b in [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                 (0, 4), (1, 5), (2, 6), (3, 7)]:
        pygame.draw.line(tela, PRETO, (p[a][0], p[a][1]), (p[b][0], p[b][1]), 2)
    for e in esferas:
        r = e.raio * 0.92
        circ = [visao.projetar((e.x + r * math.cos(a), e.y + r * math.sin(a), e.z))
                for a in [i * math.pi / 16 for i in range(32)]]
        pygame.draw.lines(tela, PRETO, True, [(q[0], q[1]) for q in circ], 2)


# ============================================================
# INICIALIZAÇÃO
# ============================================================
# Cria a tela do jogo e define o relógio
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Define o título da janela
pygame.display.set_caption('T-Rex Game 3D - Computação Gráfica (pipeline Alvy Ray Smith)')

fonte_hud = pygame.font.SysFont("couriernew,consolas,dejavusansmono,monospace", 30, bold=True)
fonte_msg = pygame.font.SysFont("couriernew,consolas,dejavusansmono,monospace", 44, bold=True)
fonte_peq = pygame.font.SysFont("couriernew,consolas,dejavusansmono,monospace", 18, bold=True)

# Pipeline de visualização (câmera FIXA - monta todas as matrizes uma única vez)
VISAO = Visualizacao(obs=OBSERVADOR, alvo=PONTO_FOCAL, up=(0.0, 1.0, 0.0),
                     janela_centro=(0.0, 0.0), janela_meia=(JANELA_SU, JANELA_SV),
                     perto=PERTO_N, longe=LONGE_F,
                     largura=WIDTH, altura=HEIGHT)

NUVENS = criar_nuvens()
SOL = Sol()
TERRENO = Terreno()
TERRENO.preparar(VISAO)

# Overlay para escurecer a tela na morte (RGBA -> A é a opacidade)
overlay_morte = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
overlay_morte.fill((150, 0, 0, 140))

JOGADOR = Jogador()
INIMIGOS = []

ESPERA, JOGANDO, FIM = 0, 1, 2
estado = ESPERA
tempo_jogo = 0.0
obstaculos_ultrapassados = 0
recorde = 0
timer_spawn = 1.0
tempo_fim = 0.0


def velocidade_atual():
    return min(VELOCIDADE_X + ACELERACAO * tempo_jogo, VELOCIDADE_MAX)


def pontos():
    return int(tempo_jogo * 10) + 10 * obstaculos_ultrapassados


def novo_intervalo():
    """Intervalo entre esferas: sempre dá tempo de pousar e pular de novo."""
    v = velocidade_atual()
    minimo = TEMPO_VOO + 6.0 / v
    return random.uniform(minimo, minimo + 1.4)


def iniciar_jogo():
    global estado, tempo_jogo, obstaculos_ultrapassados, timer_spawn, INIMIGOS
    JOGADOR.reset()
    INIMIGOS = []
    tempo_jogo = 0.0
    obstaculos_ultrapassados = 0
    timer_spawn = 1.0
    estado = JOGANDO


def texto_centro(txt, y, fonte, cor=CINZA_ESCURO):
    img = fonte.render(txt, True, cor)
    screen.blit(img, img.get_rect(center=(WIDTH // 2, y)))


# ============================================================
# LOOP PRINCIPAL
# ============================================================
running = True
while running:
    # dt em segundos: a velocidade dos objetos NÃO depende do FPS
    dt = min(clock.tick(FPS) / 1000.0, 0.05)

    # 1. Eventos
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_SPACE:
                if estado == ESPERA:
                    iniciar_jogo()
                    JOGADOR.jump()
                elif estado == JOGANDO:
                    JOGADOR.jump()
                elif estado == FIM and tempo_fim > 0.4:
                    iniciar_jogo()
            elif event.key == pygame.K_c:
                COLLIDERS = not COLLIDERS
            elif event.key == pygame.K_f:
                ARESTAS = not ARESTAS

    # 2. Atualizações
    SOL.update(dt)                      # o Sol nunca para (independente dos inimigos)

    if estado == JOGANDO:
        tempo_jogo += dt
        vel = velocidade_atual()
        JOGADOR.update(dt)

        timer_spawn -= dt
        if timer_spawn <= 0.0:
            INIMIGOS.append(Inimigo(random.choice(RAIOS_INIMIGO)))
            timer_spawn = novo_intervalo()

        for e in INIMIGOS:
            e.update(dt, vel)
            if not e.contado and e.x + e.raio < JOGADOR.x - JOGADOR.lado / 2:
                e.contado = True
                obstaculos_ultrapassados += 1
            if JOGADOR.checar_colisao(e):
                JOGADOR.vivo = False
                estado = FIM
                tempo_fim = 0.0
                recorde = max(recorde, pontos())
        INIMIGOS = [e for e in INIMIGOS if e.ativo]
    elif estado == FIM:
        tempo_fim += dt

    # 3. Desenhos
    luz = SOL.luz()

    # 3.1 Desenha o céu (cor muda com a altura do Sol) + nuvens fixas
    screen.fill(SOL.cor_ceu())
    screen.blit(NUVENS, (0, 0))

    # 3.2 Sol (esfera 3D amarela, mesma posição da fonte de luz)
    faces = []
    SOL.coletar(VISAO, luz, faces)
    faces.sort(key=lambda f: -f[0])
    for _, cor, pts in faces:
        pygame.draw.polygon(screen, cor, pts)

    # 3.3 Desenha o chão (iluminado pelo Sol)
    TERRENO.desenhar(screen, VISAO, luz)

    # 3.4 Jogador e inimigos: algoritmo do pintor (do mais longe para o mais perto)
    faces = []
    JOGADOR.coletar(VISAO, luz, faces)
    for e in INIMIGOS:
        e.coletar(VISAO, luz, faces)
    faces.sort(key=lambda f: -f[0])
    for _, cor, pts in faces:
        pygame.draw.polygon(screen, cor, pts)
        if ARESTAS:
            pygame.draw.polygon(screen, PRETO, pts, 1)

    if COLLIDERS:
        desenhar_colliders(screen, VISAO, JOGADOR, INIMIGOS)

    # 3.5 HUD
    hud = f"HI {recorde:05d}  {pontos():05d}"
    img = fonte_hud.render(hud, True, CINZA_ESCURO)
    screen.blit(img, (WIDTH - img.get_width() - 24, 18))
    img = fonte_peq.render(f"Obstaculos: {obstaculos_ultrapassados}   Velocidade: "
                           f"{velocidade_atual():.1f}", True, CINZA_ESCURO)
    screen.blit(img, (24, 22))
    img = fonte_peq.render("[C] colliders   [F] arestas",
                           True, (255, 236, 200))
    screen.blit(img, (24, HEIGHT - 32))

    if estado == ESPERA:
        texto_centro("Pressione a barra de espaco para jogar", 150, fonte_msg)
    elif estado == FIM:
        screen.blit(overlay_morte, (0, 0))      # .blit "cola" o overlay em cima da tela
        texto_centro("G A M E   O V E R", HEIGHT // 2 - 30, fonte_msg, BRANCO)
        texto_centro("Pressione espaco para reiniciar", HEIGHT // 2 + 30, fonte_hud, BRANCO)

    # Atualiza a tela a 60 FPS
    pygame.display.flip()

pygame.quit()
sys.exit()
