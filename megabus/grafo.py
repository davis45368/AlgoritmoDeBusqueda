"""Grafo dirigido de la red de transporte."""

from __future__ import annotations

from collections import defaultdict

from megabus.modelos import AristaDirigida


class GrafoTransporte:
    """Adyacencias salientes por id de estación canónica."""

    def __init__(self) -> None:
        self._salientes: dict[str, list[AristaDirigida]] = defaultdict(list)

    def agregar_arista(self, arista: AristaDirigida) -> None:
        self._salientes[arista.origen].append(arista)

    def vecinos(self, estacion_id: str) -> list[AristaDirigida]:
        return list(self._salientes.get(estacion_id, ()))

    def estaciones(self) -> set[str]:
        ids: set[str] = set(self._salientes.keys())
        for lista in self._salientes.values():
            for a in lista:
                ids.add(a.destino)
        return ids
