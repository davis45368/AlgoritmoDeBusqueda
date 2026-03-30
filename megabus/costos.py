"""Política de costos g(n): bases por modo y penalización por trasbordo."""

from __future__ import annotations

from typing import Final

from megabus.modelos import AristaDirigida, TipoServicio

# Centinela: no hay línea previa (inicio del viaje)
LINEA_INICIAL: Final[str] = "__INICIO__"


class PoliticaCosto:
    """
    Reglas de negocio para el costo acumulado al cruzar una arista.
    SRP: solo calcula costos; no conoce el algoritmo de búsqueda.
    """

    def __init__(
        self,
        base_troncal: int = 2,
        base_megacable: int = 3,
        base_alimentador: int = 4,
        penalizacion_trasbordo: int = 5,
    ) -> None:
        self._b_troncal = base_troncal
        self._b_cable = base_megacable
        self._b_alim = base_alimentador
        self._pen = penalizacion_trasbordo

    def costo_base(self, arista: AristaDirigida) -> int:
        if arista.tipo == TipoServicio.TRONCAL:
            return self._b_troncal
        if arista.tipo == TipoServicio.MEGACABLE:
            return self._b_cable
        return self._b_alim

    def costo_arista(self, arista: AristaDirigida, linea_previa: str) -> int:
        """
        Costo del tramo = costo base + penalización si cambia de línea/ruta.
        `linea_previa` debe ser LINEA_INICIAL en el primer movimiento.
        """
        base = self.costo_base(arista)
        if linea_previa == LINEA_INICIAL:
            return base
        if linea_previa == arista.linea_id:
            return base
        return base + self._pen
