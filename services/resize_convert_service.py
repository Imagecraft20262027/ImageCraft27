import io

from PIL import Image

MAX_DIMENSION = 5000


def procesar_imagen(
    imagen_bytes: bytes,
    width: int | None = None,
    height: int | None = None
) -> Image.Image:
    """
    Abre una imagen y permite cambiar sus dimensiones.

    Si solo se indica width o height, mantiene
    automáticamente la proporción original.
    """

    # Validar las dimensiones recibidas
    if width is not None and width <= 0:
        raise ValueError("La anchura debe ser mayor que 0")

    if height is not None and height <= 0:
        raise ValueError("La altura debe ser mayor que 0")

    # Abrir la imagen
    imagen = Image.open(io.BytesIO(imagen_bytes))

    ancho_original, alto_original = imagen.size

    # Si solo se indica la anchura
    if width is not None and height is None:
        height = max(1, round(alto_original * width / ancho_original))

    # Si solo se indica la altura
    elif height is not None and width is None:
        width = max(1, round(ancho_original * height / alto_original))

    # Redimensionar la imagen
    if width is not None and height is not None:
        # Validar las dimensiones máximas
        if width > MAX_DIMENSION or height > MAX_DIMENSION:
            raise ValueError(
                f"Las dimensiones no pueden superar {MAX_DIMENSION} píxeles"
            )

        imagen = imagen.resize(
            (width, height),
            Image.Resampling.LANCZOS
        )

    return imagen


def convertir_formato(
    imagen: Image.Image,
    formato: str,
    quality: int = 80
) -> bytes:
    """
    Convierte una imagen a PNG, JPEG o WEBP
    y permite ajustar la calidad de compresión
    en JPEG y WEBP.
    """

    formato = formato.upper()

    # Comprobar que el formato está permitido
    if formato not in ("PNG", "JPEG", "WEBP"):
        raise ValueError("Formato no admitido")

    # Validar la calidad
    if not 1 <= quality <= 100:
        raise ValueError("La calidad debe estar entre 1 y 100")

    # PNG no admite el modo de color CMYK
    if formato == "PNG" and imagen.mode == "CMYK":
        imagen = imagen.convert("RGB")

    # JPEG no admite transparencia
    if formato == "JPEG":
        imagen = imagen.convert("RGBA")

        fondo = Image.new("RGBA", imagen.size, "white")

        imagen = Image.alpha_composite(
            fondo, imagen
        ).convert("RGB")

    # Guardar la imagen convertida en memoria
    salida = io.BytesIO()

    if formato in ("JPEG", "WEBP"):
        imagen.save(salida, format=formato, quality=quality)
    else:
        imagen.save(salida, format=formato)

    return salida.getvalue()