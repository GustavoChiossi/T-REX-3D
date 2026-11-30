"""Sistema de pontuação, recorde em memória, multiplicador e contagem de obstáculos."""

from config import (
    BONUS_OBSTACULO,
    INCREMENTO_MULTIPLICADOR,
    INTERVALO_PONTOS,
    MULTIPLICADOR_INICIAL,
    TEMPO_THRESHOLD,
)


class Score:
    def __init__(self):
        self.high_score = 0.0
        self.reset()

    def reset(self):
        self.pontos = 0.0
        self.multiplicador = MULTIPLICADOR_INICIAL
        self.tempo_ponto = 0.0
        self.tempo_threshold = 0.0
        self.obstaculos_ultrapassados = 0

    def registrar_ultrapassagem(self):
        self.obstaculos_ultrapassados += 1
        self.pontos += BONUS_OBSTACULO * self.multiplicador
        if self.pontos > self.high_score:
            self.high_score = self.pontos

    def update(self, dt):
        self.tempo_ponto += dt
        self.tempo_threshold += dt
        aumentou_dificuldade = False

        while self.tempo_ponto >= INTERVALO_PONTOS:
            self.tempo_ponto -= INTERVALO_PONTOS
            self.pontos += 1.0 * self.multiplicador
            if self.pontos > self.high_score:
                self.high_score = self.pontos

        if self.tempo_threshold >= TEMPO_THRESHOLD:
            self.tempo_threshold -= TEMPO_THRESHOLD
            self.multiplicador += INCREMENTO_MULTIPLICADOR
            aumentou_dificuldade = True

        return aumentou_dificuldade
