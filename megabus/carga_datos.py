"""Carga del JSON, resolución de alias y construcción del grafo + Megacable."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from megabus.grafo import GrafoTransporte
from megabus.modelos import AristaDirigida, TipoServicio

# Línea Megacable (no viene en el JSON base)
MEGACABLE_ESTACIONES = [
    "Parque Olaya (Transferencia)",
    "Terminal",
    "UTP",
    "Las Brisas",
]
MEGACABLE_LINEA_ID = "MC"
MEGACABLE_NOMBRE = "Megacable"


def _sin_acentos(s: str) -> str:
    nk = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nk if not unicodedata.combining(c))


def normalizar_clave(nombre: str) -> str:
    """Clave estable para comparar nombres (sin prefijos comunes)."""
    s = nombre.strip().lower()
    s = _sin_acentos(s)
    for pref in ("estacion ", "estación ", "parada "):
        if s.startswith(pref):
            s = s[len(pref) :]
    s = re.sub(r"\s+", " ", s)
    return s


def slug_desde_nombre(nombre: str) -> str:
    """Id canónico derivado del nombre si no hay alias explícito."""
    s = _sin_acentos(nombre.strip().lower())
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[-\s]+", "_", s).strip("_")
    return s or "estacion"


# Sinónimos explícitos (clave normalizada -> id canónico elegido)
ALIASES_CLAVE_A_CANONICO: dict[str, str] = {
    "cuba": "intercambiador_cuba",
    "intercambiador cuba (guadalupe zapata)": "intercambiador_cuba",
    "intercambiador cuba": "intercambiador_cuba",
    "gobernacion (parque olaya)": "gobernacion_parque_olaya",
    "gobernacion": "gobernacion_parque_olaya",
    "parque olaya (transferencia)": "gobernacion_parque_olaya",
    "intercambiador dqs (c.c progreso)": "intercambiador_dqs",
    "intercambiador dqs": "intercambiador_dqs",
    "intercambiador dosquebradas": "intercambiador_dqs",
    "dosquebradas": "intercambiador_dqs",
    "dosquevradas": "intercambiador_dqs",
    "dsq": "intercambiador_dqs",
    "dqs": "intercambiador_dqs",
    "progreso": "intercambiador_dqs",
    "c.c progreso": "intercambiador_dqs",
    "viaducto cesar gaviria trujillo": "viaducto_cesar_gaviria",
    "viaducto cesar gaviria": "viaducto_cesar_gaviria",
    "viaducto": "viaducto_cesar_gaviria",
    "av. del ferrocarril": "av_ferrocarril",
    "av. ferrocarril": "av_ferrocarril",
    "av. 30 de agosto (maraya)": "av30_maraya",
    "maraya": "av30_maraya",
    "terminal de transportes": "terminal_transportes",
    "terminal": "terminal_transportes",
    "aeropuerto": "aeropuerto_matecana",
    "aeropuerto matecana": "aeropuerto_matecana",
}


def canonico_para_nombre_mostrar(nombre_original: str) -> str:
    clave = normalizar_clave(nombre_original)
    if clave in ALIASES_CLAVE_A_CANONICO:
        return ALIASES_CLAVE_A_CANONICO[clave]
    return slug_desde_nombre(nombre_original)


class RegistroEstaciones:
    """Mantiene id canónico -> mejor nombre para mostrar."""

    def __init__(self) -> None:
        self._nombres: dict[str, str] = {}

    def registrar(self, nombre_listado: str) -> str:
        cid = canonico_para_nombre_mostrar(nombre_listado)
        prev = self._nombres.get(cid, "")
        if len(nombre_listado.strip()) > len(prev):
            self._nombres[cid] = nombre_listado.strip()
        elif cid not in self._nombres:
            self._nombres[cid] = nombre_listado.strip()
        return cid

    def nombre_mostrar(self, cid: str) -> str:
        return self._nombres.get(cid, cid.replace("_", " ").title())

    def todos_los_ids(self) -> set[str]:
        return set(self._nombres.keys())

    def pares_id_nombre_mostrado(self) -> list[tuple[str, str]]:
        return list(self._nombres.items())


def _linea_id_desde_nombre_troncal(nombre: str) -> str:
    if "Troncal 1" in nombre:
        return "T1"
    if "Troncal 2" in nombre:
        return "T2"
    if "Troncal 3" in nombre:
        return "T3"
    return slug_desde_nombre(nombre)[:12]


def _linea_id_desde_ruta(nombre: str) -> str:
    m = re.match(r"Ruta\s*(\d+)", nombre, re.I)
    if m:
        return f"R{m.group(1)}"
    return slug_desde_nombre(nombre)[:12]


def _secuencia_a_aristas(
    secuencia: list[str],
    tipo: TipoServicio,
    linea_id: str,
    nombre_linea: str,
    reg: RegistroEstaciones,
    grafo: GrafoTransporte,
) -> None:
    for i in range(len(secuencia) - 1):
        o = reg.registrar(secuencia[i])
        d = reg.registrar(secuencia[i + 1])
        grafo.agregar_arista(
            AristaDirigida(
                origen=o,
                destino=d,
                tipo=tipo,
                linea_id=linea_id,
                nombre_linea=nombre_linea,
            )
        )


def _megacable_aristas(reg: RegistroEstaciones, grafo: GrafoTransporte) -> None:
    est_ids = [reg.registrar(n) for n in MEGACABLE_ESTACIONES]
    # Bidireccionalidad: ida y regreso con el mismo costo base por tramo
    for i in range(len(est_ids) - 1):
        a, b = est_ids[i], est_ids[i + 1]
        grafo.agregar_arista(
            AristaDirigida(
                origen=a,
                destino=b,
                tipo=TipoServicio.MEGACABLE,
                linea_id=MEGACABLE_LINEA_ID,
                nombre_linea=MEGACABLE_NOMBRE,
            )
        )
        grafo.agregar_arista(
            AristaDirigida(
                origen=b,
                destino=a,
                tipo=TipoServicio.MEGACABLE,
                linea_id=MEGACABLE_LINEA_ID,
                nombre_linea=MEGACABLE_NOMBRE,
            )
        )


def cargar_grafo_desde_json(ruta_json: str | Path | None = None) -> tuple[GrafoTransporte, RegistroEstaciones]:
    """
    Lee data/megabus.json (o ruta indicada), fusiona alias, añade Megacable
    y devuelve el grafo y el registro de nombres para búsqueda difusa.
    """
    base = Path(__file__).resolve().parent.parent
    path = Path(ruta_json) if ruta_json else base / "data" / "megabus.json"
    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    reg = RegistroEstaciones()
    grafo = GrafoTransporte()

    for t in data.get("troncales", []):
        lid = _linea_id_desde_nombre_troncal(t["nombre"])
        nom = t["nombre"]
        _secuencia_a_aristas(t.get("ida", []), TipoServicio.TRONCAL, lid, nom, reg, grafo)
        _secuencia_a_aristas(t.get("regreso", []), TipoServicio.TRONCAL, lid, nom, reg, grafo)

    for r in data.get("rutas", []):
        lid = _linea_id_desde_ruta(r["nombre"])
        nom = r["nombre"]
        _secuencia_a_aristas(r.get("ida", []), TipoServicio.ALIMENTADOR, lid, nom, reg, grafo)
        _secuencia_a_aristas(r.get("regreso", []), TipoServicio.ALIMENTADOR, lid, nom, reg, grafo)

    _megacable_aristas(reg, grafo)

    # Asegurar que Megacable registre nombres aunque coincidan con alias
    for n in MEGACABLE_ESTACIONES:
        reg.registrar(n)

    return grafo, reg
