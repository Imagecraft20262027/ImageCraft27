"""Lógica de la marca de agua (texto o logotipo) con Pillow.

No sabe nada de HTTP: recibe imágenes de Pillow y devuelve una imagen de
Pillow, para poder probarla por separado del router.
"""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

POSICIONES = ("top-left", "top-right", "bottom-left", "bottom-right", "center")

# El logotipo ocupa como mucho este porcentaje del ancho de la imagen.
PROPORCION_LOGO = 0.25
# El tamaño del texto es este porcentaje del ancho de la imagen.
PROPORCION_TEXTO = 0.05
# Margen respecto al borde, como porcentaje del lado más corto.
PROPORCION_MARGEN = 0.03


def _calcular_posicion(fondo_size, marca_size, position):
    """Devuelve la coordenada (x, y) de la esquina superior izquierda de la marca."""
    ancho, alto = fondo_size
    ancho_marca, alto_marca = marca_size
    margen = int(min(ancho, alto) * PROPORCION_MARGEN)

    if position == "center":
        return (ancho - ancho_marca) // 2, (alto - alto_marca) // 2

    vertical, horizontal = position.split("-")
    x = margen if horizontal == "left" else ancho - ancho_marca - margen
    y = margen if vertical == "top" else alto - alto_marca - margen
    return max(x, 0), max(y, 0)


def _aplicar_opacidad(capa, opacity):
    """Multiplica el canal alfa de la capa por la opacidad (0 a 1).

    Así se respeta la transparencia que ya tuviera un PNG: lo que era
    transparente sigue siéndolo y lo opaco pasa a ser semitransparente.
    """
    alfa = capa.getchannel("A").point(lambda a: round(a * opacity))
    capa.putalpha(alfa)
    return capa


# Fuentes con tildes y eñes. La fuente que trae Pillow no las tiene, así que
# probamos antes las habituales de Windows, macOS y Linux.
FUENTES_SISTEMA = ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")


@lru_cache(maxsize=32)
def _cargar_fuente(tamano):
    """Carga la fuente una vez por tamaño (buscarla en el sistema es lento)."""
    for nombre in FUENTES_SISTEMA:
        try:
            return ImageFont.truetype(nombre, tamano)
        except OSError:
            continue
    return ImageFont.load_default(size=tamano)


def _crear_capa_texto(text, ancho_imagen):
    """Dibuja el texto en una capa RGBA transparente del tamaño justo."""
    tamano = max(12, int(ancho_imagen * PROPORCION_TEXTO))
    fuente = _cargar_fuente(tamano)
    borde = max(1, tamano // 15)

    # Medimos el texto para crear una capa del tamaño exacto.
    caja = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox(
        (0, 0), text, font=fuente, stroke_width=borde
    )
    ancho, alto = caja[2] - caja[0], caja[3] - caja[1]

    capa = Image.new("RGBA", (ancho, alto), (0, 0, 0, 0))
    ImageDraw.Draw(capa).text(
        (-caja[0], -caja[1]),
        text,
        font=fuente,
        fill=(255, 255, 255, 255),
        stroke_width=borde,
        stroke_fill=(0, 0, 0, 255),  # contorno oscuro: se lee en fondos claros y oscuros
    )
    return capa


def _preparar_logo(logo, ancho_imagen):
    """Pasa el logo a RGBA (conserva su transparencia) y lo reduce si es grande."""
    logo = logo.convert("RGBA")
    ancho_max = max(1, int(ancho_imagen * PROPORCION_LOGO))
    if logo.width > ancho_max:
        nuevo_alto = max(1, round(logo.height * ancho_max / logo.width))
        logo = logo.resize((ancho_max, nuevo_alto), Image.LANCZOS)
    return logo


def aplicar_marca_de_agua(imagen, text=None, logo=None, position="bottom-right", opacity=0.5):
    """Añade una marca de agua de texto o de logotipo a la imagen.

    Si llegan ambos, se usa el logotipo.

    Args:
        imagen: imagen original (Pillow).
        text: texto de la marca de agua.
        logo: imagen del logotipo (Pillow). Si es PNG con transparencia, se respeta.
        position: una de POSICIONES. Por defecto, abajo a la derecha.
        opacity: transparencia de la marca, de 0 (invisible) a 1 (opaca).

    Returns:
        Una nueva imagen RGBA con la marca aplicada.
    """
    if logo is None and not text:
        raise ValueError("Debes indicar un texto o un logotipo.")
    if position not in POSICIONES:
        raise ValueError(f"Posición no válida. Usa una de: {', '.join(POSICIONES)}.")
    if not 0 <= opacity <= 1:
        raise ValueError("La opacidad debe estar entre 0 y 1.")

    base = imagen.convert("RGBA")
    if logo is not None:
        marca = _preparar_logo(logo, base.width)
    else:
        marca = _crear_capa_texto(text, base.width)

    marca = _aplicar_opacidad(marca, opacity)

    capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
    capa.paste(marca, _calcular_posicion(base.size, marca.size, position))
    return Image.alpha_composite(base, capa)
