"""Funções e tipo de vetor 3D (consolidado de Estudos Sombreamento/vec3d.py)."""

from dataclasses import dataclass
import math


@dataclass
class Vec3d:
    x: float
    y: float
    z: float


def soma(a: Vec3d, b: Vec3d) -> Vec3d:
    return Vec3d(a.x + b.x, a.y + b.y, a.z + b.z)


def sub(a: Vec3d, b: Vec3d) -> Vec3d:
    return Vec3d(a.x - b.x, a.y - b.y, a.z - b.z)


def escalar(a: Vec3d, s: float) -> Vec3d:
    return Vec3d(a.x * s, a.y * s, a.z * s)


def prod_escalar(a: Vec3d, b: Vec3d) -> float:
    return a.x * b.x + a.y * b.y + a.z * b.z


def prod_vetorial(a: Vec3d, b: Vec3d) -> Vec3d:
    return Vec3d(
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x,
    )


def comprimento(a: Vec3d) -> float:
    return math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z)


def normalizar(a: Vec3d) -> Vec3d:
    comp = comprimento(a)
    if comp == 0:
        return Vec3d(0.0, 0.0, 0.0)
    return Vec3d(a.x / comp, a.y / comp, a.z / comp)
