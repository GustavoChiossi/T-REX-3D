"""Ponto de entrada do T-Rex Game 3D."""

import pygame

from jogo import Jogo


def main():
    pygame.init()
    jogo = Jogo()
    jogo.rodar()
    pygame.quit()


if __name__ == "__main__":
    main()
