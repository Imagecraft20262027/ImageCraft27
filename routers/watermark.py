"""Endpoint de marca de agua: POST /api/v1/watermark (Issue #2)."""

import io
from typing import Literal, Optional, Union

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from starlette.datastructures import UploadFile as StarletteUploadFile

from services.watermark_service import aplicar_marca_de_agua

router = APIRouter()

TIPOS_SALIDA = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


async def _leer_imagen(archivo: UploadFile, nombre_campo: str) -> Image.Image:
    """Lee un archivo subido y lo abre con Pillow, o responde 400 si no es una imagen."""
    contenido = await archivo.read()
    try:
        imagen = Image.open(io.BytesIO(contenido))
        imagen.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{nombre_campo}' no es una imagen válida.",
        )
    return imagen


@router.post(
    "/watermark",
    summary="Añadir marca de agua",
    response_class=Response,
    responses={
        200: {
            "description": "Imagen con la marca de agua, en el mismo formato que la original.",
            "content": {"image/png": {}, "image/jpeg": {}, "image/webp": {}},
        },
        400: {"description": "Falta el texto y el logotipo, o algún archivo no es una imagen válida."},
    },
)
async def add_watermark(
    file: UploadFile = File(..., description="Imagen a la que se añade la marca de agua (PNG, JPEG o WEBP)."),
    text: Optional[str] = Form(None, description="Texto de la marca de agua. Obligatorio si no se envía `logo`."),
    # Union con str: algunos clientes envían logo="" cuando no se adjunta archivo.
    logo: Union[UploadFile, str, None] = File(
        None, description="Logotipo de la marca de agua. Si es un PNG con transparencia, esta se respeta."
    ),
    position: Literal["top-left", "top-right", "bottom-left", "bottom-right", "center"] = Form(
        "bottom-right", description="Dónde colocar la marca: una esquina o el centro."
    ),
    opacity: float = Form(0.5, ge=0, le=1, description="Opacidad de la marca: 0 es invisible y 1 totalmente opaca."),
):
    """Superpone un texto o un logotipo sobre la imagen y la devuelve.

    - Hay que enviar `text` o `logo`; si llegan los dos, se usa el logotipo.
    - La imagen se devuelve en su mismo formato (PNG, JPEG o WEBP); cualquier otro formato se devuelve como PNG.
    """
    # Un logo vacío ("" o sin nombre de archivo) cuenta como que no se ha enviado.
    # Ojo: el archivo llega como UploadFile de Starlette (la clase base), no la de FastAPI.
    if not isinstance(logo, StarletteUploadFile) or not logo.filename:
        logo = None
    text = text.strip() if text else None

    if not text and logo is None:
        raise HTTPException(status_code=400, detail="Debes enviar un texto (text) o un logotipo (logo).")

    imagen = await _leer_imagen(file, "file")
    imagen_logo = await _leer_imagen(logo, "logo") if logo is not None else None

    resultado = aplicar_marca_de_agua(imagen, text=text, logo=imagen_logo, position=position, opacity=opacity)

    formato = imagen.format if imagen.format in TIPOS_SALIDA else "PNG"
    if formato == "JPEG":
        resultado = resultado.convert("RGB")  # JPEG no admite transparencia

    salida = io.BytesIO()
    resultado.save(salida, format=formato)
    return Response(content=salida.getvalue(), media_type=TIPOS_SALIDA[formato])
