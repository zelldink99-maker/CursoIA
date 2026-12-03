"""Validación de las salidas de la cadena de soporte."""

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError


class ContratoIncumplido(Exception):
    """Un componente entregó un valor fuera de su contrato."""


class Fragmento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fuente: str
    texto: str


def exigir(adaptador: TypeAdapter, valor: object, componente: str) -> None:
    """Valida el valor original y señala el productor si falla."""
    try:
        adaptador.validate_python(valor, strict=True)
    except ValidationError as error:
        problemas = []
        for detalle in error.errors(include_input=False, include_context=False):
            # Las claves extra pueden contener datos arbitrarios.
            ubicacion = ".".join(
                str(parte)
                if isinstance(parte, int) or parte in ("fuente", "texto", "contenido")
                else "<campo>"
                for parte in detalle["loc"]
            )
            problemas.append(f"{ubicacion or 'valor'}: {detalle['msg']}")
        raise ContratoIncumplido(
            f"{componente} no cumple su contrato: {'; '.join(problemas)}"
        ) from None
