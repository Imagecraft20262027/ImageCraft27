"""Endpoint de filtros fotográficos: POST /api/v1/filters (Issue #3)."""

import io
from typing import Literal

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response
from PIL import Image

from services.filters_service import (
    INTENSIDAD_MAX,
    INTENSIDAD_MIN,
    INTENSIDAD_POR_DEFECTO,
    aplicar_filtro,
)
from utils.image_validation import validate_image_upload

router = APIRouter()

TIPOS_SALIDA = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def _preparar_para_guardar(imagen: Image.Image, formato: str) -> Image.Image:
    """Ajusta el modo de color a lo que admite cada formato de salida."""
    if formato == "JPEG":  # JPEG no admite transparencia
        return imagen.convert("L" if imagen.mode in ("L", "LA") else "RGB")
    if formato == "WEBP" and imagen.mode in ("L", "LA"):  # WEBP solo guarda en color
        return imagen.convert("RGBA" if imagen.mode == "LA" else "RGB")
    return imagen


@router.post(
    "/filters",
    summary="Aplicar un filtro fotográfico",
    response_class=Response,
    responses={
        200: {
            "description": "Imagen con el filtro aplicado, en el mismo formato que la original.",
            "content": {"image/png": {}, "image/jpeg": {}, "image/webp": {}},
        },
        400: {"description": "El archivo está vacío, supera 10 MB o no es una imagen PNG, JPEG o WEBP válida."},
        422: {"description": "Filtro o intensidad no válidos; el mensaje indica los valores permitidos."},
    },
)
async def apply_filter(
    file: UploadFile = File(..., description="Imagen a la que se aplica el filtro (PNG, JPEG o WEBP)."),
    # Los nombres coinciden con los de la Issue #3. No se usa alias porque en esta versión
    # de FastAPI Swagger mostraría el nombre interno y las peticiones desde /docs fallarían.
    filter: Literal["grayscale", "color", "contrast", "sharpness"] = Form(  # noqa: A002
        ...,
        description="Filtro a aplicar: grayscale (escala de grises), color (saturación), "
        "contrast (contraste) o sharpness (nitidez).",
    ),
    intensity: float = Form(
        INTENSIDAD_POR_DEFECTO,
        ge=INTENSIDAD_MIN,
        le=INTENSIDAD_MAX,
        description="Fuerza de color, contrast y sharpness: 1 deja la imagen igual, "
        "menos de 1 suaviza el efecto y más de 1 lo refuerza. No se usa en grayscale.",
    ),
):
    """Aplica un filtro a la imagen y la devuelve.

    - `grayscale` convierte la imagen a escala de grises.
    - `color`, `contrast` y `sharpness` ajustan saturación, contraste y nitidez según `intensity`.
    - La imagen se devuelve en su mismo formato (PNG, JPEG o WEBP).
    """
    # Validación común del proyecto (PR #11): vacío, tamaño máximo y formato admitido
    contenido = await validate_image_upload(file, field_name="file")
    imagen = Image.open(io.BytesIO(contenido))
    resultado = aplicar_filtro(imagen, filter, intensity)

    formato = imagen.format
    salida = io.BytesIO()
    _preparar_para_guardar(resultado, formato).save(salida, format=formato)
    return Response(content=salida.getvalue(), media_type=TIPOS_SALIDA[formato])
