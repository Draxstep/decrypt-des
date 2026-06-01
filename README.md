# Punto 4.1 - Ataque de fuerza bruta sobre hashes DES con sal

## Estructura del proyecto

```text
des_bruteforce_project/
├── README.md
├── outputs/
│   ├── complexity_table.csv
│   └── resolved_hashes.csv
├── report/
│   └── informe_punto_4_1.docx
└── src/
    ├── __init__.py
    ├── bruteforce.py
    ├── complexity.py
    ├── config.py
    ├── exceptions.py
    ├── main.py
    └── utils.py
```

## Ejecución

### Resolver un hash individual
```bash
python -m src.main --salt ok --hash ok/gej3.yEFeI --alphabet lower --length 3
```

### Resolver la tabla completa del taller
```bash
python -m src.main --batch --out-dir outputs
```

### Generar la tabla de complejidad
```bash
python -m src.main --benchmark --out-dir outputs
```

## Observación técnica

El entorno de esta conversación no expone `crypt` como módulo Python, por lo que la implementación usa `libcrypt` vía `ctypes`, que es el equivalente funcional disponible en Linux para reproducir el algoritmo Unix `crypt(3)` con sal de 2 caracteres.
