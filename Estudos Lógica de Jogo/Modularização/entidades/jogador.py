import pygame
from cores import PRETO
from config import (
    CHAO_Y,
    COLLIDERS,
    COR_JOGADOR,
    FORCA_PULO,
    GRAVIDADE,
    MAX_QUEDA,
    TAM_JOGADOR_X,
    TAM_JOGADOR_Y,
)


class Jogador:
    def __init__(self):
        largura = TAM_JOGADOR_X * 2
        altura = TAM_JOGADOR_Y * 2

        self.rect = pygame.Rect(100, CHAO_Y - altura, largura, altura)
        self.vel_y = 0
        self.no_chao = True
        self.vivo = True
        self.collider_ativo = COLLIDERS

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False

    def checar_colisao(self, inimigo):
        return self.rect.colliderect(inimigo.rect)

    def update(self):
        if not self.vivo:
            return

        # Aplica a gravidade considerando a velocidade máxima de queda
        self.vel_y = min(self.vel_y + GRAVIDADE, MAX_QUEDA)
        self.rect.y += self.vel_y

        # Colisão com o chão
        if self.rect.bottom >= CHAO_Y:
            self.rect.bottom = CHAO_Y
            self.vel_y = 0
            self.no_chao = True

    def draw(self, screen):
        pygame.draw.rect(screen, COR_JOGADOR, self.rect, 0, 25)

        if self.collider_ativo:
            pygame.draw.rect(screen, PRETO, self.rect, 2)