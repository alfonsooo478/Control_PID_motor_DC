"""Medición de velocidad del motor, con ruido opcional en RPM."""

from componente_control import ComponenteControl


class Sensor(ComponenteControl):
    """Conserva la última velocidad medida en RPM."""

    def __init__(self, identificador: str) -> None:
        super().__init__(identificador)
        self.ultima_medicion = 0.0

    def medir(self, velocidad_real: float, ruido: float = 0.0) -> float:
        """Registra la velocidad real más el ruido de medición en RPM."""
        self.ultima_medicion = velocidad_real + ruido
        return self.ultima_medicion
