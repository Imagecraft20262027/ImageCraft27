from typing import Optional
from fastapi import APIRouter, File, HTTPException, Query, Response, UploadFile
from services.crop_rotate_service import crop_and_rotate_image
from utils.image_validation import validate_image_upload
router = APIRouter()


@router.post(
    "/crop-rotate",
    summary="Recortar y/o rotar una imagen",
    description=(
        "Permite recortar una imagen indicando las coordenadas "
        "(left, top, right, bottom) y/o rotarla un ángulo en grados "
        "en sentido antihorario usando Pillow."
    ),
    responses={
        200: {"description": "Imagen procesada correctamente."},
        400: {"description": "Imagen inválida o parámetros de recorte incorrectos."},
    },
)
async def crop_rotate_endpoint(
    file: UploadFile = File(..., description="Archivo de imagen a procesar."),
    left: Optional[int] = Query(
        default=None, ge=0, description="Coordenada X izquierda del recorte (px)."
    ),
    top: Optional[int] = Query(
        default=None, ge=0, description="Coordenada Y superior del recorte (px)."
    ),
    right: Optional[int] = Query(
        default=None, gt=0, description="Coordenada X derecha del recorte (px)."
    ),
    bottom: Optional[int] = Query(
        default=None, gt=0, description="Coordenada Y inferior del recorte (px)."
    ),
    angle: float = Query(
        default=0.0, description="Ángulo de rotación en grados (antihorario)."
    ),
    expand: bool = Query(
        default=True,
        description="Si es True, amplía el lienzo para no recortar bordes al rotar.",
    ),
):
    """Endpoint para recortar y/o rotar una imagen."""
    image_bytes = await validate_image_upload(file, field_name="file")
    if not image_bytes:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    try:
        processed_bytes, media_type = crop_and_rotate_image(
            image_bytes=image_bytes,
            left=left,
            top=top,
            right=right,
            bottom=bottom,
            angle=angle,
            expand=expand,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(content=processed_bytes, media_type=media_type)
