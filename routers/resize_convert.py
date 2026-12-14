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
    response_class=Response,
    responses={
        200: {
            "description": "Imagen procesada correctamente",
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
        400: {"description": "Imagen o parámetros incorrectos"},
    },
)
async def resize_convert(
    file: UploadFile = File(...),
    width: int | None = Form(None, gt=0),
    height: int | None = Form(None, gt=0),
    format: str | None = Form(None),
    quality: int = Form(80, ge=1, le=100)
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