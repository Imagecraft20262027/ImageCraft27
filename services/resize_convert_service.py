from PIL import Image
import io


def procesar_imagen(
    imagen_bytes: bytes,
    width: int | None = None,
    height: int | None = None
):
    """
    Abre una imagen y permite cambiar sus dimensiones.

    Si solo se indica width o height, mantiene
    automáticamente la proporción original.
    """

    imagen = Image.open(io.BytesIO(imagen_bytes))

    ancho_original, alto_original = imagen.size

    # Si solo se indica la anchura
    if width is not None and height is None:
        height = round(alto_original * width / ancho_original)

    # Si solo se indica la altura
    elif height is not None and width is None:
        width = round(ancho_original * height / alto_original)

    # Si se indica al menos una dimensión,
    # redimensionamos la imagen
    if width is not None and height is not None:
        imagen = imagen.resize(
            (width, height),
            Image.Resampling.LANCZOS
        )

    return imagen


def convertir_formato(
    imagen: Image.Image,
    formato: str
) -> bytes:
    """
    Convierte una imagen a PNG, JPEG o WEBP
    y devuelve su contenido en bytes.
    """

    formato = formato.upper()

    # Comprobar que el formato está permitido
    if formato not in ("PNG", "JPEG", "WEBP"):
        raise ValueError("Formato no admitido")

    # JPEG no admite transparencia
    if formato == "JPEG":
        imagen = imagen.convert("RGBA")

        fondo = Image.new("RGBA", imagen.size, "white")

        imagen = Image.alpha_composite(
            fondo, imagen
        ).convert("RGB")

    # Guardar la imagen convertida en memoria
    salida = io.BytesIO()

    imagen.save(salida, format=formato)

    return salida.getvalue()