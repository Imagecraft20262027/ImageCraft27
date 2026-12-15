from fastapi import FastAPI, Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import RedirectResponse
# Los manejadores globales de errores se centralizan en core/exception_handlers.py
from core.exception_handlers import register_exception_handlers
from routers import crop_rotate, filters, health, resize_convert, watermark

app = FastAPI(
    title="ImageCraft API",
    description="API REST modular para procesamiento y transformación de imágenes.",
    version="0.1.0",
    docs_url=None,
)

register_exception_handlers(app)

FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="12" fill="#0f2042"/>'
    '<rect x="12" y="16" width="40" height="32" rx="4" '
    'fill="none" stroke="#ffffff" stroke-width="4"/>'
    '<circle cx="24" cy="28" r="4" fill="#a6192e"/>'
    '<path d="M16 44l10-10 8 8 6-6 8 8" '
    'fill="none" stroke="#ffffff" stroke-width="4" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>'
)


@app.get("/", include_in_schema=False)
def redirect_to_docs():
    """Redirects the root endpoint to Swagger documentation."""
    return RedirectResponse(url="/docs")


@app.get("/docs", include_in_schema=False)
def custom_swagger_ui_html():
    """Serves Swagger UI with the custom ImageCraft favicon."""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
        swagger_favicon_url="/favicon.ico",
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Returns the custom ImageCraft favicon."""
    return Response(
        content=FAVICON_SVG,
        media_type="image/svg+xml",
    )


# Register API routers
app.include_router(
    health.router,
    prefix="/api/v1",
    tags=["Health"],
)

app.include_router(
    crop_rotate.router,
    prefix="/api/v1",
    tags=["Crop & Rotate"],
)

app.include_router(
    watermark.router,
    prefix="/api/v1",
    tags=["Watermark"],
)

app.include_router(
    resize_convert.router,
    prefix="/api/v1",
    tags=["Resize & Convert"],
)

app.include_router(
    filters.router,
    prefix="/api/v1",
    tags=["Filters"],
)