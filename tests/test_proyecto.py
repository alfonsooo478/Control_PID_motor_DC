"""Pruebas de buffer, planta, ruido, métricas y gráfico."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from buffer_errores import BufferErrores
from controlador_pid import ControladorPID
from grafico import guardar_respuesta
from main import main, simular
from metricas import calcular_metricas
from planta_motor import PlantaMotor
from procesamiento_recursivo import suma_recursiva


class ProyectoTests(unittest.TestCase):
    """Verifica las decisiones principales de los tres hitos."""

    def test_fifo_y_recursion(self) -> None:
        buffer = BufferErrores(3)
        for valor in (1.0, 2.0, 3.0, 4.0):
            buffer.agregar(valor)
        self.assertEqual(buffer.historial(), (2.0, 3.0, 4.0))
        self.assertEqual(buffer.obtener_error_anterior(), 3.0)
        self.assertEqual(suma_recursiva(()), 0.0)
        self.assertEqual(suma_recursiva((4.0,)), 4.0)
        self.assertEqual(suma_recursiva((4.0, 2.0, 1.0)), 7.0)

    def test_saturacion_y_planta(self) -> None:
        alto = ControladorPID("A", 1.0, 0.0, 0.0, 24.0)
        bajo = ControladorPID("B", 1.0, 0.0, 0.0, 24.0)
        self.assertEqual(alto.calcular_accion(100.0, 0.0, 0.01), 24.0)
        self.assertEqual(bajo.calcular_accion(-100.0, 0.0, 0.01), -24.0)
        motor = PlantaMotor("M", 3000.0, 24.0, 0.5)
        self.assertNotIn("__velocidad_actual", motor.__dict__)
        self.assertEqual(motor.get_velocidad_actual(), 0.0)
        self.assertEqual(motor.aplicar_voltaje(24.0, 0.01), 60.0)
        cargado = PlantaMotor("C", 3000.0, 24.0, 0.5)
        self.assertEqual(
            cargado.aplicar_voltaje(24.0, 0.01, 5.0), 47.5
        )

    def test_ruido_y_arreglos(self) -> None:
        primero = simular(numero_pasos=30, semilla=42)
        segundo = simular(numero_pasos=30, semilla=42)
        self.assertEqual(len(primero), 10)
        for nombre, serie in primero.items():
            self.assertIsInstance(serie, np.ndarray)
            self.assertEqual(serie.shape, (30,))
            self.assertTrue(np.all(np.isfinite(serie)))
            np.testing.assert_array_equal(serie, segundo[nombre])
        np.testing.assert_allclose(
            primero["velocidad_medida"] - primero["ruido"],
            np.r_[0.0, primero["velocidad_real"][:-1]],
        )
        np.testing.assert_array_equal(
            primero["ruido"],
            primero["ruido_gaussiano"] + primero["picos_sensor"],
        )

    def test_pulsos_y_picos(self) -> None:
        datos = simular()
        tiempo = datos["tiempo"]
        carga = datos["carga_equivalente"]
        esperado = ((tiempo >= 2.0) & (tiempo < 2.5)) | (
            (tiempo >= 6.0) & (tiempo < 6.4)
        )
        np.testing.assert_array_equal(carga > 0, esperado)
        self.assertGreater(np.count_nonzero(datos["picos_sensor"]), 0)
        sin_carga = simular(carga_equivalente_v=0.0)
        self.assertLess(
            datos["velocidad_real"][220],
            sin_carga["velocidad_real"][220],
        )

    def test_metricas_y_pdf(self) -> None:
        datos = simular(numero_pasos=100)
        medidas = calcular_metricas(datos, 24.0)
        self.assertGreaterEqual(medidas["sobreimpulso_pct"], 0.0)
        self.assertLessEqual(medidas["saturacion_pct"], 100.0)
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "respuesta.pdf"
            guardar_respuesta(datos, str(ruta))
            self.assertEqual(ruta.read_bytes()[:5], b"%PDF-")

    def test_casos_especiales(self) -> None:
        datos = simular(numero_pasos=5, referencia_rpm=0.0)
        medidas = calcular_metricas(datos, 24.0)
        self.assertIsNone(medidas["sobreimpulso_pct"])
        self.assertIsNone(medidas["establecimiento_2pct_s"])
        with self.assertRaises(ValueError):
            simular(numero_pasos=0)
        datos["voltaje"] = np.array([])
        with self.assertRaises(ValueError):
            calcular_metricas(datos, 24.0)

    def test_salida_legible_de_main(self) -> None:
        salida = StringIO()
        with TemporaryDirectory() as carpeta:
            with patch("main.guardar_respuesta"), redirect_stdout(salida):
                main(Path(carpeta))
        etiqueta = "Tiempo de establecimiento en la banda del 2 % [s]"
        fila = next(
            linea for linea in salida.getvalue().splitlines()
            if linea.startswith(etiqueta)
        )
        self.assertEqual(fila[len(etiqueta):].split(), ["0.90", "7.54"])
        self.assertNotIn("establecimiento_2pct_s:", salida.getvalue())


if __name__ == "__main__":
    unittest.main()
