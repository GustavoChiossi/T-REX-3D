"""Reexporta as entidades da cena 3D."""

from .cenario import CactoDecorativo, GrupoCactosFundo, Terreno
from .inimigo import Inimigo
from .jogador import Jogador
from .sol import Astro

__all__ = ["Astro", "CactoDecorativo", "GrupoCactosFundo", "Inimigo", "Jogador", "Terreno"]
