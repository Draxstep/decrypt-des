"""Análisis de complejidad y estimación temporal para fuerza bruta."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ComplexityRow:
    """Fila de la tabla de complejidad."""
    length: int
    alphabet_name: str
    alphabet_size: int
    combinations: int
    measured_seconds: float | None
    estimated_seconds_len6: float | None

    def as_dict(self) -> dict:
        """Serializa la fila a un diccionario apto para CSV."""
        return {
            "length": self.length,
            "alphabet_name": self.alphabet_name,
            "alphabet_size": self.alphabet_size,
            "combinations": self.combinations,
            "measured_seconds": "" if self.measured_seconds is None else round(self.measured_seconds, 6),
            "estimated_seconds_len6": "" if self.estimated_seconds_len6 is None else round(self.estimated_seconds_len6, 6),
        }


def combinations_count(alphabet_size: int, length: int) -> int:
    """Calcula el tamaño del espacio de búsqueda."""
    return alphabet_size ** length


def estimate_seconds_from_rate(combinations: int, candidates_per_second: float) -> float:
    """Estimación directa de tiempo con base en la tasa observada."""
    if candidates_per_second <= 0:
        return float("inf")
    return combinations / candidates_per_second


def pretty_rate(candidates_per_second: float) -> str:
    """Formatea la tasa de candidatos por segundo."""
    if candidates_per_second >= 1_000_000:
        return f"{candidates_per_second / 1_000_000:.2f} M cands/s"
    if candidates_per_second >= 1_000:
        return f"{candidates_per_second / 1_000:.2f} K cands/s"
    return f"{candidates_per_second:.2f} cands/s"
