"""Búsqueda A* sobre estado (estación, línea_previa) con heapq."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from typing import Callable, Hashable, Iterable

from megabus.costos import LINEA_INICIAL, PoliticaCosto
from megabus.grafo import GrafoTransporte
from megabus.modelos import AristaDirigida


@dataclass(frozen=True)
class EstadoBusqueda:
    """Estado ampliado: dónde estamos y con qué línea llegamos (afecta trasbordo)."""

    estacion: str
    linea_previa: str


@dataclass(frozen=True)
class ResultadoAStar:
    """Camino óptimo como secuencia de aristas (para reconstruir estaciones e instrucciones)."""

    aristas: tuple[AristaDirigida, ...]
    costo_total: float


class AStarBusqueda:
    """
    A* en grafo con costo dependiente del último servicio tomado.
    La cola de prioridad ordena por f = g + h (mínimo primero).
    """

    def __init__(
        self,
        grafo: GrafoTransporte,
        politica: PoliticaCosto,
        heuristica: Callable[[str], float],
    ) -> None:
        self._grafo = grafo
        self._politica = politica
        self._h = heuristica

    def buscar(self, inicio: str, meta: str) -> ResultadoAStar | None:
        if inicio == meta:
            return ResultadoAStar(aristas=(), costo_total=0.0)

        inicio_estado = EstadoBusqueda(inicio, LINEA_INICIAL)

        # g_score[(estacion, linea_previa)] = costo mínimo conocido hasta ese estado
        g_score: dict[EstadoBusqueda, float] = {inicio_estado: 0.0}
        came_from: dict[EstadoBusqueda, tuple[EstadoBusqueda, AristaDirigida]] = {}

        # --- Cola de prioridad (heapq) ---
        # heapq en Python es un min-heap: heap[0] es el elemento mínimo.
        # Empujamos tuplas (f_score, contador, estado):
        #   - f_score = g + h: criterio principal de A* (expandir lo más "prometedor").
        #   - contador: desempate estable. Sin él, si dos estados tienen el mismo f,
        #     Python compararía el tercer elemento (EstadoBusqueda). Eso forzaría orden
        #     entre dataclasses por campos; además mezclar empates es más claro con un
        #     entero monótono que garantiza orden total y comportamiento determinista.
        contador = 0
        # Cada elemento: (f, contador, estado, g_al_momento_de_encolar).
        # Si más tarde relajamos el mismo `estado` con un g menor, las entradas viejas
        # del heap quedan obsoletas: al desencolar, ignoramos si g_score[estado] != g_al_encolar.
        heap: list[tuple[float, int, EstadoBusqueda, float]] = []
        h0 = self._h(inicio)
        heapq.heappush(heap, (0.0 + h0, contador, inicio_estado, 0.0))
        contador += 1

        while heap:
            _f, _, actual, g_al_encolar = heapq.heappop(heap)
            if g_score.get(actual, float("inf")) != g_al_encolar:
                continue

            if actual.estacion == meta:
                # h(meta)=0 => f=g al llegar a la meta; con h admisible y h(meta)=0,
                # la primera extracción de cualquier estado cuya estación es meta es óptima.
                path_edges = self._reconstruir_aristas(came_from, actual)
                return ResultadoAStar(aristas=tuple(path_edges), costo_total=g_score[actual])

            for arista in self._grafo.vecinos(actual.estacion):
                siguiente = EstadoBusqueda(arista.destino, arista.linea_id)
                tentative_g = g_score[actual] + self._politica.costo_arista(
                    arista, actual.linea_previa
                )

                if tentative_g < g_score.get(siguiente, float("inf")):
                    came_from[siguiente] = (actual, arista)
                    g_score[siguiente] = tentative_g
                    f = tentative_g + self._h(arista.destino)
                    heapq.heappush(heap, (f, contador, siguiente, tentative_g))
                    contador += 1

        return None

    def _reconstruir_aristas(
        self,
        came_from: dict[EstadoBusqueda, tuple[EstadoBusqueda, AristaDirigida]],
        fin: EstadoBusqueda,
    ) -> list[AristaDirigida]:
        edges: list[AristaDirigida] = []
        cur = fin
        while cur in came_from:
            prev, arista = came_from[cur]
            edges.append(arista)
            cur = prev
        edges.reverse()
        return edges


def aristas_a_estaciones(inicio: str, aristas: Iterable[AristaDirigida]) -> list[str]:
    out = [inicio]
    for a in aristas:
        out.append(a.destino)
    return out
