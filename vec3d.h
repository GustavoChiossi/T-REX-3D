#include <cmath>
#pragma once

struct vec3d {
    double x, y, z;
};

inline vec3d soma(vec3d a, vec3d b) {
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

inline vec3d sub(vec3d a, vec3d b) {
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}

inline vec3d escalar(vec3d a, double s) {
    return {a.x * s, a.y * s, a.z * s};
}

inline vec3d vetorial(vec3d a, vec3d b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

inline vec3d normalizar(vec3d a) {
    double len = sqrt(a.x * a.x + a.y * a.y + a.z * a.z);
    return {a.x / len, a.y / len, a.z / len};
}

inline double comprimento(vec3d a) {
    return sqrt(a.x * a.x + a.y * a.y + a.z * a.z);
}