"""Lógica de los filtros fotográficos con Pillow (Issue #3).

No sabe nada de HTTP: recibe una imagen de Pillow y devuelve otra imagen de
Pillow, para poder probarla por separado del router.
"""

from PIL import Image, ImageEnhance, ImageOps

FILTROS = ("grayscale", "color", "contrast", "sharpness")

# Intensidad de color, contrast y sharpness (factor de ImageEnhance):
# 1 deja la imagen igual, por debajo de 1 suaviza el efecto y por encima lo refuerza.
INTENSIDAD_MIN = 0.0
INTENSIDAD_MAX = 3.0
INTENSIDAD_POR_DEFECTO = 1.5

_AJUSTES = {
    "color": ImageEnhance.Color,
    "contrast": ImageEnhance.Contrast,
    "sharpness": ImageEnhance.Sharpness,
}


def _tiene_transparencia(imagen):
    """Indica si la imagen tiene canal alfa o un color transparente en su paleta."""
    return imagen.mode in ("RGBA", "LA", "PA") or "transparency" in imagen.info


def aplicar_filtro(imagen, filtro, intensidad=INTENSIDAD_POR_DEFECTO):
    """Aplica un filtro fotográfico a la imagen.

    Args:
        imagen: imagen original (Pillow).
        filtro: uno de FILTROS.
        intensidad: fuerza de color, contrast y sharpness, entre INTENSIDAD_MIN
            e INTENSIDAD_MAX. En grayscale no se usa.

    Returns:
        Una nueva imagen. Si la original tenía transparencia, se conserva.
    """
    if filtro not in FILTROS:
        raise ValueError(f"Filtro no válido. Usa uno de: {', '.join(FILTROS)}.")
    if not INTENSIDAD_MIN <= intensidad <= INTENSIDAD_MAX:
        raise ValueError(
            f"La intensidad debe estar entre {INTENSIDAD_MIN:g} y {INTENSIDAD_MAX:g}."
        )

    # Se trabaja en RGB y la transparencia se aparta para que los ajustes no la alteren.
    alfa = None
    if _tiene_transparencia(imagen):
        alfa = imagen.convert("RGBA").getchannel("A")
    rgb = imagen.convert("RGB")

    if filtro == "grayscale":
        resultado = ImageOps.grayscale(rgb)
    else:
        resultado = _AJUSTES[filtro](rgb).enhance(intensidad)

    if alfa is not None:
        resultado = resultado.convert("LA" if resultado.mode == "L" else "RGBA")
        resultado.putalpha(alfa)
    return resultado
