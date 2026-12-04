"""Selección explícita del modelo para la cadena de soporte."""

from servicio import config
from servicio.cadena import ModeloSimulado


class ModeloNoDisponible(Exception):
    """El modelo solicitado no puede atender la consulta."""


class ModeloReal:
    """Representa el cliente Gemini pendiente de integrar en soporte."""

    nombre = "real"

    @staticmethod
    def motivo_no_disponible() -> str | None:
        if not config.modelo_configurado():
            return "falta GEMINI_API_KEY"
        return "el cliente de Gemini aún no está integrado"

    def generar(self, prompt: str) -> str:
        motivo = self.motivo_no_disponible()
        raise ModeloNoDisponible(motivo or "el cliente de Gemini aún no está integrado")


class ModeloRespaldo(ModeloSimulado):
    nombre = "respaldo"


def elegir_modelo() -> ModeloSimulado | ModeloReal:
    if config.modelo_pedido() != "real":
        return ModeloSimulado()

    motivo = ModeloReal.motivo_no_disponible()
    if motivo is None:
        return ModeloReal()
    if config.respaldo_permitido():
        return ModeloRespaldo()
    raise ModeloNoDisponible(motivo)
