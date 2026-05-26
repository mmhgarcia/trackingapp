from fastapi import status


class DomainError(Exception):
    status_code: int = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        if status_code:
            self.status_code = status_code
        super().__init__(self.message)


class TransicionNoPermitidaError(DomainError):
    def __init__(self, estado_actual: str, accion: str):
        super().__init__(
            f"Accion '{accion}' no permitida en el estado actual '{estado_actual}'",
            status_code=status.HTTP_409_CONFLICT,
        )


class PrecondicionFallidaError(DomainError):
    def __init__(self, mensaje: str):
        super().__init__(mensaje, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


class EstadoInvalidoError(DomainError):
    def __init__(self, contenedor_id: str, detalle: str = ""):
        super().__init__(
            f"Estado invalido para contenedor '{contenedor_id}': {detalle}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


class RolNoAutorizadoError(DomainError):
    def __init__(self, rol_requerido: str, roles_usuario: list[str]):
        super().__init__(
            f"Se requiere rol '{rol_requerido}', pero el usuario tiene: {roles_usuario}",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class WorkflowNotFoundError(DomainError):
    def __init__(self, workflow_id: str, version: str | None = None):
        sufijo = f" version={version}" if version else ""
        super().__init__(
            f"Workflow no encontrado: '{workflow_id}'{sufijo}",
            status_code=status.HTTP_404_NOT_FOUND,
        )
