"""Fachada del sistema: encontrar_ruta, instrucciones y reporte en consola."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from megabus.a_star import AStarBusqueda, aristas_a_estaciones
from megabus.carga_datos import RegistroEstaciones, cargar_grafo_desde_json
from megabus.costos import PoliticaCosto
from megabus.heuristica import HeuristicaEuclidiana
from megabus.modelos import AristaDirigida, TipoServicio
from megabus.resolucion_nombres import ResolutorNombreEstacion


@dataclass(frozen=True)
class ResultadoRuta:
    """Salida de `encontrar_ruta`: secuencia, costo e instrucciones narradas."""

    estaciones: tuple[str, ...]
    tiempo_total: float
    instrucciones: tuple[str, ...]


class SistemaRutas:
    """Orquesta carga de datos, resolución de nombres y A*."""

    def __init__(self, ruta_json: str | Path | None = None) -> None:
        self._grafo, self._registro = cargar_grafo_desde_json(ruta_json)
        self._resolutor = ResolutorNombreEstacion(self._registro)
        self._politica = PoliticaCosto()

    def encontrar_ruta(
        self,
        origen: str,
        destino: str,
        *,
        verbose: bool = False,
    ) -> ResultadoRuta:
        ro = self._resolutor.resolver(origen)
        rd = self._resolutor.resolver(destino)
        if verbose:
            if ro.fue_corregido_automaticamente:
                print(f"[Aviso] Origen interpretado como: {ro.nombre_mostrado!r}")
            if rd.fue_corregido_automaticamente:
                print(f"[Aviso] Destino interpretado como: {rd.nombre_mostrado!r}")

        h = HeuristicaEuclidiana(rd.id_canonico)
        astar = AStarBusqueda(self._grafo, self._politica, h)
        res = astar.buscar(ro.id_canonico, rd.id_canonico)
        if res is None:
            raise ValueError(
                f"No hay ruta calculada entre {ro.nombre_mostrado!r} y {rd.nombre_mostrado!r}."
            )

        ids = aristas_a_estaciones(ro.id_canonico, res.aristas)
        nombres = tuple(self._registro.nombre_mostrar(s) for s in ids)
        instrucciones = tuple(
            _construir_instrucciones(res.aristas, self._registro, ro.nombre_mostrado)
        )
        if verbose:
            _imprimir_reporte_trasbordos(instrucciones)

        return ResultadoRuta(
            estaciones=nombres,
            tiempo_total=float(res.costo_total),
            instrucciones=instrucciones,
        )


def encontrar_ruta(
    origen: str,
    destino: str,
    *,
    ruta_json: str | Path | None = None,
    verbose: bool = False,
) -> ResultadoRuta:
    """Atajo con instancia interna perezosa (útil para scripts y demostraciones)."""
    return _sistema_global(ruta_json).encontrar_ruta(origen, destino, verbose=verbose)


_sistema_cache: dict[str | None, SistemaRutas] = {}


def _sistema_global(ruta_json: str | Path | None) -> SistemaRutas:
    clave = str(ruta_json) if ruta_json is not None else None
    if clave not in _sistema_cache:
        _sistema_cache[clave] = SistemaRutas(ruta_json)
    return _sistema_cache[clave]


def _modo_en_texto(tipo: TipoServicio) -> str:
    if tipo == TipoServicio.MEGACABLE:
        return "Megacable"
    if tipo == TipoServicio.TRONCAL:
        return "troncal"
    return "alimentador"


def _construir_instrucciones(
    aristas: tuple[AristaDirigida, ...],
    reg: RegistroEstaciones,
    nombre_origen_mostrado: str,
) -> list[str]:
    if not aristas:
        return [f"Ya se encuentra en {nombre_origen_mostrado}."]

    out: list[str] = []
    i = 0
    while i < len(aristas):
        a = aristas[i]
        segmento = [a]
        j = i + 1
        while j < len(aristas) and aristas[j].linea_id == a.linea_id:
            segmento.append(aristas[j])
            j += 1
        ultimo = segmento[-1]
        modo = _modo_en_texto(a.tipo)
        pivote = nombre_origen_mostrado if i == 0 else reg.nombre_mostrar(a.origen)
        destino_seg = reg.nombre_mostrar(ultimo.destino)
        if i == 0:
            out.append(f"Desde {pivote}, tome {a.nombre_linea} ({modo}) hasta {destino_seg}.")
        elif a.tipo == TipoServicio.MEGACABLE:
            out.append(
                f"Trasbordo detectado en {pivote}: espere el Megacable hacia {destino_seg}."
            )
        else:
            out.append(
                f"Trasbordo detectado en {pivote}: tome {a.nombre_linea} ({modo}) hacia {destino_seg}."
            )
        i = j
    return out


def _imprimir_reporte_trasbordos(instrucciones: tuple[str, ...]) -> None:
    print("\n--- Reporte de ruta (procesos y procedimientos) ---")
    for linea in instrucciones:
        print(linea)
    print("--- Fin del reporte ---\n")
