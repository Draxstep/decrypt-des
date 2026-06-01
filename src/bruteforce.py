"""Motor de fuerza bruta y backend criptográfico multiplataforma."""
from __future__ import annotations

import itertools
import logging
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass

# Importamos passlib en lugar de ctypes
from passlib.hash import des_crypt

from .exceptions import CryptBackendError, SearchSpaceError
from .utils import validate_hash, validate_salt

logger = logging.getLogger(__name__)
_worker_backend: "CryptBackend | None" = None


def _search_prefix_task(args: tuple[str, str, str, str, int]) -> tuple[str | None, int]:
    """Busca una porción del espacio de búsqueda en un proceso hijo."""
    global _worker_backend
    prefix, salt, target_hash, alphabet, suffix_length = args
    if _worker_backend is None:
        _worker_backend = CryptBackend()
    attempts = 0
    for suffix_tuple in itertools.product(alphabet, repeat=suffix_length):
        candidate = prefix + "".join(suffix_tuple)
        attempts += 1
        if _worker_backend.hash(candidate, salt) == target_hash:
            return candidate, attempts
    return None, attempts


@dataclass(frozen=True)
class CrackResult:
    """Resultado de una búsqueda exhaustiva."""
    salt: str
    target_hash: str
    alphabet_name: str
    length: int
    password: str | None
    attempts: int
    elapsed_seconds: float
    candidates_per_second: float
    found: bool

    def as_dict(self) -> dict:
        """Convierte el resultado en un diccionario serializable."""
        return {
            "salt": self.salt,
            "target_hash": self.target_hash,
            "alphabet_name": self.alphabet_name,
            "length": self.length,
            "password": self.password or "",
            "attempts": self.attempts,
            "elapsed_seconds": round(self.elapsed_seconds, 6),
            "candidates_per_second": round(self.candidates_per_second, 2),
            "found": self.found,
        }


class CryptBackend:
    """Backend multiplataforma que encapsula el algoritmo crypt de Unix usando passlib."""
    def __init__(self) -> None:
        # Ya no necesitamos cargar .so o .dll
        pass

    def hash(self, password: str, salt: str) -> str:
        """Genera un hash DES con sal para una contraseña dada."""
        salt = validate_salt(salt)
        try:
            # passlib requiere que pasemos la sal directamente
            return des_crypt.using(salt=salt).hash(password)
        except Exception as exc:
            raise CryptBackendError(f"Error al generar el hash con passlib: {exc}") from exc


class BruteForceCracker:
    """Servicio de fuerza bruta con una única responsabilidad: buscar la coincidencia."""
    def __init__(self, backend: CryptBackend | None = None) -> None:
        """Permite inyectar el backend para pruebas o reutilización."""
        self.backend = backend or CryptBackend()

    def crack(self, *, salt: str, target_hash: str, alphabet: str, length: int, alphabet_name: str = "custom") -> CrackResult:
        """Ejecuta la búsqueda exhaustiva sobre el espacio de candidatos."""
        validate_salt(salt)
        validate_hash(target_hash)
        if length <= 0:
            raise SearchSpaceError("La longitud debe ser mayor que cero.")
        if not alphabet:
            raise SearchSpaceError("El alfabeto no puede estar vacío.")

        total_space = len(alphabet) ** length
        attempts = 0
        start = time.perf_counter()
        found_password: str | None = None

        # Para espacios pequeños, un recorrido secuencial es más simple y suficientemente rápido.
        if total_space <= 500_000:
            for candidate_tuple in itertools.product(alphabet, repeat=length):
                candidate = "".join(candidate_tuple)
                attempts += 1
                if self.backend.hash(candidate, salt) == target_hash:
                    found_password = candidate
                    break
        else:
            # Para espacios grandes, dividimos el árbol de búsqueda por prefijos y
            # repartimos el trabajo entre procesos hijos para reducir el tiempo total.
            prefix_len = 1 if length == 5 else 2 if length >= 6 else 1
            suffix_len = length - prefix_len
            prefixes = ["".join(t) for t in itertools.product(alphabet, repeat=prefix_len)]

            max_workers = min(os.cpu_count() or 2, len(prefixes))
            tasks = [(prefix, salt, target_hash, alphabet, suffix_len) for prefix in prefixes]

            with ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(_search_prefix_task, task) for task in tasks]
                for future in as_completed(futures):
                    candidate, used_attempts = future.result()
                    attempts += used_attempts
                    if candidate is not None:
                        found_password = candidate
                        for pending in futures:
                            if not pending.done():
                                pending.cancel()
                        break

        elapsed = time.perf_counter() - start
        cps = attempts / elapsed if elapsed > 0 else float("inf")

        logger.info(
            "evento=crack_complete salt=%s hash=%s length=%s attempts=%s elapsed=%.6f found=%s",
            salt,
            target_hash,
            length,
            attempts,
            elapsed,
            found_password is not None,
        )

        return CrackResult(
            salt=salt,
            target_hash=target_hash,
            alphabet_name=alphabet_name,
            length=length,
            password=found_password,
            attempts=attempts,
            elapsed_seconds=elapsed,
            candidates_per_second=cps,
            found=found_password is not None,
        )

    def benchmark_throughput(self, *, salt: str, alphabet: str, sample_count: int = 250_000) -> float:
        """Mide el rendimiento del backend sin completar una búsqueda total."""
        validate_salt(salt)
        if sample_count <= 0:
            raise SearchSpaceError("La muestra debe ser mayor que cero.")
        if not alphabet:
            raise SearchSpaceError("El alfabeto no puede estar vacío.")

        # Tomamos combinaciones repetidas de un solo carácter para estimar hashes/segundo.
        start = time.perf_counter()
        for idx, ch in zip(range(sample_count), itertools.cycle(alphabet)):
            self.backend.hash(ch, salt)
        elapsed = time.perf_counter() - start
        if elapsed <= 0:
            return float("inf")
        return sample_count / elapsed
