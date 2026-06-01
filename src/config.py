"""Configuración centralizada del laboratorio."""
from __future__ import annotations

from dataclasses import dataclass

# Alfabetos extraídos del script original del profesor (sin los espacios delimitadores de bash)
ALPHABETS: dict[str, str] = {
    "Alfabeto 1": "abcdefghijklmnopqrstuvwxyz",
    "Alfabeto 2": "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "Alfabeto 3": "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ:.;,_+<>?=()/%#",
    "Alfabeto 4": "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ:.;,_+<>?=()/%#0123456789",
}

@dataclass(frozen=True)
class TargetCase:
    """Representa una fila del cuadro del taller."""
    alphabet_name: str
    length: int
    salt: str
    target_hash: str
    expected_password: str | None = None
    notes: str = ""

# Casos del enunciado actualizados con los nombres correctos
TARGETS: list[TargetCase] = [
    TargetCase("Alfabeto 1", 3, "ok", "ok/gej3.yEFeI", "sol", ""),
    TargetCase("Alfabeto 2", 3, "Aa", "Aa40nuCvdYzJA", "TiC", "El Alfabeto 2 del profesor incluía minúsculas y mayúsculas."),
    TargetCase("Alfabeto 3", 3, "k+", "k+FCC/vC42ryg", None, "Inconsistencia técnica: mkpasswd permite el '+', pero passlib lo rechaza por violar el estándar DES."),
    TargetCase("Alfabeto 4", 3, "2K", "2K8b.xipQrzNg", "14#", ""),
    TargetCase("Alfabeto 1", 4, "ko", "kot8Y1NRfX2.w", "alex", ""),
    TargetCase("Alfabeto 1", 5, "4a", "4aibIYop66j9w", "peace", ""),
    TargetCase("Alfabeto 2", 4, "UP", "UPUKXy9WwFGYI", "UPTC", ""),
]