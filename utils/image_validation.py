import io
from typing import Final

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

DEFAULT_MAX_SIZE_BYTES: Final[int] = 10 * 1024 * 1024  # 10 MB

ALLOWED_MIME_TYPES: Final[set[str]] = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
}

ALLOWED_PIL_FORMATS: Final[set[str]] = {
    "PNG",
    "JPEG",
    "WEBP",
}


def _normalize_content_type(content_type: str | None) -> str:
    """Extrae el tipo MIME base en minúsculas sin parámetros (p. ej. '; charset=...')."""
    if not content_type:
        return ""
    return content_type.split(";", 1)[0].strip().lower()


async def validate_image_upload(
    file: UploadFile,
    field_name: str = "file",
    max_size_bytes: int = DEFAULT_MAX_SIZE_BYTES,
) -> bytes:
    """Valida que un archivo subido no esté vacío, respete el tamaño y sea PNG, JPEG o WEBP."""
    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{field_name}' está vacío.",
        )

    if len(content) > max_size_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{field_name}' supera el tamaño máximo permitido ({max_size_bytes} bytes).",
        )

    normalized_mime = _normalize_content_type(file.content_type)
    if normalized_mime and normalized_mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{field_name}' tiene un tipo de contenido no admitido ({normalized_mime}).",
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()
        with Image.open(io.BytesIO(content)) as img:
            pil_format = (img.format or "").upper()
            img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{field_name}' no contiene una imagen válida.",
        ) from exc

    if pil_format not in ALLOWED_PIL_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"El campo '{field_name}' tiene un formato de imagen no admitido ({pil_format}).",
        )

    if hasattr(file, "seek"):
        await file.seek(0)

    return content
