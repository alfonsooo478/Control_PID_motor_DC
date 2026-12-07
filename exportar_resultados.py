"""Exportación de la comparación a un archivo JSON."""

import json
from pathlib import Path

import numpy as np

NOMBRES_SERIES = {
    "tiempo": "tiempo_s",
    "referencia": "referencia_rpm",
    "error": "error_rpm",
    "velocidad_real": "velocidad_real_rpm",
    "velocidad_medida": "velocidad_medida_rpm",
    "voltaje": "voltaje_control_v",
    "ruido": "ruido_rpm",
    "ruido_gaussiano": "ruido_gaussiano_rpm",
    "picos_sensor": "picos_sensor_rpm",
    "carga_equivalente": "carga_equivalente_v",
}


def _convertir_numpy(valor: object) -> object:
    if isinstance(valor, np.ndarray):
        return valor.tolist()
    if isinstance(valor, np.generic):
        return valor.item()
    raise TypeError(f"Tipo no compatible con JSON: {type(valor).__name__}")


def exportar_json(configuracion: dict, escenarios: dict, ruta: Path) -> None:
    """Guarda configuración, series e indicadores como JSON estricto."""
    contenido = {"configuracion_general": configuracion, "escenarios": {}}
    for nombre, escenario in escenarios.items():
        series = {
            destino: escenario["series_temporales"][origen]
            for origen, destino in NOMBRES_SERIES.items()
        }
        contenido["escenarios"][nombre] = {
            "perturbaciones": escenario["perturbaciones"],
            "metricas": escenario["metricas"],
            "series_temporales": series,
        }
    texto = json.dumps(
        contenido, ensure_ascii=False, indent=2, allow_nan=False,
        default=_convertir_numpy,
    )
    ruta.write_text(texto + "\n", encoding="utf-8")
