#include <iostream> 
#include <stdio.h>
#include <stdlib.h>
#include <SDL2/SDL.h>
#include <SDL2/SDL_image.h>
#include <SDL2/SDL_timer.h>
#include <vector>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <limits>
#include "vec3d.h"

using namespace std;

#define SCREEN_WIDTH 800
#define SCREEN_HEIGHT 600

struct Vertice {
    vec3d pos;
    vec3d normal;
};

struct Ponto2D {
    int x, y;
    double z; // profundidade para z-buffer
};

struct Cruzamento {
    double x, z;
};

const double XMIN = -8.0, XMAX = 8.0;
const double YMIN = -6.0, YMAX = 6.0;
const int WIDTH = SCREEN_WIDTH;
const int HEIGHT = SCREEN_HEIGHT;

std::vector<uint32_t> buffer(WIDTH * HEIGHT, 0xFFFFFFFF); // AARRGGBB (transparencia, R, G, B)
std::vector<double> zbuffer(WIDTH * HEIGHT, std::numeric_limits<double>::max()); 
std::vector<int> triang;
std::vector<Vertice> verts;

const uint32_t coresFace[6] = { // melhor para ver cada face
    0xFFFF0000, 
    0xFF00AA00,
    0xFFFFFF00,
    0xFFFF00FF,
    0xFFFFA500,
    0xFF808080
};


int cubo(int argc, char* argv[]) {

    // vertices da face frontal do cubo
    verts.push_back({{-1,-1, 1}, {0,0,1}});
    verts.push_back({{ 1,-1, 1}, {0,0,1}});
    verts.push_back({{ 1, 1, 1}, {0,0,1}});
    verts.push_back({{-1, 1, 1}, {0,0,1}});
    // triangulos dessa face
    triang = {0,1,2,  0,2,3};

    // vertices da face traseira do cubo
    verts.push_back({{-1,-1,-1}, {0,0,-1}});
    verts.push_back({{ 1,-1,-1}, {0,0,-1}});
    verts.push_back({{ 1, 1,-1}, {0,0,-1}});
    verts.push_back({{-1, 1,-1}, {0,0,-1}});
    // triangulos dessa face
    // necessario inverter a ordem dos 2 ultimos indices de cada triangulo para que a normal aponte para fora do cubo
    triang.insert(triang.end(), {4,6,5,  4,7,6}); 

    // vertices da face esquerda do cubo
    verts.push_back({{-1,-1,-1}, {-1,0,0}});
    verts.push_back({{-1,-1, 1}, {-1,0,0}});
    verts.push_back({{-1, 1, 1}, {-1,0,0}});
    verts.push_back({{-1, 1,-1}, {-1,0,0}});
    // triangulos dessa face
    triang.insert(triang.end(), {8,9,10,  8,10,11});

    // vertices da face direita do cubo
    verts.push_back({{ 1,-1,-1}, {1,0,0}});
    verts.push_back({{ 1,-1, 1}, {1,0,0}});
    verts.push_back({{ 1, 1, 1}, {1,0,0}});
    verts.push_back({{ 1, 1,-1}, {1,0,0}});
    // triangulos dessa face
    triang.insert(triang.end(), {12,14,13,  12,15,14}); // necessario inverter

    // vertices da face superior do cubo
    verts.push_back({{-1, 1,-1}, {0,1,0}});
    verts.push_back({{-1, 1, 1}, {0,1,0}});
    verts.push_back({{ 1, 1, 1}, {0,1,0}});
    verts.push_back({{ 1, 1,-1}, {0,1,0}});
    // triangulos dessa face
    triang.insert(triang.end(), {16,17,18,  16,18,19});

    // vertices da face inferior do cubo
    verts.push_back({{-1,-1,-1}, {0,-1,0}});
    verts.push_back({{-1,-1, 1}, {0,-1,0}});
    verts.push_back({{ 1,-1, 1}, {0,-1,0}});
    verts.push_back({{ 1,-1,-1}, {0,-1,0}});
    // triangulos dessa face
    triang.insert(triang.end(), {20,22,21,  20,23,22}); // necessario inverter

    /*
    // conferir se as normais apontam para fora (CD x CB)
    for (size_t i = 0; i < triang.size(); i += 3) {
        vec3d A = verts[triang[i]].pos;
        vec3d B = verts[triang[i+1]].pos;
        vec3d C = verts[triang[i+2]].pos;
        vec3d AB = sub(B, A);
        vec3d AC = sub(C, A);
        vec3d normal = vetorial(AB, AC);
        normal = normalizar(normal);
        std::cout << "Normal do triangulo " << i/3 << ": (" << normal.x << ", " << normal.y << ", " << normal.z << ")" << std::endl;
    }
    */

    return 0;
}

void pixel(int x, int y, uint32_t cor) {
    if (x < 0 || x >= WIDTH || y < 0 || y >= HEIGHT) return;
    buffer[y * WIDTH + x] = cor;
}

vec3d rotX(vec3d v, double ang) {
    double c = std::cos(ang), s = std::sin(ang);
    return { v.x, v.y * c - v.z * s, v.y * s + v.z * c };
}

vec3d rotY(vec3d v, double ang) {
    double c = std::cos(ang), s = std::sin(ang);
    return { v.x * c + v.z * s, v.y, -v.x * s + v.z * c };
}

Ponto2D SRT(const vec3d& p) {
    double x = (p.x - XMIN) / (XMAX - XMIN) * WIDTH;
    double y = (1.0 - (p.y - YMIN) / (YMAX - YMIN)) * HEIGHT;
    return { (int)std::lround(x), (int)std::lround(y), p.z };
}

void fillpoly(const std::vector<Ponto2D>& pontos, uint32_t cor) {
    int n = (int)pontos.size();
    if (n < 3) return;

    int yMin = pontos[0].y;
    int yMax = pontos[0].y;
    for (const auto& p : pontos) {
        yMin = std::min(yMin, p.y);
        yMax = std::max(yMax, p.y);
    }

    yMin = std::max(yMin, 0);
    yMax = std::min(yMax, HEIGHT);

    int Ns = yMax - yMin;
    if (Ns <= 0) return;

    std::vector<std::vector<Cruzamento>> tabela(Ns); 
    //std::vector<std::vector<double>> tabelaX(Ns);

    // loop das arestas
    for (int i = 0; i < n; ++i) {
        Ponto2D atual = pontos[i];
        Ponto2D prox = pontos[(i + 1) % n];

        Ponto2D p1, p2;
        if (atual.y < prox.y) { 
            p1 = atual; p2 = prox; 
        }
        else { 
            p1 = prox;  p2 = atual; 
        }

        if (p1.y == p2.y) continue;

        double Tx = (double)(p2.x - p1.x) / (p2.y - p1.y);
        double x = p1.x;

        double Tz = (double)(p2.z - p1.z) / (p2.y - p1.y);
        double z = p1.z;

        int inicio = std::max(p1.y, yMin);
        int fim = std::min(p2.y, yMax);

        x += (inicio - p1.y) * Tx;

        for (int y = inicio; y < fim; ++y) {
            tabela[y - yMin].push_back({x, z});
            x += Tx;
            z += Tz;
        }
    }

    for (int indice = 0; indice < Ns; ++indice) {
        std::vector<Cruzamento>& listaX = tabela[indice];
        std::sort(listaX.begin(), listaX.end(), [](const Cruzamento& a, const Cruzamento& b) { 
            return a.x < b.x; 
        });

        int y = yMin + indice;

        for (size_t j = 0; j + 1 < listaX.size(); j += 2) {
            Cruzamento esq = listaX[j];
            Cruzamento dir = listaX[j + 1];
            
            int xIni = (int)std::ceil(esq.x); 
            int xFim = (int)std::floor(dir.x);

            double Tzspan = 0.0;
            if (dir.x != esq.x) {
                Tzspan = (dir.z - esq.z) / (dir.x - esq.x);
            }
            
            for (int x = xIni; x <= xFim; ++x) {
                double z = esq.z + (x - esq.x) * Tzspan; // interpolacao linear do z
                int idx = y * WIDTH + x;
                
                // menor z é mais prox
                if (x >=0 && x < WIDTH && z < zbuffer[idx]) {
                    zbuffer[idx] = z;
                    pixel(x, y, cor);                
                }
            }
        }
    }
}

/*
void sombConstante(const vec3d& normal, uint32_t cor) {
    double intensidade = std::max(0.0, normal.z); // intensidade baseada na componente z da normal
    uint8_t r = (cor >> 16) & 0xFF;
    uint8_t g = (cor >> 8) & 0xFF;
    uint8_t b = cor & 0xFF;

    r = (uint8_t)(r * intensidade);
    g = (uint8_t)(g * intensidade);
    b = (uint8_t)(b * intensidade);

    cor = (0xFF << 24) | (r << 16) | (g << 8) | b; // reconstruir a cor com a nova intensidade
}
*/

void ilumDifusa(const vec3d& normal, uint32_t& cor) {

    double intensidade = 0.2 + 0.8 * std::max(0.0, normal.z); // intensidade baseada na componente z da normal
    uint8_t r = (cor >> 16) & 0xFF;
    uint8_t g = (cor >> 8) & 0xFF;
    uint8_t b = cor & 0xFF;

    r = (uint8_t)(r * intensidade);
    g = (uint8_t)(g * intensidade);
    b = (uint8_t)(b * intensidade);

    cor = (0xFF << 24) | (r << 16) | (g << 8) | b; // reconstruir a cor com a nova intensidade
}

// cenario estatico 
int main(int argc, char* argv[]) {

    if (SDL_Init(SDL_INIT_VIDEO) < 0) {
        printf("erro ao iniciar o SDL: %s\n", SDL_GetError());
        return 1;
    }
    SDL_Window* window = SDL_CreateWindow("Cenario Estático", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, SCREEN_WIDTH, SCREEN_HEIGHT, SDL_WINDOW_SHOWN);
    if (!window) {
        printf("erro ao criar a janela: %s\n", SDL_GetError());
        SDL_Quit();
        return 1;
    }

    SDL_Renderer* renderer = SDL_CreateRenderer(window, -1, 0);
    SDL_Texture* texture = SDL_CreateTexture(renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, WIDTH, HEIGHT);

    cubo(argc, argv);

    // rotacao rotY (30 graus) depois rotX (20 graus)
    double angY = 30.0 * M_PI / 180.0;
    double angX = 20.0 * M_PI / 180.0;
    for (auto& vert : verts) {
        vert.pos = rotY(vert.pos, angY);
        vert.pos = rotX(vert.pos, angX);

        vert.normal = rotY(vert.normal, angY);
        vert.normal = rotX(vert.normal, angX);
    }

    // fechar a janela quando o usr clicar no botao de fechar
    bool quit = false;
    SDL_Event event;
    while (!quit) {
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) {
                quit = true;
            }
        }

        // loop para preencher a cor de fundo
        for (int y = 0; y < HEIGHT; ++y) {
            for (int x = 0; x < WIDTH; ++x) {
                buffer[y * WIDTH + x] = 0xFF000000;
                zbuffer[y * WIDTH + x] = std::numeric_limits<double>::max(); // resetar z-buffer para cada frame
            }
        }

        /*
        loop de rasterizacao antigo
        // percorrer os triangulos, converter cada posicao e preencher o poligono
        for (size_t i = 0; i < triang.size(); i += 3) {
            std::vector<Ponto2D> tri = {
                SRT(verts[triang[i]].pos), SRT(verts[triang[i + 1]].pos), SRT(verts[triang[i + 2]].pos)
            };

            fillpoly(tri, coresFace[i / 6]);
        }
        */

        for (size_t i = 0; i < triang.size (); i+=6){

            uint32_t cor = coresFace[i / 6];
            ilumDifusa(verts[triang[i]].normal, cor); 
            
            for (size_t j = 0; j < 6; j+=3){

                std::vector<Ponto2D> tri = {
                    SRT(verts[triang[i + j]].pos), 
                    SRT(verts[triang[i + j + 1]].pos), 
                    SRT(verts[triang[i + j + 2]].pos)
                };

                fillpoly(tri, cor);
            }
        }

        // exibir o buffer
        SDL_UpdateTexture(texture, nullptr , buffer.data(), WIDTH * sizeof(uint32_t)); // copia buffer para a textura
        SDL_RenderClear(renderer);
        SDL_RenderCopy(renderer, texture, nullptr , nullptr );
        SDL_RenderPresent(renderer);
    }

    /*
    // teste do vec3d.h
    printf("Teste do vec3d.h\n");
    Vec3d a = {1.0, 2.0, 3.0};
    Vec3d b = {4.0, 5.0, 6.0};
    Vec3d c = soma(a, b);
    printf("Soma: (%.2f, %.2f, %.2f)\n", c.x, c.y, c.z);
    Vec3d d = sub(a, b);
    printf("Subtração: (%.2f, %.2f, %.2f)\n", d.x, d.y, d.z);
    Vec3d e = escalar(a, 2.0);
    printf("Escalar: (%.2f, %.2f, %.2f)\n", e.x, e.y, e.z);
    Vec3d f = vetorial(a, b);
    printf("Vetorial: (%.2f, %.2f, %.2f)\n", f.x, f.y, f.z);
    Vec3d g = normalizar(a);
    printf("Normalizar: (%.2f, %.2f, %.2f)\n", g.x, g.y, g.z);
    double h = comprimento(a);
    printf("Comprimento: %.2f\n", h);
    */

    SDL_DestroyTexture(texture);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();

    return 0;
}