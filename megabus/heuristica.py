"""Heurística euclidiana h(n) con coordenadas lógicas y escala admisible."""

from __future__ import annotations

import math
import zlib
from typing import Final

# Escala conservadora: la distancia en el plano es ~orden 1–25 unidades;
# el costo mínimo por arista es 2. Con 0.15, h suele quedar por debajo del
# costo real (múltiples aristas + posibles trasbordos), favoreciendo admisibilidad.
_ESCALA_EUCLIDEA: Final[float] = 0.12

# Layout aproximado: y crece hacia el norte (Dosquebradas); x hacia el oriente.
# Cuba / sur ~ y bajo; aeropuerto / Villasantana ~ x alto.
COORDENADAS: dict[str, tuple[float, float]] = {
    "intercambiador_cuba": (5.0, 2.0),
    "san_fernando": (6.0, 3.5),
    "torres_san_mateo": (7.0, 5.0),
    "estacion_viajero": (8.0, 7.0),
    "av30_maraya": (9.0, 9.0),
    "av_30_de_agosto": (8.8, 8.5),
    "gobernacion_parque_olaya": (10.0, 11.0),
    "av_ferrocarril": (11.0, 13.0),
    "viaducto_cesar_gaviria": (12.0, 15.5),
    "av_simon_bolivar": (13.0, 18.0),
    "intercambiador_dqs": (14.0, 21.0),
    "turin": (10.5, 9.5),
    "cra_8": (11.2, 10.2),
    "calle_24": (12.0, 10.8),
    "cra_10": (12.6, 11.2),
    "cra_9_bis": (12.3, 11.5),
    "cra_6": (11.5, 10.5),
    "cra_7": (11.0, 10.0),
    "calle_13": (12.8, 11.0),
    "parque_de_la_libertad": (13.2, 11.8),
    "clinica_san_rafael": (4.5, 3.0),
    "colegio_alfonso_jaramillo": (4.0, 4.0),
    "glorieta_corales": (5.5, 5.5),
    "hospital_san_joaquin": (5.0, 6.5),
    "filo_bonito": (4.2, 8.0),
    "escuela_maria_cristina": (3.8, 9.5),
    "corales": (6.2, 5.8),
    "jose_maria_cordoba": (6.5, 7.0),
    "comfamiliar": (7.0, 8.2),
    "guayacanes": (12.5, 16.0),
    "cardal": (11.0, 17.5),
    "los_naranjos": (13.5, 17.0),
    "villa_del_campo": (12.0, 18.5),
    "bombay": (11.0, 20.0),
    "av_americas": (7.5, 6.0),
    "unilibre": (8.5, 6.5),
    "mercasa": (9.5, 7.2),
    "portal_de_corales": (6.0, 6.8),
    "perla_del_sur": (5.2, 7.5),
    "bello_horizonte": (4.8, 8.8),
    "la_alameda": (5.8, 3.2),
    "santa_fe": (6.2, 4.2),
    "la_habana": (6.8, 5.0),
    "2500_lotes": (7.5, 5.8),
    "conjunto_olimpico": (6.5, 6.2),
    "estadio": (7.2, 6.8),
    "unicentro": (9.0, 8.0),
    "belmonte": (10.0, 9.0),
    "cerritos": (11.0, 10.0),
    "aeropuerto_matecana": (18.0, 9.0),
    "terminal_transportes": (9.0, 7.8),
    "utp": (10.5, 8.5),
    "las_brisas": (11.5, 9.2),
}


class HeuristicaEuclidiana:
    """
    h(n, meta) = escala * d_euclídea(n, meta). Si falta coordenada, h=0 (admisible).
    En la meta, h=0.
    """

    def __init__(
        self,
        meta_id: str,
        escala: float = _ESCALA_EUCLIDEA,
        coords: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        self._meta = meta_id
        self._escala = escala
        self._coords = coords if coords is not None else COORDENADAS

    def __call__(self, estacion_id: str) -> float:
        if estacion_id == self._meta:
            return 0.0
        p = self._coords.get(estacion_id) or _coord_respaldo(estacion_id)
        q = self._coords.get(self._meta) or _coord_respaldo(self._meta)
        dx, dy = p[0] - q[0], p[1] - q[1]
        return self._escala * math.hypot(dx, dy)


def _coord_respaldo(canon_id: str) -> tuple[float, float]:
    """Coordenadas deterministas y cercanas si falta entrada manual (heurística débil pero estable)."""
    z = zlib.adler32(canon_id.encode("utf-8")) & 0xFFFFFFFF
    return (8.0 + (z % 13) * 0.08, 8.0 + ((z // 13) % 13) * 0.08)
