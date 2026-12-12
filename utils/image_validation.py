import io
from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

ALLOWED_MIME_TYPES = {
    "image/png": "PNG",
    "image/jpeg": "JPEG",
    "image/webp": "WEBP",
}
ALLOWED_PIL_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB (ajustable pregunta  el equipo)


async def validate_image_upload(
    file: UploadFile,
    max_size_bytes: int = MAX_IMAGE_SIZE_BYTES,
) -> bytes:
    """Valida formato (PNG, JPEG, WEBP) y tamaño máximo; devuelve los bytes si es válida."""
    if file.content_type not in ALLOWED_MIME_TYPES:
        allowed_str = ", ".join(sorted(ALLOWED_PIL_FORMATS))
        received = file.content_type or "desconocido"
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Formato no soportado ({received}). Solo se permiten imágenes: {allowed_str}.",
        )

    content = await file.read()
    await file.seek(0)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo de imagen está vacío.",
        )

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = len(content) / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=(
                f"La imagen supera el tamaño máximo permitido ({max_mb:.2f} MB). "
                f"Tamaño recibido: {actual_mb:.2f} MB."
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
            detail="El archivo no es una imagen válida o está corrupto.",
        )

    if detected_format not in ALLOWED_PIL_FORMATS:
        allowed_str = ", ".join(sorted(ALLOWED_PIL_FORMATS))
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"El contenido real del archivo ({detected_format or 'desconocido'}) no es válido. "
                f"Solo se permiten: {allowed_str}."
            ),
        )

    return content