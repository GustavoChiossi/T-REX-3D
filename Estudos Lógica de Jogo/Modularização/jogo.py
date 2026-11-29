# Classe Jogo (estado, eventos, atualização, desenho e reinício)import random
import pygame
import random

from cores import AMARELO, AZUL_CLARO, AZUL_ESCURO, CINZA, VERDE, VERDE_ESCURO
from config import (
    CHAO_Y,
    FPS,
    HEIGHT,
    INCREMENTO_MULTIPLICADOR,
    TAM_INIMIGO_X,
    TAM_INIMIGO_Y,
    VELOCIDADE_X_INICIAL,
    WIDTH,
)
from entidades import Inimigo, Jogador, Sol
from score import Score


class Jogo:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Cenário")
        self.clock = pygame.time.Clock()

        # Overlay vermelho translúcido para tela de morte (RGBA)
        self.overlay_morte = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.overlay_morte.fill((150, 0, 0, 140))

        self.fonte_score = pygame.font.SysFont("consolas", 32, bold=True)
        self.score = Score(self.fonte_score, (WIDTH - 20, 20))

        self.inimigos = self._criar_inimigos()
        self.astros = [Sol(AMARELO), Sol(CINZA)]

        self.running = True
        self.dt = 0.0
        self.reiniciar()

    def _criar_inimigos(self):
        return [
            Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y),
            Inimigo(TAM_INIMIGO_X + 25, TAM_INIMIGO_Y),
            Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y + 25),
            Inimigo(TAM_INIMIGO_X - 25, TAM_INIMIGO_Y),
            Inimigo(TAM_INIMIGO_X, TAM_INIMIGO_Y - 25),
            Inimigo(TAM_INIMIGO_X + 25, TAM_INIMIGO_Y + 25),
            Inimigo(TAM_INIMIGO_X - 25, TAM_INIMIGO_Y - 25),
        ]

    def reiniciar(self):
        self.velocidade_inimigos = VELOCIDADE_X_INICIAL
        self.jogador = Jogador()

        self.idx_inimigo = random.randint(0, len(self.inimigos) - 1)
        self.inimigos[self.idx_inimigo].reset(self.velocidade_inimigos)

        self.idx_astro = 0
        self.astros[self.idx_astro].reset()

        self.score.reset()

    def aumentar_vel_inimigos(self):
        self.velocidade_inimigos -= INCREMENTO_MULTIPLICADOR

    def processar_eventos(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    if self.jogador.vivo:
                        self.jogador.jump()
                    else:
                        self.reiniciar()

    def atualizar(self):
        inimigo_atual = self.inimigos[self.idx_inimigo]

        # 1. Atualiza jogador e verifica colisão
        self.jogador.update()
        if self.jogador.vivo and self.jogador.checar_colisao(inimigo_atual):
            self.jogador.vivo = False
            inimigo_atual.vivo = False

        # 2. Atualiza ou sorteia próximo inimigo
        if inimigo_atual.selecionado:
            inimigo_atual.update()
        else:
            self.idx_inimigo = random.randint(0, len(self.inimigos) - 1)
            self.inimigos[self.idx_inimigo].reset(self.velocidade_inimigos)

        # 3. Pontuação, dificuldade e ciclo dia/noite
        if self.jogador.vivo:
            if self.score.update(self.dt):
                self.aumentar_vel_inimigos()

            astro_atual = self.astros[self.idx_astro]
            if astro_atual.selecionado:
                astro_atual.update()
            else:
                self.idx_astro = (self.idx_astro + 1) % len(self.astros)
                self.astros[self.idx_astro].reset()

    def desenhar(self):
        # 1. Céu
        cor_ceu = AZUL_CLARO if self.idx_astro == 0 else AZUL_ESCURO
        self.screen.fill(cor_ceu)

        # 2. Astro (Sol / Lua) atrás do chão
        self.astros[self.idx_astro].draw(self.screen)

        # 3. Chão
        pygame.draw.rect(self.screen, VERDE, (0, HEIGHT - 100, WIDTH, 100))
        pygame.draw.rect(self.screen, VERDE_ESCURO, (0, CHAO_Y - 25, WIDTH, 50))

        # 4. Jogador, inimigo e HUD
        self.jogador.draw(self.screen)
        self.inimigos[self.idx_inimigo].draw(self.screen)
        self.score.draw(self.screen)

        # 5. Overlay de morte
        if not self.jogador.vivo:
            self.screen.blit(self.overlay_morte, (0, 0))

        pygame.display.flip()

    def rodar(self):
        while self.running:
            self.processar_eventos()
            self.atualizar()
            self.desenhar()
            self.dt = self.clock.tick(FPS) / 1000