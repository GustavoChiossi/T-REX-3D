import pygame
from cores import PRETO
from config import (
    CHAO_Y,
    COLLIDERS,
    COR_INIMIGO,
    FORCA_PULO,
    GRAVIDADE,
    MAX_QUEDA,
    VELOCIDADE_X_INICIAL,
    WIDTH,
)


class Inimigo:
    def __init__(self, tam_x, tam_y):
        largura = tam_x * 2
        altura = tam_y * 2

        self.rect = pygame.Rect(WIDTH - 200, CHAO_Y - altura, largura, altura)
        self.collider_ativo = COLLIDERS
        self.reset()

    def reset(self, vel_x=VELOCIDADE_X_INICIAL):
        self.rect.right = WIDTH    # Volta para a cena pela direita
        self.rect.bottom = CHAO_Y  # Volta na altura do chão

        self.vel_y = 0
        self.no_chao = True
        self.vivo = True
        self.selecionado = True
        self.vel_x = vel_x

    def jump(self):
        if self.no_chao and self.vivo:
            self.vel_y = FORCA_PULO
            self.no_chao = False

    def update(self):
        if not self.vivo:
            return

        self.vel_y = min(self.vel_y + GRAVIDADE, MAX_QUEDA)
        self.rect.y += self.vel_y
        self.rect.x += self.vel_x

        # Colisão com o chão
        if self.rect.bottom >= CHAO_Y:
            self.rect.bottom = CHAO_Y
            self.vel_y = 0
            self.no_chao = True

        # Saindo do mundo
        if self.rect.right <= 0:
            self.selecionado = False

    def draw(self, screen):
        pygame.draw.ellipse(screen, COR_INIMIGO, self.rect)
        
        if self.collider_ativo:
            pygame.draw.rect(screen, PRETO, self.rect, 2)