"""Componentes visuais 2D: nuvens fixas no infinito, HUD, botão de sombreamento e colliders."""

import math

import pygame

from config import HEIGHT, WIDTH
from cores import BRANCO, PRETO


def criar_nuvens():
    """Textura 2D fixa com nuvens representando o horizonte no infinito."""
    superficie = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    def nuvem(cx, cy, escala):
        cor = (255, 255, 255, 255)
        for dx, dy, r in [(-46, 8, 24), (-18, -8, 30), (16, -2, 34), (50, 8, 24)]:
            pygame.draw.circle(
                superficie,
                cor,
                (int(cx + dx * escala), int(cy + dy * escala)),
                int(r * escala),
            )
        pygame.draw.rect(
            superficie,
            cor,
            (
                int(cx - 60 * escala),
                int(cy + 6 * escala),
                int(124 * escala),
                int(26 * escala),
            ),
            border_radius=int(13 * escala),
        )

    nuvem(230, 120, 1.0)
    nuvem(560, 200, 0.7)
    nuvem(880, 95, 0.9)
    nuvem(1130, 240, 0.6)
    nuvem(85, 280, 0.55)
    return superficie


def desenhar_texto(screen, texto, fonte, pos, cor=BRANCO, alinhamento="esquerda"):
    superficie = fonte.render(str(texto), True, cor)
    if alinhamento == "centro":
        rect = superficie.get_rect(center=pos)
    elif alinhamento == "direita":
        rect = superficie.get_rect(topright=pos)
    else:
        rect = superficie.get_rect(topleft=pos)
    screen.blit(superficie, rect)


def desenhar_botao_sombreamento(screen, fonte, rect, modo_atual):
    pygame.draw.rect(screen, (35, 38, 48), rect, border_radius=6)
    pygame.draw.rect(screen, BRANCO, rect, 2, border_radius=6)
    texto = f"Sombreamento: {modo_atual.capitalize()}"
    desenhar_texto(screen, texto, fonte, rect.center, BRANCO, alinhamento="centro")


def desenhar_colliders(screen, visao, jogador, inimigos):
    """Projeta e desenha os colliders 3D do jogador (AABB) e dos inimigos (esferas)."""
    x0, x1, y0, y1, z0, z1 = jogador.caixa()
    cantos = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    pts = [visao.projetar(v) for v in cantos]
    arestas = [
        (0, 1), (1, 2), (2, 3), (3, 0),
        (4, 5), (5, 6), (6, 7), (7, 4),
        (0, 4), (1, 5), (2, 6), (3, 7),
    ]
    for a, b in arestas:
        pygame.draw.line(screen, PRETO, (pts[a][0], pts[a][1]), (pts[b][0], pts[b][1]), 2)

    for inimigo in inimigos:
        r = inimigo.raio * 0.90
        circ = [
            visao.projetar((inimigo.x + r * math.cos(a), inimigo.y + r * math.sin(a), inimigo.z))
            for a in (i * math.pi / 16 for i in range(32))
        ]
        pygame.draw.lines(screen, PRETO, True, [(p[0], p[1]) for p in circ], 2)


def desenhar_hud(screen, fontes, score, velocidade, modo, nome_astro, eh_dia):
    fonte_hud, fonte_peq = fontes
    cor_texto = (35, 38, 45) if eh_dia else (235, 240, 250)

    texto_score = (
        f"HI {int(score.high_score):06d}  {int(score.pontos):06d} "
        f"(x{score.multiplicador:.1f})"
    )
    desenhar_texto(screen, texto_score, fonte_hud, (WIDTH - 24, 18), cor_texto, "direita")

    info_esq = (
        f"Obstaculos: {score.obstaculos_ultrapassados}  |  "
        f"Velocidade: {velocidade:.1f}  |  {nome_astro}"
    )
    desenhar_texto(screen, info_esq, fonte_peq, (24, 22), cor_texto, "esquerda")

    atalhos = (
        "[ESPACO] Pular/Reiniciar   [TAB/1/2/3] Modo ("
        f"{modo})   [C] Colliders   [F] Arestas   [ESC] Sair"
    )
    desenhar_texto(screen, atalhos, fonte_peq, (24, HEIGHT - 32), (255, 240, 210), "esquerda")
