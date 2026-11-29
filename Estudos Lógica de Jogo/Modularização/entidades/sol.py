import pygame
from config import RAIO_SOL, SOL_Y_BASE, SOL_Y_TOPO, VEL_SOL_X, WIDTH


class Sol:
    def __init__(self, cor):
        self.cor = cor

        self.xv = WIDTH / 2
        self.yv = SOL_Y_TOPO
        self.a = (SOL_Y_BASE - SOL_Y_TOPO) / (WIDTH / 2 + RAIO_SOL) ** 2

        self.reset()

    def reset(self):
        self.centro = pygame.Vector2(WIDTH + RAIO_SOL, SOL_Y_BASE)
        self.vel_x = VEL_SOL_X
        self.selecionado = True

    def update(self):
        self.centro.x += self.vel_x
        self.centro.y = self.a * (self.centro.x - self.xv) ** 2 + self.yv

        # Saindo do mundo
        if self.centro.x <= -RAIO_SOL:
            self.selecionado = False

    def draw(self, screen):
        pygame.draw.circle(screen, self.cor, self.centro, RAIO_SOL)