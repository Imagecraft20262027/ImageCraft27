import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("imagecraft")


def _format_detail_message(detail: object) -> str:
    """Garantiza que `detail` sea siempre un string legible."""
    if isinstance(detail, str) and detail.strip():
        return detail
    if isinstance(detail, (list, dict)):
        return str(detail)
    return "Ha ocurrido un error en la solicitud."


def register_exception_handlers(app: FastAPI) -> None:
    """Registra los manejadores globales de excepciones en la instancia de FastAPI."""

    @app.exception_handler(HTTPException)
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": _format_detail_message(exc.detail)},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        messages = []
        for err in exc.errors():
            loc = " -> ".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Dato no válido.")
            messages.append(f"{loc}: {msg}" if loc else msg)

        summary = "; ".join(messages) if messages else "Datos de entrada no válidos."
        return JSONResponse(
            status_code=422,
            content={"detail": f"Error de validación en la solicitud: {summary}"},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado en %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Error interno del servidor."},
        )