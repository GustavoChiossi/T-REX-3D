import math

# CÓDIGOS DE RECORTE (bits) = qual plano do volume canônico foi violado
ESQ, DIR, BAIXO, CIMA, PERTO, LONGE = 1, 2, 4, 8, 16, 32


# ÁLGEBRA LINEAR, operações básicas com vetores 3D (tuplas de 3 floats)

# subtração de vetores
def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

# soma de vetores
def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

# multiplicação de vetor por escalar
def vmul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)

# produto escalar
def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

# produto vetorial
def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])

# norma do vetor
def vnorma(a):
    return math.sqrt(vdot(a, a))

# calcula vetor unitario
def vnormalizar(a):
    m = vnorma(a)
    if m == 0:
        return (0.0, 0.0, 0.0)
    return (a[0] / m, a[1] / m, a[2] / m)


# Matrizes 4x4

# 1 na diagonal, 0 nos outros elementos
def mat_identidade():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]

# multiplicação de matrizes 4x4 (A . B)
def mat_mul(A, B):
    return [[A[i][0] * B[0][j] + A[i][1] * B[1][j] +
             A[i][2] * B[2][j] + A[i][3] * B[3][j]
             for j in range(4)] for i in range(4)]

# multiplicação de matrizes 4x4 encadeades (M1 . M2 . M3 ...), da esquerda para a direita
def mat_mul_varias(*matrizes):
    r = matrizes[0]
    for m in matrizes[1:]:
        r = mat_mul(r, m)
    return r

# aplica a matriz 4x4 M a um vetor homogêneo p (4-tupla x, y, z, w)
def vec_mat(p, M):
    x, y, z, w = p
    return (x * M[0][0] + y * M[1][0] + z * M[2][0] + w * M[3][0],
            x * M[0][1] + y * M[1][1] + z * M[2][1] + w * M[3][1],
            x * M[0][2] + y * M[1][2] + z * M[2][2] + w * M[3][2],
            x * M[0][3] + y * M[1][3] + z * M[2][3] + w * M[3][3])

# matriz de traslação, faz ponto (x, y, z) virar (x+tx, y+ty, z+tz)
def mat_translacao(tx, ty, tz):
    M = mat_identidade()
    M[3][0], M[3][1], M[3][2] = tx, ty, tz
    return M

# matriz de escala, faz ponto (x, y, z) virar (sx*x, sy*y, sz*z)
def mat_escala(sx, sy, sz):
    M = mat_identidade()
    M[0][0], M[1][1], M[2][2] = sx, sy, sz
    return M

# matriz de rotação em torno do eixo x (ângulo em radianos)
def mat_rotacao_x(ang):
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[1][1], M[1][2] = c, s
    M[2][1], M[2][2] = -s, c
    return M

# matriz de rotação em torno do eixo y (ângulo em radianos)
def mat_rotacao_y(ang):
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[0][0], M[0][2] = c, -s
    M[2][0], M[2][2] = s, c
    return M

# matriz de rotação em torno do eixo z (ângulo em radianos)
def mat_rotacao_z(ang):
    """Rotação anti-horária (vista de +z) em torno de z, para vetor-linha."""
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[0][0], M[0][1] = c, s
    M[1][0], M[1][1] = -s, c
    return M

# printa a matriz 4x4 com formatação
def imprimir_matriz(nome, M):
    print(f"{nome}:")
    for linha in M:
        print("   [" + "  ".join(f"{v:12.6f}" for v in linha) + " ]")


# O PIPELINE EM SI (somente projeção ORTOGRÁFICA)
class Visualizacao:
    """
    Pipeline de visualização ortográfico: SRU -> SRT

        p . N_o . S    com    N_o = A . B . C_o . D_o    e    S = J . K . L . M

        obs            ViewPoint / VRP (V) / Observador             = vai virar a origem do espaço de olho
        alvo           ponto focal (Pf) / Onde nós olhamos            = só para obter o ViewNormal
        up             ViewUp

        janela_centro  (cu, cv)  WindowCenter
        janela_meia    (su, sv)  WindowHalfsize 
        essas acima são dimensões da janela de visão em unidades de mundo (SRU)

        perto, longe   n, f = NearDistance, FarDistance
        largura, altura   resolução do dispositivo (umax = largura-1, vmax = altura-1)

    Na ortográfica o volume de visão é uma CAIXA (os raios são paralelos), por isso
    não existem a matriz P, a divisão por w e a distância de visão d.
    """

    def __init__(self, obs, alvo, up=(0.0, 1.0, 0.0),
                 janela_centro=(0.0, 0.0), janela_meia=(1.0, 1.0),
                 perto=1.0, longe=100.0,
                 largura=320, altura=240):

        self.obs = tuple(float(x) for x in obs)      # definindo o observador (ViewPoint / VRP)
        self.alvo = tuple(float(x) for x in alvo)    # definindo o ponto focal (Pf)
        self.up = tuple(float(x) for x in up)        # definindo o vetor ViewUp (não precisa ser unitário)
        self.cu, self.cv = janela_centro             # definindo o centro da janela de visão (WindowCenter)
        self.su, self.sv = janela_meia       # definindo a metade da janela de visão (WindowHalfsize)
        self.n = float(perto)                        # distancia do plano near 
        self.f = float(longe)                   # distancia do plano far
        self.largura = largura                  # definindo a largura do dispositivo (pixels)
        self.altura = altura                    # definindo a altura do dispositivo (pixels)

        # ----- Aba "Parâmetros": base ortonormal do espaço de olho -----
        self.u, self.v, self.nvec = self._base_uvn()

        # Aba "Câmera" da planilha: N_L = A . B 
        # A matriz de translação leva o observador para a origem do espaço de olho.
        # E a matriz de rotação leva o ViewNormal para a visão do olho
        self.A = mat_translacao(-self.obs[0], -self.obs[1], -self.obs[2])
        self.B = [[self.u[0], self.v[0], self.nvec[0], 0.0],
                  [self.u[1], self.v[1], self.nvec[1], 0.0],
                  [self.u[2], self.v[2], self.nvec[2], 0.0],
                  [0.0,       0.0,       0.0,          1.0]]
        
        self.NL = mat_mul(self.A, self.B)

        # ----- Aba "Ortográfica": N_o = N_L . (C_o . D_o) -----
        # como o volume de visão é uma caixa, não há perspectiva, logo não há matriz P nem divisão por w
        # então podemos ir diretamente para o volume canônico (NDC) com uma matriz de translação e uma de escala.

        # Essa matriz de translação leva o centro da janela de visão para a origem do espaço de olho.
        # isso faz com que o centro da janela de visão fique no centro do volume canônico (0,0,0)
        self.Co = mat_translacao(-self.cu, -self.cv, -self.n)

        # essa matriz D_o leva a janela de visão para o volume canônico [-1,1]x[-1,1]x[0,1]
        # isso faz com que o volume de visão fique dentro do volume canônico (NDC)
        self.Do = mat_escala(1.0 / self.su, 1.0 / self.sv, 1.0 / (self.f - self.n))

        # O NoR é a matriz que leva o SRU para o volume canônico (NDC) sem passar pelo espaço de olho (SRT)
        #isso faz com que o volume de visão fique dentro do volume canônico (NDC)
        self.NoR = mat_mul(self.Co, self.Do)

        # a matriz No é a que leva o SRU para o volume canônico (NDC) passando pelo espaço de olho (SRT)
        #isso faz com que o volume de visão fique dentro do volume canônico (NDC)
        self.No = mat_mul(self.NL, self.NoR)

        # ----- Aba "Mapeamento": S = J . K . L . M -----
        # apesar de não precisarmos de projeção perspectiva
        # ainda precisamos mapear o volume canônico para o tamanho do dispositivo (pixels)
        
        umin, vmin, zmin_t = 0, 0, 0.0 # definição do volume canônico (NDC) = [-1,1]x[-1,1]x[0,1]
        umax, vmax, zmax_t = largura - 1, altura - 1, 1.0 # definição do tamanho do dispositivo (pixels) = [0, largura-1]x[0, altura-1]x[0,1]


        # J: inverte y (raster: y cresce para baixo)
        # essa matriz de escala inverte o eixo y, pois no espaço de olho (SRT) o eixo y cresce para cima, 
        # mas no raster (pixels) o eixo y cresce para baixo

        self.J = mat_escala(1.0, -1.0, 1.0)

        # K: [-1,1] -> [0,1]   (z já vem em [0,1])
        # essa matriz de escala e translação leva o volume canônico [-1,1]x[-1,1]x[0,1] para o volume [0,1]x[0,1]x[0,1]
        self.K = [[0.5, 0.0, 0.0, 0.0],
                  [0.0, 0.5, 0.0, 0.0],
                  [0.0, 0.0, 1.0, 0.0],
                  [0.5, 0.5, 0.0, 1.0]]
        
        # L: [0,1] -> tamanho real do dispositivo
        # Essa matriz de escala e translação leva o volume [0,1]x[0,1]x[0,1] para o tamanho real do dispositivo (pixels)
        self.L = [[umax - umin, 0.0, 0.0, 0.0],
                  [0.0, vmax - vmin, 0.0, 0.0],
                  [0.0, 0.0, zmax_t - zmin_t, 0.0],
                  [umin, vmin, zmin_t, 1.0]]
        
        # M: meio pixel (pixel (i,j) cobre de i-0.5 a i+0.5)
        # essa matriz de translação leva o volume [0,1]x[0,1]x[0,1] para o tamanho real do dispositivo (pixels) com meio pixel de deslocamento
        self.M = mat_translacao(0.5, 0.5, 0.5)
        # a matriz S é a que leva o volume canônico (NDC) para o tamanho do dispositivo (pixels)
        self.S = mat_mul_varias(self.J, self.K, self.L, self.M)

    # Essa função calcula a base ortonormal do espaço de olho (SRT) a partir do observador, alvo e vetor up.
    def _base_uvn(self):
        """n = (Pf-V)/|Pf-V| ; v = (UP-(UP.n)n)/|..| ; u = n x v  (levógiro)."""
        n = vnormalizar(vsub(self.alvo, self.obs))
        up_perp = vsub(self.up, vmul(n, vdot(self.up, n)))
        v = vnormalizar(up_perp)
        u = vnormalizar(vcross(n, v))
        return u, v, n

    # essa função retorna a direção do raio para o olho, que é constante na projeção ortográfica.
    def direcao_para_olho(self):
        """Na ortográfica os raios são paralelos: direção constante para o olho."""
        return (-self.nvec[0], -self.nvec[1], -self.nvec[2])

    # esse código de recorte é usado para determinar se um ponto está dentro do volume canônico (NDC) ou fora dele.
    def codigo_recorte(self, q):
        """
        Teste de recorte no volume canônico paralelo (aba Ortográfica).
        q = p . N_o  (já no espaço normalizado).
        Condição para estar dentro:  |x| <= 1,  |y| <= 1,  0 <= z <= 1
        São só seis comparações com constantes.
        """
        x, y, z = q[0], q[1], q[2]
        cod = 0
        if x < -1.0: cod |= ESQ
        if x > 1.0: cod |= DIR
        if y < -1.0: cod |= BAIXO
        if y > 1.0: cod |= CIMA
        if z < 0.0: cod |= PERTO
        if z > 1.0: cod |= LONGE
        return cod

    # aqui é implementada a projeção ortográfica
    def projetar(self, p):
        """
        Leva um ponto do SRU (x, y, z) até o SRT.

        Retorna (px, py, z, codigo)
            px, py  pixels inteiros (floor)
            z       profundidade em [0,1] (útil para ordenar / z-buffer)
            codigo  bits de recorte (0 = dentro do volume de visão)
        """
        # 1) p . N_o   (mundo -> volume canônico = NDC; w continua valendo 1)
        q = vec_mat((p[0], p[1], p[2], 1.0), self.No)
        codigo = self.codigo_recorte(q)

        # 2) . S   (NDC -> pixels) e floor. Não há P e nem divisão por w.
        t = vec_mat(q, self.S)
        return (math.floor(t[0]), math.floor(t[1]), q[2], codigo)

    def projetar_lista(self, pontos):
        return [self.projetar(p) for p in pontos]

    # --------------------------------------------------------
    def imprimir_matrizes(self):
        for nome in ("A", "B", "NL", "Co", "Do", "NoR", "No", "J", "K", "L", "M", "S"):
            imprimir_matriz(nome, getattr(self, nome))
            print()
