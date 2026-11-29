# Funções auxiliares de interface (só desenhar texto kkkkk)
from cores import BRANCO


def desenhar_texto(screen, texto, fonte, pos, cor=BRANCO, alinhamento="esquerda"):
    # True ativa o anti-aliasing (letras suaves)
    superficie = fonte.render(str(texto), True, cor)

    if alinhamento == "centro":
        rect = superficie.get_rect(center=pos)
    elif alinhamento == "direita":
        rect = superficie.get_rect(topright=pos)
    else:
        rect = superficie.get_rect(topleft=pos)

    screen.blit(superficie, rect)