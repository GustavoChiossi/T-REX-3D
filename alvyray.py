"""Pipeline de visualização ortográfico de Alvy Ray Smith e transformações 4x4."""

import math

# Códigos de recorte (bits) = qual plano do volume canônico foi violado
ESQ, DIR, BAIXO, CIMA, PERTO, LONGE = 1, 2, 4, 8, 16, 32


# ============================================================
# ÁLGEBRA LINEAR (vetores 3D em tuplas e matrizes 4x4)
# ============================================================

def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vmul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def vdot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vnorma(a):
    return math.sqrt(vdot(a, a))


def vnormalizar(a):
    m = vnorma(a)
    if m == 0:
        return (0.0, 0.0, 0.0)
    return (a[0] / m, a[1] / m, a[2] / m)


def mat_identidade():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mat_mul(A, B):
    return [
        [
            A[i][0] * B[0][j]
            + A[i][1] * B[1][j]
            + A[i][2] * B[2][j]
            + A[i][3] * B[3][j]
            for j in range(4)
        ]
        for i in range(4)
    ]


def mat_mul_varias(*matrizes):
    r = matrizes[0]
    for m in matrizes[1:]:
        r = mat_mul(r, m)
    return r


def vec_mat(p, M):
    """Aplica a matriz 4x4 M a um vetor-linha homogêneo p = (x, y, z, w)."""
    x, y, z, w = p
    return (
        x * M[0][0] + y * M[1][0] + z * M[2][0] + w * M[3][0],
        x * M[0][1] + y * M[1][1] + z * M[2][1] + w * M[3][1],
        x * M[0][2] + y * M[1][2] + z * M[2][2] + w * M[3][2],
        x * M[0][3] + y * M[1][3] + z * M[2][3] + w * M[3][3],
    )


def mat_translacao(tx, ty, tz):
    M = mat_identidade()
    M[3][0], M[3][1], M[3][2] = tx, ty, tz
    return M


def mat_escala(sx, sy, sz):
    M = mat_identidade()
    M[0][0], M[1][1], M[2][2] = sx, sy, sz
    return M


def mat_rotacao_x(ang):
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[1][1], M[1][2] = c, s
    M[2][1], M[2][2] = -s, c
    return M


def mat_rotacao_y(ang):
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[0][0], M[0][2] = c, -s
    M[2][0], M[2][2] = s, c
    return M


def mat_rotacao_z(ang):
    """Rotação anti-horária (vista de +z) em torno de z, para vetor-linha."""
    c, s = math.cos(ang), math.sin(ang)
    M = mat_identidade()
    M[0][0], M[0][1] = c, s
    M[1][0], M[1][1] = -s, c
    return M


def imprimir_matriz(nome, M):
    print(f"{nome}:")
    for linha in M:
        print("   [" + "  ".join(f"{v:12.6f}" for v in linha) + " ]")


# ============================================================
# PIPELINE DE VISUALIZAÇÃO ORTOGRÁFICO (SRU -> SRT)
# ============================================================
class Visualizacao:
    """
    Pipeline de visualização ortográfico de Alvy Ray Smith:
        p . N_o . S    com    N_o = A . B . C_o . D_o    e    S = J . K . L . M
    """

    def __init__(
        self,
        obs,
        alvo,
        up=(0.0, 1.0, 0.0),
        janela_centro=(0.0, 0.0),
        janela_meia=(1.0, 1.0),
        perto=1.0,
        longe=100.0,
        largura=320,
        altura=240,
    ):
        self.obs = tuple(float(x) for x in obs)
        self.alvo = tuple(float(x) for x in alvo)
        self.up = tuple(float(x) for x in up)
        self.cu, self.cv = janela_centro
        self.su, self.sv = janela_meia
        self.n = float(perto)
        self.f = float(longe)
        self.largura = largura
        self.altura = altura

        # Base ortonormal do espaço de olho (u, v, nvec)
        self.u, self.v, self.nvec = self._base_uvn()

        # N_L = A . B (SRU -> espaço do olho)
        self.A = mat_translacao(-self.obs[0], -self.obs[1], -self.obs[2])
        self.B = [
            [self.u[0], self.v[0], self.nvec[0], 0.0],
            [self.u[1], self.v[1], self.nvec[1], 0.0],
            [self.u[2], self.v[2], self.nvec[2], 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
        self.NL = mat_mul(self.A, self.B)

        # Ortográfica: N_o = N_L . (C_o . D_o) -> volume canônico [-1,1]x[-1,1]x[0,1]
        self.Co = mat_translacao(-self.cu, -self.cv, -self.n)
        self.Do = mat_escala(1.0 / self.su, 1.0 / self.sv, 1.0 / (self.f - self.n))
        self.NoR = mat_mul(self.Co, self.Do)
        self.No = mat_mul(self.NL, self.NoR)

        # Mapeamento: S = J . K . L . M (NDC -> pixels)
        umin, vmin, zmin_t = 0, 0, 0.0
        umax, vmax, zmax_t = largura - 1, altura - 1, 1.0

        self.J = mat_escala(1.0, -1.0, 1.0)
        self.K = [
            [0.5, 0.0, 0.0, 0.0],
            [0.0, 0.5, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.5, 0.5, 0.0, 1.0],
        ]
        self.L = [
            [umax - umin, 0.0, 0.0, 0.0],
            [0.0, vmax - vmin, 0.0, 0.0],
            [0.0, 0.0, zmax_t - zmin_t, 0.0],
            [umin, vmin, zmin_t, 1.0],
        ]
        self.M = mat_translacao(0.5, 0.5, 0.5)
        self.S = mat_mul_varias(self.J, self.K, self.L, self.M)

    def _base_uvn(self):
        """n = (Pf-V)/|Pf-V| ; v = (UP-(UP.n)n)/|..| ; u = n x v  (levógiro)."""
        n = vnormalizar(vsub(self.alvo, self.obs))
        up_perp = vsub(self.up, vmul(n, vdot(self.up, n)))
        v = vnormalizar(up_perp)
        u = vnormalizar(vcross(n, v))
        return u, v, n

    def direcao_para_olho(self):
        """Na ortográfica os raios são paralelos: direção constante para o olho."""
        return (-self.nvec[0], -self.nvec[1], -self.nvec[2])

    def codigo_recorte(self, q):
        """Teste de recorte no volume canônico paralelo: |x|<=1, |y|<=1, 0<=z<=1."""
        x, y, z = q[0], q[1], q[2]
        cod = 0
        if x < -1.0:
            cod |= ESQ
        if x > 1.0:
            cod |= DIR
        if y < -1.0:
            cod |= BAIXO
        if y > 1.0:
            cod |= CIMA
        if z < 0.0:
            cod |= PERTO
        if z > 1.0:
            cod |= LONGE
        return cod

    def projetar(self, p):
        """Leva ponto do SRU (x, y, z) ao SRT: retorna (px, py, z, codigo)."""
        q = vec_mat((p[0], p[1], p[2], 1.0), self.No)
        codigo = self.codigo_recorte(q)
        t = vec_mat(q, self.S)
        return (math.floor(t[0]), math.floor(t[1]), q[2], codigo)

    def projetar_lista(self, pontos):
        return [self.projetar(p) for p in pontos]

    def imprimir_matrizes(self):
        for nome in ("A", "B", "NL", "Co", "Do", "NoR", "No", "J", "K", "L", "M", "S"):
            imprimir_matriz(nome, getattr(self, nome))
            print()
