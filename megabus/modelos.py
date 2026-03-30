"""Modelos de dominio: estaciones, aristas y tipos de servicio."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class TipoServicio(str, Enum):
    """Modo de transporte para reglas de costo base."""

    TRONCAL = "troncal"
    MEGACABLE = "megacable"
    ALIMENTADOR = "alimentador"


@dataclass(frozen=True)
class AristaDirigida:
    """Arco en el grafo: un tramo entre dos estaciones con una línea concreta."""

    origen: str
    destino: str
    tipo: TipoServicio
    linea_id: str
    nombre_linea: str


@dataclass(frozen=True)
class Estacion:
    """Estación con id canónico y nombre legible para salida al usuario."""

    id: str
    nombre_mostrar: str
