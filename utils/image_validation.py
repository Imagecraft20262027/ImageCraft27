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

# Configurable por entorno (por defecto 5 MB)
MAX_IMAGE_SIZE_MB = float(os.getenv("MAX_IMAGE_SIZE_MB", "5"))
MAX_IMAGE_SIZE_BYTES = int(MAX_IMAGE_SIZE_MB * 1024 * 1024)


async def validate_and_load_image(
    file: UploadFile,
    field_name: str = "file",
    max_size_bytes: int = MAX_IMAGE_SIZE_BYTES,
) -> Image.Image:
    """Valida formato (PNG, JPEG, WEBP) y tamaño máximo, y devuelve la imagen PIL cargada."""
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
        with Image.open(io.BytesIO(content)) as probe:
            probe.verify()
        imagen = Image.open(io.BytesIO(content))
        imagen.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El campo '{field_name}' no es una imagen válida o está corrupto.",
        )

    detected_format = (imagen.format or "").upper()
    if detected_format not in ALLOWED_PIL_FORMATS:
        allowed_str = ", ".join(sorted(ALLOWED_PIL_FORMATS))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"El campo '{field_name}' tiene formato '{detected_format or 'desconocido'}'. "
                f"Solo se admiten: {allowed_str}."
            ),
        )

    return imagen