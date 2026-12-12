import logging

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from routers import crop_rotate, health, watermark

logger = logging.getLogger("imagecraft")

app = FastAPI(
    title="ImageCraft API",
    description="API REST modular para procesamiento y transformación de imágenes.",
    version="0.1.0",
    docs_url=None,
)

FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="12" fill="#0f2042"/>'
    '<rect x="12" y="16" width="40" height="32" rx="4" fill="none" stroke="#ffffff" stroke-width="4"/>'
    '<circle cx="24" cy="28" r="4" fill="#a6192e"/>'
    '<path d="M16 44l10-10 8 8 6-6 8 8" fill="none" stroke="#ffffff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)


def _format_detail_message(detail: object) -> str:
    """Garantiza que `detail` sea siempre un string legible."""
    if isinstance(detail, str) and detail.strip():
        return detail
    if isinstance(detail, (list, dict)):
        return str(detail)
    return "Ha ocurrido un error en la solicitud."


@app.exception_handler(HTTPException)
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Devuelve cualquier error HTTP como {"detail": "mensaje"}."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": _format_detail_message(exc.detail)},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Convierte errores de validación de FastAPI/Pydantic en {"detail": "mensaje"}."""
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
    """Evita fugas de trazas internas y responde con {"detail": "mensaje"}."""
    logger.exception("Error no controlado en %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor."},
    )


@app.get("/", include_in_schema=False)
def redirect_to_docs():
    """Redirige la raíz a la documentación interactiva Swagger."""
    return RedirectResponse(url="/docs")


@app.get("/docs", include_in_schema=False)
def custom_swagger_ui_html():
    """Sirve Swagger UI con el favicon personalizado de ImageCraft."""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
        swagger_favicon_url="/favicon.ico",
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Devuelve el icono personalizado de ImageCraft."""
    return Response(content=FAVICON_SVG, media_type="image/svg+xml")


app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(crop_rotate.router, prefix="/api/v1", tags=["Crop & Rotate"])
app.include_router(watermark.router, prefix="/api/v1", tags=["Watermark"])