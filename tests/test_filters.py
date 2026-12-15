import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageChops, ImageStat

from main import app
from services.filters_service import FILTROS, aplicar_filtro

client = TestClient(app)

URL = "/api/v1/filters"


def _imagen_de_prueba(modo="RGB", size=(80, 40)):
    """Imagen con dos mitades de colores distintos: así los filtros tienen algo que cambiar."""
    izquierda = (200, 40, 40, 255) if modo == "RGBA" else (200, 40, 40)
    derecha = (40, 40, 200, 128) if modo == "RGBA" else (40, 40, 200)
    imagen = Image.new(modo, size, izquierda)
    imagen.paste(derecha, (size[0] // 2, 0, size[0], size[1]))
    return imagen


def _bytes(imagen, formato="PNG"):
    buffer = io.BytesIO()
    imagen.save(buffer, format=formato)
    return buffer.getvalue()


def _enviar(datos, imagen=None, formato="PNG", nombre="foto.png", tipo="image/png"):
    contenido = _bytes(imagen or _imagen_de_prueba(), formato)
    return client.post(URL, files={"file": (nombre, contenido, tipo)}, data=datos)


def _abrir(response):
    return Image.open(io.BytesIO(response.content))


def _es_gris(imagen):
    """True si en todos los píxeles R, G y B coinciden."""
    r, g, b = imagen.convert("RGB").split()
    return ImageChops.difference(r, g).getbbox() is None and ImageChops.difference(g, b).getbbox() is None


# ---------- Casos correctos ----------

def test_grayscale_devuelve_imagen_en_grises():
    response = _enviar({"filter": "grayscale"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    resultado = _abrir(response)
    assert resultado.mode == "L"
    assert resultado.size == (80, 40)


def test_grayscale_ignora_la_intensidad():
    con_intensidad = _enviar({"filter": "grayscale", "intensity": "3"})
    sin_intensidad = _enviar({"filter": "grayscale"})
    assert con_intensidad.content == sin_intensidad.content


def test_color_a_cero_quita_la_saturacion():
    resultado = _abrir(_enviar({"filter": "color", "intensity": "0"}))
    assert _es_gris(resultado)


def test_color_por_encima_de_uno_satura_mas():
    original = _imagen_de_prueba()
    resultado = _abrir(_enviar({"filter": "color", "intensity": "2"}, original)).convert("RGB")
    # En la mitad roja, el rojo sube y el verde baja respecto al original.
    r, g, _ = resultado.getpixel((5, 5))
    r0, g0, _ = original.getpixel((5, 5))
    assert r > r0 and g < g0


def test_contrast_a_cero_deja_un_solo_tono():
    resultado = _abrir(_enviar({"filter": "contrast", "intensity": "0"})).convert("RGB")
    assert len(resultado.getcolors()) == 1


def test_contrast_por_encima_de_uno_aumenta_el_contraste():
    original = _imagen_de_prueba()
    resultado = _abrir(_enviar({"filter": "contrast", "intensity": "2"}, original))
    desviacion = ImageStat.Stat(resultado.convert("L")).stddev[0]
    desviacion_original = ImageStat.Stat(original.convert("L")).stddev[0]
    assert desviacion > desviacion_original


def test_sharpness_modifica_los_bordes():
    original = _imagen_de_prueba()
    resultado = _abrir(_enviar({"filter": "sharpness", "intensity": "3"}, original)).convert("RGB")
    assert ImageChops.difference(original, resultado).getbbox() is not None


@pytest.mark.parametrize("filtro", ["color", "contrast", "sharpness"])
def test_intensidad_uno_deja_la_imagen_igual(filtro):
    original = _imagen_de_prueba()
    resultado = _abrir(_enviar({"filter": filtro, "intensity": "1"}, original)).convert("RGB")
    assert ImageChops.difference(original, resultado).getbbox() is None


def test_intensidad_por_defecto_aplica_el_filtro():
    original = _imagen_de_prueba()
    response = _enviar({"filter": "color"}, original)
    assert response.status_code == 200
    resultado = _abrir(response).convert("RGB")
    assert ImageChops.difference(original, resultado).getbbox() is not None


@pytest.mark.parametrize(
    "formato, nombre, tipo",
    [("JPEG", "foto.jpg", "image/jpeg"), ("WEBP", "foto.webp", "image/webp")],
)
@pytest.mark.parametrize("filtro", FILTROS)
def test_mantiene_el_formato_original(filtro, formato, nombre, tipo):
    response = _enviar({"filter": filtro}, formato=formato, nombre=nombre, tipo=tipo)
    assert response.status_code == 200
    assert response.headers["content-type"] == tipo
    assert _abrir(response).format == formato


@pytest.mark.parametrize("filtro", FILTROS)
def test_conserva_la_transparencia_del_png(filtro):
    original = _imagen_de_prueba("RGBA")
    resultado = _abrir(_enviar({"filter": filtro}, original))
    assert "A" in resultado.getbands()
    assert resultado.getchannel("A").getextrema() == (128, 255)


# ---------- Errores ----------

def test_filtro_no_valido_indica_los_valores_permitidos():
    response = _enviar({"filter": "sepia"})
    assert response.status_code == 422
    for filtro in FILTROS:
        assert filtro in response.text


def test_sin_filtro_responde_422():
    response = _enviar({})
    assert response.status_code == 422


@pytest.mark.parametrize("intensidad", ["-0.1", "3.5", "abc"])
def test_intensidad_fuera_de_rango_responde_422(intensidad):
    response = _enviar({"filter": "contrast", "intensity": intensidad})
    assert response.status_code == 422


def test_archivo_que_no_es_imagen_responde_400():
    response = client.post(
        URL,
        files={"file": ("notas.txt", b"esto no es una imagen", "text/plain")},
        data={"filter": "grayscale"},
    )
    assert response.status_code == 400


def test_archivo_vacio_responde_400():
    response = client.post(
        URL,
        files={"file": ("vacio.png", b"", "image/png")},
        data={"filter": "grayscale"},
    )
    assert response.status_code == 400


def test_gif_no_se_admite():
    response = _enviar({"filter": "grayscale"}, formato="GIF", nombre="foto.gif", tipo="image/gif")
    assert response.status_code == 400


def test_archivo_de_mas_de_10_mb_responde_400():
    # PNG válido con bytes de relleno al final: Pillow lo abre, pero pesa más de 10 MB.
    contenido = _bytes(_imagen_de_prueba()) + b"\0" * (10 * 1024 * 1024)
    response = client.post(
        URL,
        files={"file": ("grande.png", contenido, "image/png")},
        data={"filter": "grayscale"},
    )
    assert response.status_code == 400


def test_imagen_con_dimensiones_excesivas_responde_400(monkeypatch):
    # Se baja el límite de píxeles de Pillow para simular una imagen enorme sin crearla.
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    response = _enviar({"filter": "grayscale"})
    assert response.status_code == 400


# ---------- Documentación (Swagger) ----------

def test_swagger_muestra_los_campos_filter_e_intensity():
    esquema = client.get("/openapi.json").json()["components"]["schemas"]
    campos = esquema["Body_apply_filter_api_v1_filters_post"]["properties"]
    assert {"file", "filter", "intensity"} == set(campos)
    assert campos["filter"]["enum"] == list(FILTROS)


# ---------- Servicio (sin HTTP) ----------

def test_servicio_rechaza_filtro_desconocido():
    with pytest.raises(ValueError, match="grayscale"):
        aplicar_filtro(_imagen_de_prueba(), "sepia")


def test_servicio_rechaza_intensidad_fuera_de_rango():
    with pytest.raises(ValueError):
        aplicar_filtro(_imagen_de_prueba(), "contrast", 5)
