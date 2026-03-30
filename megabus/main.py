"""Rutas Megabus: modo interactivo o demos fijas.

- Interactivo (por defecto): ``python -m megabus.main`` — pide origen y destino.
- Demos: ``python -m megabus.main --demo``
"""

from __future__ import annotations

import argparse
import sys

from megabus.sistema import encontrar_ruta


def _mostrar_resultado(origen: str, destino: str, *, verbose: bool = True) -> None:
    r = encontrar_ruta(origen, destino, verbose=verbose)
    print("Estaciones:", " → ".join(r.estaciones))
    print("Tiempo total estimado (unidades):", r.tiempo_total)
    print("Instrucciones:")
    for paso in r.instrucciones:
        print(" •", paso)


def _demo(titulo: str, origen: str, destino: str, verbose: bool = True) -> None:
    print(f"\n{'=' * 60}\n{titulo}\n{'=' * 60}")
    _mostrar_resultado(origen, destino, verbose=verbose)


def _leer_linea_no_vacia(etiqueta: str) -> str:
    while True:
        s = input(etiqueta).strip()
        if s:
            return s
        print("Debe escribir un texto no vacío. Inténtelo de nuevo.")


def _modo_interactivo() -> None:
    print("Indique origen y destino (el sistema puede corregir nombres aproximados).")
    origen = _leer_linea_no_vacia("Estación o punto de origen: ")
    destino = _leer_linea_no_vacia("Estación o punto de destino: ")
    print(f"\n{'=' * 60}\nRuta solicitada\n{'=' * 60}")
    try:
        _mostrar_resultado(origen, destino, verbose=True)
    except ValueError as e:
        print(str(e))


def _ejecutar_demos() -> None:
    _demo(
        "Cuba → UTP (alimentador directo o alternativas según costo A*)",
        "Intercambiador Cuba",
        "UTP",
    )
    _demo(
        "Entrada difusa: 'Estación UTP' desde Cuba",
        "Intercambiador Cuba",
        "Estación UTP",
    )
    _demo(
        "Troncal hacia Dosquebradas con posible uso de red alimentadora",
        "Intercambiador Cuba (Guadalupe Zapata)",
        "Intercambiador DQS (C.C Progreso)",
        verbose=True,
    )


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Buscar ruta entre estaciones (A*). Sin argumentos: modo interactivo.",
    )
    p.add_argument(
        "--demo",
        action="store_true",
        help="Ejecutar las tres demostraciones predefinidas en lugar de pedir origen/destino.",
    )
    return p.parse_args()


def _configurar_salida_utf8() -> None:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except (OSError, ValueError):
        pass


if __name__ == "__main__":
    _configurar_salida_utf8()
    args = _parse_args()
    if args.demo:
        _ejecutar_demos()
    else:
        try:
            _modo_interactivo()
        except KeyboardInterrupt:
            print("\nOperación cancelada.")
            sys.exit(130)
