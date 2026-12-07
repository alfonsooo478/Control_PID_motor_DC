"""Pruebas de los escenarios comparados y sus archivos de salida."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from comparacion import IDEAL, PERTURBADO, comparar_escenarios
from exportar_resultados import exportar_json
from main import main, simular
from metricas import calcular_metricas


class ComparacionTests(unittest.TestCase):
    def test_escenarios_con_las_mismas_condiciones(self) -> None:
        with patch("comparacion.simular", wraps=simular) as ejecutar:
            config, escenarios = comparar_escenarios()
        self.assertEqual(ejecutar.call_count, 2)
        inicial = config["estado_inicial"]
        limite = config["limite_voltaje_v"]
        for llamada, nombre in zip(ejecutar.call_args_list, escenarios):
            for clave, valor in (
                ("numero_pasos", config["numero_pasos"]),
                ("paso_tiempo", config["tiempo_muestreo_s"]),
                ("referencia_rpm", config["referencia_rpm"]),
                ("semilla", config["semilla"]),
            ):
                self.assertEqual(llamada.kwargs[clave], valor)
            escenario = escenarios[nombre]
            datos = escenario["series_temporales"]
            self.assertAlmostEqual(
                datos["velocidad_medida"][0] - datos["ruido"][0],
                inicial["velocidad_motor_rpm"],
            )
            self.assertAlmostEqual(datos["voltaje"][0], limite)
            self.assertAlmostEqual(datos["velocidad_real"][0], 60.0)

        ideal = escenarios[IDEAL]["series_temporales"]
        perturbado = escenarios[PERTURBADO]["series_temporales"]
        for clave in ("referencia", "tiempo"):
            np.testing.assert_array_equal(ideal[clave], perturbado[clave])
        for clave in ("ruido", "picos_sensor", "carga_equivalente"):
            self.assertFalse(np.any(ideal[clave]))
            self.assertTrue(np.any(perturbado[clave]))

    def test_indicadores_con_valores_conocidos(self) -> None:
        datos = {
            "tiempo": np.array([1.0, 2.0, 3.0, 4.0]),
            "referencia": np.full(4, 100.0),
            "velocidad_real": np.array([80.0, 104.0, 99.0, 101.0]),
            "error": np.array([100.0, 20.0, -4.0, 1.0]),
            "voltaje": np.array([-23.9995, 23.998, 24.0, 10.0]),
        }
        medidas = calcular_metricas(datos, 24.0)
        esperadas = {
            "velocidad_final_rpm": 101.0,
            "error_final_real_rpm": -1.0,
            "sobreimpulso_pct": 4.0,
            "rmse_rpm": np.sqrt(418.0 / 4.0),
            "establecimiento_2pct_s": 3.0,
            "saturacion_pct": 50.0,
            "voltaje_maximo_v": 24.0,
            "voltaje_minimo_v": -23.9995,
        }
        self.assertEqual(medidas.keys(), esperadas.keys())
        for clave, valor in esperadas.items():
            self.assertAlmostEqual(medidas[clave], valor)
        datos["velocidad_real"][-1] = 97.0
        medidas = calcular_metricas(datos, 24.0)
        self.assertIsNone(medidas["establecimiento_2pct_s"])

    def test_exportacion_json_rechaza_no_finitos(self) -> None:
        config, escenarios = comparar_escenarios()
        config["semilla"] = np.int64(42)
        metricas = escenarios[IDEAL]["metricas"]
        metricas["sobreimpulso_pct"] = None
        metricas["rmse_rpm"] = np.float32(1.25)
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "prueba.json"
            exportar_json(config, escenarios, ruta)
            contenido = json.loads(ruta.read_text(encoding="utf-8"))
            self.assertEqual(contenido["configuracion_general"]["semilla"],
                             42)
            medidas = contenido["escenarios"][IDEAL]["metricas"]
            self.assertIsNone(medidas["sobreimpulso_pct"])
            self.assertEqual(medidas["rmse_rpm"], 1.25)
            for invalido in (np.nan, np.inf, -np.inf):
                metricas["rmse_rpm"] = invalido
                with self.assertRaises(ValueError):
                    exportar_json(config, escenarios, ruta)

    def test_main_exporta_series_y_pdf_vectoriales(self) -> None:
        with TemporaryDirectory() as carpeta, redirect_stdout(StringIO()):
            destino = Path(carpeta)
            main(destino)
            resultados = destino / "resultados"
            archivo = resultados / "resultados_comparacion_pid.json"
            contenido = json.loads(archivo.read_text(encoding="utf-8"))
            config = contenido["configuracion_general"]
            escenarios = contenido["escenarios"]
            self.assertEqual(set(escenarios), {IDEAL, PERTURBADO})
            self.assertEqual(config["ganancias_pid"],
                             {"kp": 0.02, "ki": 0.03, "kd": 0.0001})
            for escenario in escenarios.values():
                series = escenario["series_temporales"]
                self.assertTrue({
                    "tiempo_s", "referencia_rpm", "error_rpm",
                    "velocidad_real_rpm", "velocidad_medida_rpm",
                    "voltaje_control_v", "ruido_rpm", "carga_equivalente_v",
                }.issubset(series))
                for valores in series.values():
                    self.assertEqual(len(valores), config["numero_pasos"])
                    self.assertTrue(np.all(np.isfinite(valores)))
                error = (np.array(series["referencia_rpm"])
                         - series["velocidad_medida_rpm"])
                np.testing.assert_allclose(series["error_rpm"], error)
                self.assertAlmostEqual(series["tiempo_s"][-1],
                                       config["duracion_s"])
                for valor in escenario["metricas"].values():
                    self.assertTrue(valor is None or np.isfinite(valor))

            for ruta in (destino / "respuesta_escalon_pid_ieee.pdf",
                         resultados / "comparacion_escenarios_pid.pdf",
                         resultados / "respuesta_detallada_pid.pdf"):
                pdf = ruta.read_bytes()
                self.assertTrue(pdf.startswith(b"%PDF-"))
                self.assertRegex(pdf, rb"/Type\s*/Page\b")
                self.assertNotRegex(pdf, rb"/Subtype\s*/Image\b")
