import io
import os
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

ALLOWED_MIME_TYPES = {
    "image/png": "PNG",
    "image/jpeg": "JPEG",
    "image/webp": "WEBP",
}
ALLOWED_PIL_FORMATS = {"PNG", "JPEG", "WEBP"}

MAX_IMAGE_SIZE_MB = float(os.getenv("MAX_IMAGE_SIZE_MB", "5"))
MAX_IMAGE_SIZE_BYTES = int(MAX_IMAGE_SIZE_MB * 1024 * 1024)


async def validate_image_upload(
    file: UploadFile,
    field_name: str = "file",
    max_size_bytes: int = MAX_IMAGE_SIZE_BYTES,
) -> bytes:
    """Valida formato (PNG, JPEG o WEBP) y tamaño máximo; devuelve los bytes si es válida."""
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        allowed_str = ", ".join(sorted(ALLOWED_PIL_FORMATS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"El campo '{field_name}' tiene un formato no permitido ({file.content_type}). "
                f"Formatos admitidos: {allowed_str}."
            ),
        )

    content = await file.read()
    await file.seek(0)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El archivo en '{field_name}' está vacío.",
        )

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = len(content) / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"El archivo en '{field_name}' supera el tamaño máximo permitido "
                f"({max_mb:.2f} MB; recibido: {actual_mb:.2f} MB)."
            ),
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()
        with Image.open(io.BytesIO(content)) as img:
            detected_format = (img.format or "").upper()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El campo '{field_name}' no es una imagen válida o está corrupto.",
        )

    if detected_format not in ALLOWED_PIL_FORMATS:
        allowed_str = ", ".join(sorted(ALLOWED_PIL_FORMATS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"El campo '{field_name}' tiene formato '{detected_format or 'desconocido'}'. "
                f"Solo se admiten: {allowed_str}."
            ),
        )

    return content