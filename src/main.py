"""Interfaz de línea de comandos para el laboratorio."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .bruteforce import BruteForceCracker
from .complexity import ComplexityRow, combinations_count, estimate_seconds_from_rate, pretty_rate
from .config import ALPHABETS, TARGETS
from .utils import banner, get_alphabet, human_seconds, write_csv
from .exceptions import CryptBackendError


class StructuredFormatter(logging.Formatter):
    """Formato simple tipo evento=valor para que el log sea legible y trazable."""
    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        return base


def setup_logging() -> None:
    """Configura logging de consola con un nivel informativo por defecto."""
    handler = logging.StreamHandler(sys.stdout)
    formatter = StructuredFormatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def parse_args() -> argparse.Namespace:
    """Define los argumentos admitidos por el programa principal."""
    parser = argparse.ArgumentParser(
        description="Ataque de fuerza bruta sobre hashes Unix DES con sal de 2 caracteres.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--salt", help="Sal de 2 caracteres.")
    parser.add_argument("--hash", dest="target_hash", help="Hash DES de 13 caracteres.")
    parser.add_argument("--alphabet", choices=sorted(ALPHABETS.keys()), default="Alfabeto 1", help="Alfabeto base.")
    parser.add_argument("--length", type=int, default=3, help="Longitud de la contraseña a probar.")
    parser.add_argument("--batch", action="store_true", help="Resuelve la tabla completa del taller.")
    parser.add_argument("--benchmark", action="store_true", help="Genera la tabla de complejidad y tiempos.")
    parser.add_argument("--out-dir", default="outputs", help="Directorio de salida de CSV y artefactos.")
    return parser.parse_args()


def crack_one(cracker: BruteForceCracker, *, salt: str, target_hash: str, alphabet_name: str, length: int) -> dict:
    """Ejecuta un caso individual y devuelve una fila lista para CSV."""
    alphabet = get_alphabet(alphabet_name)
    result = cracker.crack(
        salt=salt,
        target_hash=target_hash,
        alphabet=alphabet,
        length=length,
        alphabet_name=alphabet_name,
    )
    return result.as_dict()


def run_batch(cracker: BruteForceCracker) -> list[dict]:
    """Resuelve todas las filas del taller y acumula el resultado."""
    rows: list[dict] = []
    for case in TARGETS:
        logging.info(
            "evento=target_case salt=%s hash=%s alphabet=%s length=%s",
            case.salt,
            case.target_hash,
            case.alphabet_name,
            case.length,
        )
        try:
            row = crack_one(
                cracker,
                salt=case.salt,
                target_hash=case.target_hash,
                alphabet_name=case.alphabet_name,
                length=case.length,
            )
            row["expected_password"] = case.expected_password or ""
            row["notes"] = case.notes
            rows.append(row)
        except CryptBackendError as e:
            logging.error("evento=crack_error salt=%s error='%s'", case.salt, str(e))
            
            rows.append({
                "salt": case.salt,
                "target_hash": case.target_hash,
                "alphabet_name": case.alphabet_name,
                "length": case.length,
                "password": "ERROR DE FORMATO",
                "attempts": 0,
                "elapsed_seconds": 0.0,
                "candidates_per_second": 0.0,
                "found": False,
                "expected_password": case.expected_password or "",
                "notes": f"Fallo en backend: {e}"
            })
    return rows


def build_complexity_rows(cracker: BruteForceCracker) -> list[ComplexityRow]:
    """Construye la tabla de complejidad con una referencia de rendimiento medida."""
    # Cambiamos "lower" por "Alfabeto 1"
    base_alphabet_name = "Alfabeto 1"
    base_alphabet = get_alphabet(base_alphabet_name)
    
    # Medimos la tasa sobre un micro-benchmark para estimar el coste de búsquedas largas.
    rate = cracker.benchmark_throughput(salt="zz", alphabet=base_alphabet, sample_count=100_000)

    rows: list[ComplexityRow] = []
    for length in (2, 4, 6):
        combos = combinations_count(len(base_alphabet), length)
        est = estimate_seconds_from_rate(combos, rate)
        measured = None
        if length in (2, 4):
            # Las longitudes 2 y 4 se pueden medir directamente con casos de prueba.
            target_password = "z" * length
            target_hash = cracker.backend.hash(target_password, "zz")
            measured_row = cracker.crack(
                salt="zz",
                target_hash=target_hash,
                alphabet=base_alphabet,
                length=length,
                alphabet_name=base_alphabet_name,
            )
            measured = measured_row.elapsed_seconds
            est = estimate_seconds_from_rate(combos, measured_row.candidates_per_second)
        rows.append(
            ComplexityRow(
                length=length,
                alphabet_name=base_alphabet_name,
                alphabet_size=len(base_alphabet),
                combinations=combos,
                measured_seconds=measured,
                estimated_seconds_len6=est if length == 6 else None,
            )
        )
    return rows


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Imprime una tabla ASCII simple, suficiente para consola y capturas."""
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def fmt(row: list[str]) -> str:
        return " | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(row))

    print(fmt(headers))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(fmt(row))


def main() -> int:
    """Punto de entrada principal."""
    setup_logging()
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cracker = BruteForceCracker()

    if args.batch:
        print(banner("RESOLUCIÓN DE HASHES"))
        rows = run_batch(cracker)
        write_csv(out_dir / "resolved_hashes.csv", rows)
        printable = []
        for row in rows:
            printable.append([
                row["alphabet_name"],
                str(row["length"]),
                row["salt"],
                row["target_hash"],
                row["password"] or "NO ENCONTRADA",
            ])
        print_table(["alfabeto", "longitud", "sal", "hash", "contraseña"], printable)

    if args.benchmark:
        print(banner("TABLA DE COMPLEJIDAD"))
        rows = build_complexity_rows(cracker)
        csv_rows = [r.as_dict() for r in rows]
        write_csv(out_dir / "complexity_table.csv", csv_rows)
        printable = []
        for row in rows:
            printable.append([
                str(row.length),
                row.alphabet_name,
                str(row.combinations),
                human_seconds(row.measured_seconds) if row.measured_seconds is not None else "",
                human_seconds(row.estimated_seconds_len6) if row.estimated_seconds_len6 is not None else "",
            ])
        print_table(["longitud", "alfabeto", "combinaciones", "tiempo real", "estimado len6"], printable)

    if args.salt and args.target_hash:
        print(banner("CASO INDIVIDUAL"))
        row = crack_one(
            cracker,
            salt=args.salt,
            target_hash=args.target_hash,
            alphabet_name=args.alphabet,
            length=args.length,
        )
        print_table(
            ["sal", "hash", "alfabeto", "longitud", "contraseña", "tiempo"],
            [[row["salt"], row["target_hash"], row["alphabet_name"], str(row["length"]), row["password"] or "NO ENCONTRADA", human_seconds(row["elapsed_seconds"])]],
        )

    if not (args.batch or args.benchmark or (args.salt and args.target_hash)):
        print("No se indicó ninguna acción. Use --batch, --benchmark o --salt/--hash.")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
