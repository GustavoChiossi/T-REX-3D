"""Definição das cores e materiais dos objetos 3D."""

BRANCO = (255, 255, 255)
PRETO = (0, 0, 0)
AZUL = (0, 122, 204)
AZUL_CLARO = (51, 153, 255)
AZUL_ESCURO = (18, 32, 68)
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

# Cor sentinela (colorkey) do buffer de rasterização
FUNDO_TRANSPARENTE = (255, 0, 255)


class Material:
    """Propriedades ópticas (ka, kd, ks, n) por canal RGB para a iluminação local."""

    def __init__(self, ka, kd, ks=(0.0, 0.0, 0.0), n=20, emissivo=False, cor_emissiva=None):
        self.ka = ka
        self.kd = kd
        self.ks = ks
        self.n = n
        self.emissivo = emissivo
        self.cor_emissiva = cor_emissiva


MAT_JOGADOR = Material(
    ka=(0.38, 0.14, 0.48),
    kd=(0.62, 0.22, 0.76),
    ks=(0.35, 0.35, 0.35),
    n=22,
)
MAT_INIMIGO = Material(
    ka=(0.20, 0.44, 0.16),
    kd=(0.26, 0.68, 0.20),
    ks=(0.55, 0.55, 0.55),
    n=28,
)
MAT_CACTO = Material(
    ka=(0.18, 0.38, 0.15),
    kd=(0.22, 0.56, 0.18),
    ks=(0.18, 0.18, 0.18),
    n=14,
)
MAT_CHAO = Material(
    ka=(0.52, 0.42, 0.26),
    kd=(0.65, 0.52, 0.32),
    ks=(0.06, 0.06, 0.06),
    n=8,
)
MAT_CHAO_FRENTE = Material(
    ka=(0.36, 0.24, 0.16),
    kd=(0.48, 0.32, 0.20),
    ks=(0.0, 0.0, 0.0),
    n=5,
)
MAT_SOL = Material(
    ka=(1.0, 1.0, 1.0),
    kd=(0.0, 0.0, 0.0),
    emissivo=True,
    cor_emissiva=(255, 230, 45),
)
MAT_LUA = Material(
    ka=(1.0, 1.0, 1.0),
    kd=(0.0, 0.0, 0.0),
    emissivo=True,
    cor_emissiva=(215, 225, 245),
)
