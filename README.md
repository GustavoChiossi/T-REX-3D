# T-Rex Game 3D — Computação Gráfica (UNIOESTE 2026)

Versão final integrada do **Trabalho 2 de Computação Gráfica**, unindo os três estudos individuais do grupo em uma aplicação modular 3D interativa:

- **Pipeline de Visualização 3D (`Estudos Alvo/`)**: projeção ortográfica em vista frontal pelo método de **Alvy Ray Smith** (`N_L = A·B`, `N_o = N_L·C_o·D_o`, `S = J·K·L·M`), recorte no volume canônico e matrizes homogêneas 4×4 (vetor-linha).
- **Iluminação, Sombreamento e Rasterização (`Estudos Sombreamento/`)**: ocultação de faces traseiras (`N·S <= 0`), rasterização scanline **FillPoly + Z-buffer**, modelo de iluminação local RGB (ambiente, difusa e especular) e os três métodos de sombreamento: **Constante**, **Gouraud** e **Phong**.
- **Mecânica e Ciclo do Jogo (`Estudos Lógica de Jogo/`)**: salto do personagem independente de FPS, obstáculos com geração aleatória, rolamento e quicadas, detecção de colisão 3D esfera × AABB, ciclo Dia/Noite (Sol e Lua em parábola 3D), pontuação com multiplicador, recorde em memória (`HI`), progressão de velocidade e reinício de partida.

---

## Técnicas de Computação Gráfica Implementadas

1. **Modelagem 3D por primitivas**:
   - **T-Rex**: cubo 3D (`malha_cubo`, 4 vértices por face para preservar quinas vivas).
   - **Obstáculos ("cactos" esféricos)**: esferas facetadas por aproximação planar (`malha_esfera` — icosaedro de 20 faces triangulares).
   - **Cactos decorativos de fundo**: prismas retangulares combinados (`malha_cacto`) instanciados em diferentes escalas (`mat_escala`) e orientações (`mat_rotacao_y`).
   - **Terreno**: plano subdividido em ladrilhos 3D com face frontal para espessura.
   - **Sol e Lua**: esferas 3D emissivas posicionadas exatamente na coordenada da fonte de luz pontual.
2. **Transformações geométricas**: translação, rotação (`mat_rotacao_z` no rolamento das esferas e `mat_rotacao_y` nos cactos de fundo) e escala aplicadas via multiplicação matricial.
3. **Pipeline de Alvy Ray Smith**: conversão SRU → Espaço do Olho → Volume Canônico `[-1,1]×[-1,1]×[0,1]` → SRT (pixels), com recorte por bits.
4. **Visibilidade e Rasterização**: *back-face culling* (`N · S <= 0`) + **FillPoly** scanline com interpolação incremental de profundidade (**Z-buffer**).
5. **Iluminação e Sombreamento**:
   - **Constante (Flat)**: iluminação avaliada no centroide e normal de cada face.
   - **Gouraud**: cálculo da normal unitária média por vértice, iluminação nos vértices e interpolação linear das cores RGB no *scanline*.
   - **Phong**: interpolação linear das normais e posições 3D no *scanline*, normalização por pixel e avaliação da função de iluminação completa em cada pixel visível.

---

## Arquitetura do Projeto

```text
T-REX-3D/
├── main.py              # Ponto de entrada da aplicação
├── jogo.py              # Loop principal, estados (ESPERA/JOGANDO/FIM) e renderização
├── config.py            # Parâmetros de tela, câmera ortográfica, física, ciclo e cena
├── cores.py             # Paleta de cores e materiais ópticos (ka, kd, ks, n)
├── vec3d.py             # Tipo Vec3d e operações vetoriais 3D
├── alvyray.py           # Matrizes 4x4 e classe Visualizacao (pipeline Alvy Ray Smith)
├── sombreamento.py      # Iluminação local RGB, normais e sombreamentos Constante/Gouraud
├── malhas.py            # Malhas 3D (cubo, esfera facetada, cacto decorativo)
├── raster.py            # FillPoly scanline + Z-buffer para Constante, Gouraud e Phong
├── score.py             # Pontuação, High Score em memória e multiplicador
├── ui.py                # Nuvens fixas, HUD, botão de sombreamento e colliders 3D
├── entidades/
│   ├── __init__.py
│   ├── jogador.py       # Cubo T-Rex (salto e colisão 3D esfera x AABB)
│   ├── inimigo.py       # Esferas facetadas (deslocamento, rolamento e quicadas)
│   ├── sol.py           # Ciclo Dia/Noite (Sol e Lua em trajetória parabólica 3D)
│   └── cenario.py       # Terreno em ladrilhos 3D e cactos decorativos escalados
├── requirements.txt     # Dependências (pygame, numpy)
└── Estudos */           # Estudos individuais originais mantidos para referência
```

---

## Instalação e Execução

### Pré-requisitos
- Python 3.10 ou superior

### Instalar dependências
```bash
pip install -r requirements.txt
```

### Executar o jogo
```bash
python main.py
```

---

## Controles

| Tecla / Ação | Função |
|---|---|
| `ESPAÇO` | Inicia o jogo / Pula / Reinicia após Game Over |
| `TAB` ou clique no botão | Alterna entre os modos de sombreamento (`constante` → `gouraud` → `phong`) |
| `1` | Seleciona sombreamento **Constante** |
| `2` ou `G` | Seleciona sombreamento **Gouraud** |
| `3` ou `P` | Seleciona sombreamento **Phong** |
| `C` | Mostra / oculta os colliders 3D |
| `F` | Mostra / oculta as arestas das faces (wireframe sobreposto) |
| `ESC` | Fecha o jogo |
