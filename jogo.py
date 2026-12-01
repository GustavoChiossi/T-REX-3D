"""Classe principal Jogo: integra Alvy Ray Smith, FillPoly/Z-buffer, sombreamento e ciclo do jogo."""

import random

import pygame

from alvyray import Visualizacao
from config import (
    ARESTAS_INICIAL,
    CACTOS_FUNDO,
    COLLIDERS_INICIAL,
    FPS,
    HEIGHT,
    INCREMENTO_VELOCIDADE,
    JANELA_SU,
    JANELA_SV,
    LONGE_F,
    MODOS_SOMBREAMENTO,
    OBSERVADOR,
    PERTO_N,
    PONTO_FOCAL,
    PROGRESSO_INICIAL_ASTRO,
    RAIOS_INIMIGO,
    TEMPO_VOO,
    VELOCIDADE_MAX,
    VELOCIDADE_X_INICIAL,
    WIDTH,
)
from cores import BRANCO, PRETO
from entidades import Astro, GrupoCactosFundo, Inimigo, Jogador, Terreno
from raster import LoteRaster, blitar_buffer, limpar
from score import Score
from ui import (
    criar_nuvens,
    desenhar_botao_sombreamento,
    desenhar_colliders,
    desenhar_hud,
    desenhar_texto,
)
from vec3d import Vec3d


class Jogo:
    ESPERA, JOGANDO, FIM = 0, 1, 2

    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(
            "T-Rex Game 3D - Computacao Grafica (Alvy Ray Smith + FillPoly Z-Buffer)"
        )
        self.clock = pygame.time.Clock()

        self.fonte_hud = pygame.font.SysFont(
            "couriernew,consolas,dejavusansmono,monospace", 28, bold=True
        )
        self.fonte_msg = pygame.font.SysFont(
            "couriernew,consolas,dejavusansmono,monospace", 42, bold=True
        )
        self.fonte_peq = pygame.font.SysFont(
            "couriernew,consolas,dejavusansmono,monospace", 18, bold=True
        )
        self.botao_sombreamento = pygame.Rect(WIDTH - 310, 56, 286, 36)

        # Pipeline ortográfico fixo (matrizes montadas uma única vez)
        self.visao = Visualizacao(
            obs=OBSERVADOR,
            alvo=PONTO_FOCAL,
            up=(0.0, 1.0, 0.0),
            janela_centro=(0.0, 0.0),
            janela_meia=(JANELA_SU, JANELA_SV),
            perto=PERTO_N,
            longe=LONGE_F,
            largura=WIDTH,
            altura=HEIGHT,
        )
        self.dir_olho_vec = Vec3d(*self.visao.direcao_para_olho())

        # Cenário fixo e cactos 3D decorativos em diferentes escalas
        self.nuvens = criar_nuvens()
        self.terreno = Terreno()
        self.terreno.preparar(self.visao)
        self.cactos_fundo = GrupoCactosFundo(CACTOS_FUNDO)
        self.cactos_fundo.preparar(self.visao, self.dir_olho_vec)

        # Overlay translúcido para a tela de Game Over
        self.overlay_morte = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.overlay_morte.fill((150, 0, 0, 140))

        # Entidades dinâmicas e pontuação
        self.astros = [Astro(eh_sol=True), Astro(eh_sol=False)]
        self.idx_astro = 0
        self.astros[self.idx_astro].reset(PROGRESSO_INICIAL_ASTRO)

        self.jogador = Jogador()
        self.inimigos = []
        self.score = Score()

        self.modos = MODOS_SOMBREAMENTO
        self.idx_modo = 0  # inicia em "constante" conforme requisito padrão
        self.mostrar_colliders = COLLIDERS_INICIAL
        self.mostrar_arestas = ARESTAS_INICIAL

        self.estado = self.ESPERA
        self.velocidade = VELOCIDADE_X_INICIAL
        self.timer_spawn = 0.8
        self.tempo_fim = 0.0
        self.running = True

    @property
    def modo_atual(self):
        return self.modos[self.idx_modo]

    def alternar_modo(self):
        self.idx_modo = (self.idx_modo + 1) % len(self.modos)

    def definir_modo(self, nome):
        if nome in self.modos:
            self.idx_modo = self.modos.index(nome)

    def novo_intervalo_spawn(self):
        minimo = TEMPO_VOO + 6.0 / self.velocidade
        return random.uniform(minimo, minimo + 1.35)

    def iniciar_partida(self):
        self.jogador.reset()
        self.inimigos = []
        self.score.reset()
        self.velocidade = VELOCIDADE_X_INICIAL
        self.timer_spawn = 0.7
        self.tempo_fim = 0.0
        self.estado = self.JOGANDO

    def processar_eventos(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    if self.estado == self.ESPERA:
                        self.iniciar_partida()
                        self.jogador.jump()
                    elif self.estado == self.JOGANDO:
                        self.jogador.jump()
                    elif self.estado == self.FIM and self.tempo_fim > 0.3:
                        self.iniciar_partida()
                elif event.key == pygame.K_c:
                    self.mostrar_colliders = not self.mostrar_colliders
                elif event.key == pygame.K_f:
                    self.mostrar_arestas = not self.mostrar_arestas
                elif event.key == pygame.K_TAB:
                    self.alternar_modo()
                elif event.key == pygame.K_1:
                    self.definir_modo("constante")
                elif event.key in (pygame.K_2, pygame.K_g):
                    self.definir_modo("gouraud")
                elif event.key in (pygame.K_3, pygame.K_p):
                    self.definir_modo("phong")
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.botao_sombreamento.collidepoint(event.pos):
                    self.alternar_modo()

    def atualizar(self, dt):
        # O astro luminoso (Sol/Lua) se move continuamente independente dos obstáculos
        astro = self.astros[self.idx_astro]
        astro.update(dt)
        if not astro.selecionado:
            self.idx_astro = (self.idx_astro + 1) % len(self.astros)
            self.astros[self.idx_astro].reset(0.0)

        if self.estado == self.JOGANDO:
            self.jogador.update(dt)

            if self.score.update(dt):
                self.velocidade = min(
                    self.velocidade + INCREMENTO_VELOCIDADE,
                    VELOCIDADE_MAX,
                )

            self.timer_spawn -= dt
            if self.timer_spawn <= 0.0:
                self.inimigos.append(Inimigo(random.choice(RAIOS_INIMIGO)))
                self.timer_spawn = self.novo_intervalo_spawn()

            for inimigo in self.inimigos:
                inimigo.update(dt, self.velocidade)
                if not inimigo.contado and inimigo.x + inimigo.raio < self.jogador.x - self.jogador.lado / 2.0:
                    inimigo.contado = True
                    self.score.registrar_ultrapassagem()
                if self.jogador.checar_colisao(inimigo):
                    self.jogador.vivo = False
                    self.estado = self.FIM
                    self.tempo_fim = 0.0
                    break

            self.inimigos = [i for i in self.inimigos if i.ativo]

        elif self.estado == self.FIM:
            self.tempo_fim += dt

    def desenhar(self):
        astro = self.astros[self.idx_astro]
        estado_luz = astro.estado_iluminacao()
        luz_pos = estado_luz["pos_vec"]
        ila = estado_luz["ila"]
        il = estado_luz["il"]
        modo = self.modo_atual

        # 1. Céu + nuvens fixas no infinito
        self.screen.fill(estado_luz["cor_ceu"])
        self.nuvens.set_alpha(estado_luz["alpha_nuvens"])
        self.screen.blit(self.nuvens, (0, 0))

        # 2. Astro 3D (Sol ou Lua) rasterizado atrás do plano do terreno
        limpar()
        astro.desenhar(self.visao, modo, luz_pos, self.dir_olho_vec, ila, il)
        blitar_buffer(self.screen)

        # 3. Terreno 3D iluminado pelo Sol/Lua (FillPoly + Z-buffer: Constante, Gouraud e Phong)
        self.terreno.desenhar(self.screen, modo, luz_pos, self.dir_olho_vec, ila, il)

        # 4. Cactos decorativos de fundo, Jogador (Cubo) e Inimigos (Esferas) com Z-buffer compartilhado
        arestas = [] if self.mostrar_arestas else None
        limpar()
        self.cactos_fundo.desenhar(
            modo, luz_pos, self.dir_olho_vec, ila, il, arestas_out=arestas
        )
        self.jogador.desenhar(
            self.visao, modo, luz_pos, self.dir_olho_vec, ila, il, arestas_out=arestas
        )
        lote = LoteRaster(modo)
        for inimigo in self.inimigos:
            inimigo.desenhar(
                self.visao, modo, luz_pos, self.dir_olho_vec, ila, il, arestas_out=arestas, lote=lote
            )
        lote.finalizar(luz_pos, self.dir_olho_vec, ila, il)
        blitar_buffer(self.screen)

        if self.mostrar_arestas and arestas:
            for pts in arestas:
                pygame.draw.polygon(self.screen, PRETO, pts, 1)

        if self.mostrar_colliders:
            desenhar_colliders(self.screen, self.visao, self.jogador, self.inimigos)

        # 5. HUD, botão de sombreamento e overlays de estado
        desenhar_hud(
            self.screen,
            (self.fonte_hud, self.fonte_peq),
            self.score,
            self.velocidade,
            modo,
            estado_luz["nome"],
            astro.eh_sol,
        )
        desenhar_botao_sombreamento(
            self.screen, self.fonte_peq, self.botao_sombreamento, modo
        )

        cor_msg = (40, 42, 50) if astro.eh_sol else BRANCO
        if self.estado == self.ESPERA:
            desenhar_texto(
                self.screen,
                "Pressione a barra de espaco para jogar",
                self.fonte_msg,
                (WIDTH // 2, 165),
                cor_msg,
                "centro",
            )
        elif self.estado == self.FIM:
            self.screen.blit(self.overlay_morte, (0, 0))
            desenhar_texto(
                self.screen,
                "G A M E   O V E R",
                self.fonte_msg,
                (WIDTH // 2, HEIGHT // 2 - 30),
                BRANCO,
                "centro",
            )
            desenhar_texto(
                self.screen,
                "Pressione espaco para reiniciar",
                self.fonte_hud,
                (WIDTH // 2, HEIGHT // 2 + 30),
                BRANCO,
                "centro",
            )

        pygame.display.flip()

    def rodar(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.processar_eventos()
            self.atualizar(dt)
            self.desenhar()
