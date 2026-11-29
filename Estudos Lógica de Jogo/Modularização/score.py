# Classe Score (pontuação, recorde e multiplicador)

from cores import BRANCO
from config import (
    MULTIPLICADOR_INICIAL,
    INCREMENTO_MULTIPLICADOR,
    TEMPO_THRESHOLD,
    INTERVALO_PONTOS,
)
from ui import desenhar_texto


class Score:
    def __init__(self, fonte, pos, cor=BRANCO):
        self.fonte = fonte
        self.pos = pos
        self.cor = cor
        self.high_score = 0.0
        self.reset()

    def reset(self):
        self.pontos = 0.0
        self.multiplicador = MULTIPLICADOR_INICIAL
        self.tempo_ponto = 0.0
        self.tempo_threshold = 0.0

    def update(self, dt):
        # dt é a variação de tempo desde o último frame (em segundos)
        self.tempo_ponto += dt
        self.tempo_threshold += dt
        aumentou_dificuldade = False

        if self.tempo_ponto >= INTERVALO_PONTOS:
            self.tempo_ponto -= INTERVALO_PONTOS
            self.pontos += 1 * self.multiplicador

            if self.pontos > self.high_score:
                self.high_score = self.pontos

        if self.tempo_threshold >= TEMPO_THRESHOLD:
            self.tempo_threshold -= TEMPO_THRESHOLD
            self.multiplicador += INCREMENTO_MULTIPLICADOR
            aumentou_dificuldade = True

        # Retorna True para o Jogo saber que deve acelerar os inimigos
        return aumentou_dificuldade

    def draw(self, screen):
        # :06d formata o inteiro com 6 dígitos preenchidos com zero (000000)
        texto = f"HI {int(self.high_score):06d} | Pontuação: {int(self.pontos):06d} (x{self.multiplicador:.1f})"
        desenhar_texto(screen, texto, self.fonte, self.pos, self.cor, alinhamento="direita")