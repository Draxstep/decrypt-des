"""Utilidades pequeñas y puras para validación, formateo y salida."""
from __future__ import annotations

import csv
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Iterable, Sequence

from .config import ALPHABETS
from .exceptions import InvalidHashError, InvalidSaltError


# Formato típico de Unix DES crypt: dos caracteres de sal + 11 caracteres de hash.
CRYPT_DES_RE = re.compile(r"^[!-~]{13}$")


def get_alphabet(name: str) -> str:
    """Obtiene un alfabeto predefinido por nombre."""
    if name not in ALPHABETS:
        raise ValueError(f"Alfabeto desconocido: {name}")
    return ALPHABETS[name]


def validate_salt(salt: str) -> str:
    """Valida que la sal tenga exactamente dos caracteres imprimibles de crypt."""
    if not isinstance(salt, str) or len(salt) != 2:
        raise InvalidSaltError("La sal DES debe tener exactamente 2 caracteres.")
    if not re.fullmatch(r"[!-~]{2}", salt):
        raise InvalidSaltError("La sal solo puede contener caracteres válidos de crypt(3).")
    return salt


def validate_hash(target_hash: str) -> str:
    """Valida el formato clásico de un hash DES de 13 caracteres."""
    if not isinstance(target_hash, str) or not CRYPT_DES_RE.fullmatch(target_hash):
        raise InvalidHashError("El hash no tiene el formato esperado de crypt DES (13 caracteres).")
    return target_hash


def human_seconds(value: float) -> str:
    """Convierte segundos a una representación legible."""
    if value < 1:
        return f"{value:.4f} s"
    if value < 60:
        return f"{value:.2f} s"
    minutes, seconds = divmod(value, 60)
    if minutes < 60:
        return f"{int(minutes)} min {seconds:.1f} s"
    hours, minutes = divmod(minutes, 60)
    return f"{int(hours)} h {int(minutes)} min {seconds:.1f} s"


def write_csv(path: str | Path, rows: Sequence[dict] | Sequence[object]) -> None:
    """Escribe una lista de diccionarios o dataclasses en CSV."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    normalized: list[dict] = []
    for item in rows:
        if is_dataclass(item):
            normalized.append(asdict(item))
        elif isinstance(item, dict):
            normalized.append(item)
        else:
            normalized.append(dict(item))

    if not normalized:
        out_path.write_text("", encoding="utf-8")
        return

    fieldnames = list(normalized[0].keys())
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(normalized)


def banner(text: str) -> str:
    """Construye un separador visual sencillo para consola."""
    return f"{'=' * 12} {text} {'=' * 12}"
