"""Resolución robusta de nombres de estación (coincidencia y sugerencias)."""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from megabus.carga_datos import (
    ALIASES_CLAVE_A_CANONICO,
    RegistroEstaciones,
    canonico_para_nombre_mostrar,
    normalizar_clave,
)


@dataclass(frozen=True)
class ResolucionNombre:
    id_canonico: str
    nombre_mostrado: str
    fue_corregido_automaticamente: bool
    sugerencia_previa: str | None


class ResolutorNombreEstacion:
    """
    Acepta variantes ('Estación UTP', typos) y devuelve id canónico.
    Si la similitud es baja, lanza ValueError con sugerencias.
    """

    def __init__(
        self,
        registro: RegistroEstaciones,
        umbral_ratio: float = 0.55,
        autocorregir_unica_fuerte: bool = True,
    ) -> None:
        self._reg = registro
        self._umbral = umbral_ratio
        self._autocorr = autocorregir_unica_fuerte
        # Índice: clave normalizada -> (id, nombre mostrado)
        self._indice: dict[str, tuple[str, str]] = {}
        for cid, nom in registro.pares_id_nombre_mostrado():
            self._indice[normalizar_clave(nom)] = (cid, nom)
            self._indice[normalizar_clave(cid.replace("_", " "))] = (cid, nom)
        for clave_alias, cid in ALIASES_CLAVE_A_CANONICO.items():
            if cid in registro.todos_los_ids():
                self._indice[clave_alias] = (cid, registro.nombre_mostrar(cid))

    def resolver(self, texto_usuario: str) -> ResolucionNombre:
        raw = texto_usuario.strip()
        if not raw:
            raise ValueError("El nombre de estación no puede estar vacío.")

        clave = normalizar_clave(raw)

        if clave in self._indice:
            cid, nm = self._indice[clave]
            return ResolucionNombre(cid, nm, False, None)

        cid_directo = canonico_para_nombre_mostrar(raw)
        if cid_directo in self._reg.todos_los_ids():
            nm = self._reg.nombre_mostrar(cid_directo)
            return ResolucionNombre(cid_directo, nm, False, None)

        candidatos = [normalizar_clave(n) for _, n in self._reg.pares_id_nombre_mostrado()]
        candidatos = sorted(set(candidatos))
        matches = difflib.get_close_matches(clave, candidatos, n=5, cutoff=self._umbral)

        if not matches:
            todos = sorted({n for _, n in self._reg.pares_id_nombre_mostrado()}, key=str.lower)
            raise ValueError(
                f"No se reconoce la estación {raw!r}. "
                f"Ejemplos válidos: {', '.join(todos[:8])}…"
            )

        mejor_clave = matches[0]
        cid, nm = self._indice[mejor_clave]
        ratio = difflib.SequenceMatcher(a=clave, b=mejor_clave).ratio()

        if len(matches) == 1 and self._autocorr and ratio >= 0.72:
            return ResolucionNombre(cid, nm, True, raw)

        if ratio < self._umbral + 0.15:
            nombres_sug = [self._indice[m][1] for m in matches[:5]]
            raise ValueError(
                f"No hay coincidencia clara para {raw!r}. ¿Quiso decir: {', '.join(nombres_sug)}?"
            )

        return ResolucionNombre(cid, nm, True, raw)
