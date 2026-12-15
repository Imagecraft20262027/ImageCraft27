import io

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image

from services.resize_convert_service import (
    procesar_imagen,
    convertir_formato,
)

from utils.image_validation import validate_image_upload

router = APIRouter()


@router.post(
    "/resize-convert",
    summary="Cambiar tamaño y/o convertir el formato de una imagen",
    description=(
        "Redimensiona una imagen, la convierte a PNG, JPEG o WEBP y permite "
        "ajustar la calidad de compresión.\n\n"
        "- La imagen de entrada debe ser PNG, JPEG o WEBP y no puede superar "
        "los 10 MB.\n"
        "- Si solo se indica `width` o `height`, la otra dimensión se calcula "
        "para mantener la proporción original.\n"
        "- Si no se indica `format`, se conserva el formato original.\n"
        "- Al convertir una imagen con transparencia a JPEG, el fondo "
        "transparente se rellena de blanco.\n"
        "- Las dimensiones finales no pueden superar los 5000 píxeles por lado."
    ),
    response_class=Response,
    responses={
        200: {
            "description": (
                "Imagen procesada correctamente, en el formato de salida "
                "(PNG, JPEG o WEBP)."
            ),
            "content": {
                "image/png": {
                    "schema": {"type": "string", "format": "binary"}
                },
                "image/jpeg": {
                    "schema": {"type": "string", "format": "binary"}
                },
                "image/webp": {
                    "schema": {"type": "string", "format": "binary"}
                },
            },
        },
        400: {
            "description": (
                "El archivo está vacío, supera los 10 MB o no es una imagen "
                "PNG, JPEG o WEBP válida; el formato de salida no está "
                "admitido o las dimensiones superan los 5000 píxeles."
            )
        },
    },
)
async def resize_convert(
    file: UploadFile = File(
        ..., description="Imagen a procesar (PNG, JPEG o WEBP, máximo 10 MB)."
    ),
    width: int | None = Form(
        None,
        gt=0,
        description=(
            "Anchura final en píxeles (máximo 5000). Si solo se indica la "
            "anchura, la altura se ajusta para mantener la proporción."
        ),
    ),
    height: int | None = Form(
        None,
        gt=0,
        description=(
            "Altura final en píxeles (máximo 5000). Si solo se indica la "
            "altura, la anchura se ajusta para mantener la proporción."
        ),
    ),
    format: str | None = Form(
        None,
        description=(
            "Formato de salida: PNG, JPEG o WEBP (no distingue mayúsculas). "
            "Si se omite, se mantiene el formato original."
        ),
    ),
    quality: int = Form(
        80,
        ge=1,
        le=100,
        description=(
            "Calidad de compresión, de 1 (menor tamaño) a 100 (mayor calidad). "
            "Solo afecta a JPEG y WEBP."
        ),
    ),
):
    """
    Permite cambiar las dimensiones, el formato
    y la calidad de compresión de una imagen.
    """

    try:
        # Validar la imagen mediante la función común del proyecto
        imagen_bytes = await validate_image_upload(file)

        # Mantener el formato original si no se indica otro
        if format is None:
            with Image.open(io.BytesIO(imagen_bytes)) as original:
                formato_salida = original.format
        else:
            formato_salida = format.upper()

        # Comprobar el formato de salida
        if formato_salida not in ("PNG", "JPEG", "WEBP"):
            raise ValueError("Formato de salida no admitido")

        # Procesar y convertir la imagen
        with procesar_imagen(imagen_bytes, width, height) as imagen:
            resultado = convertir_formato(
                imagen, formato_salida, quality
            )

        # Devolver la imagen procesada
        return Response(
            content=resultado,
            media_type=f"image/{formato_salida.lower()}"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except (OSError, Image.DecompressionBombError) as error:
        raise HTTPException(
            status_code=400,
            detail="No se ha podido abrir o procesar la imagen"
        ) from error