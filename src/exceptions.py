"""Excepciones tipadas para mantener responsabilidades separadas."""
from __future__ import annotations


class BruteForceError(Exception):
    """Error base del dominio de fuerza bruta."""


class InvalidSaltError(BruteForceError):
    """Se lanza cuando la sal no cumple el formato esperado."""


class InvalidHashError(BruteForceError):
    """Se lanza cuando el hash no cumple el formato esperado."""


class CryptBackendError(BruteForceError):
    """Se lanza cuando no se puede inicializar el backend criptográfico."""


class SearchSpaceError(BruteForceError):
    """Se lanza cuando el espacio de búsqueda es inválido o vacío."""
