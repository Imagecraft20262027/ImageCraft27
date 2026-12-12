from io import BytesIO
from typing import Optional, Tuple
from PIL import Image, UnidentifiedImageError

FORMAT_TO_MEDIA_TYPE = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "JPG": "image/jpeg",
    "WEBP": "image/webp",
    "GIF": "image/gif",
    "BMP": "image/bmp",
}


def crop_and_rotate_image(
    image_bytes: bytes,
    left: Optional[int] = None,
    top: Optional[int] = None,
    right: Optional[int] = None,
    bottom: Optional[int] = None,
    angle: float = 0.0,
    expand: bool = True,
) -> Tuple[bytes, str]:
    """Recorta y/o rota una imagen usando Pillow y devuelve (bytes, media_type)."""
    try:
        image = Image.open(BytesIO(image_bytes))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("El archivo enviado no es una imagen válida.") from exc

    output_format = (image.format or "PNG").upper()
    if output_format not in FORMAT_TO_MEDIA_TYPE:
        output_format = "PNG"

    crop_coords = (left, top, right, bottom)
    if any(coord is not None for coord in crop_coords):
        if any(coord is None for coord in crop_coords):
            raise ValueError(
                "Para recortar debes indicar las cuatro coordenadas: "
                "left, top, right y bottom."
            )
        width, height = image.size
        if left < 0 or top < 0 or right > width or bottom > height:
            raise ValueError(
                f"Las coordenadas de recorte exceden las dimensiones de la imagen "
                f"({width}x{height})."
            )
        if left >= right or top >= bottom:
            raise ValueError(
                "Coordenadas inválidas: debe cumplirse left < right y top < bottom."
            )
        image = image.crop((left, top, right, bottom))

    if angle != 0.0:
        image = image.rotate(angle, expand=expand)

    if output_format == "JPEG" and image.mode in ("RGBA", "P"):
        image = image.convert("RGB")

    output_buffer = BytesIO()
    image.save(output_buffer, format=output_format)
    return output_buffer.getvalue(), FORMAT_TO_MEDIA_TYPE[output_format]
