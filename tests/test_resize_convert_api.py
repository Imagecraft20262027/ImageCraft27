"""Pruebas del endpoint POST /api/v1/resize-convert.

`tests/test_resize_convert.py` prueba las funciones del servicio; aquí se prueba
el endpoint completo (petición HTTP -> respuesta), con casos correctos y de error.
"""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from main import app

client = TestClient(app, raise_server_exceptions=False)

URL = "/api/v1/resize-convert"


def _imagen_bytes(formato="PNG", size=(80, 60), modo="RGB", color=(10, 20, 200)):
    """Crea una imagen de un solo color en memoria y devuelve sus bytes."""
    buffer = io.BytesIO()
    Image.new(modo, size, color).save(buffer, format=formato)
    return buffer.getvalue()


def _post(imagen=None, nombre="foto.png", mime="image/png", **datos):
    """Envía una imagen (por defecto un PNG de 80x60) con los campos de formulario indicados."""
    contenido = _imagen_bytes() if imagen is None else imagen
    return client.post(URL, files={"file": (nombre, contenido, mime)}, data=datos)


def _abrir(response):
    return Image.open(io.BytesIO(response.content))


def _assert_error_json(response, status):
    """Todos los errores siguen el formato {"detail": "<texto>"}."""
    assert response.status_code == status
    body = response.json()
    assert list(body.keys()) == ["detail"]
    assert isinstance(body["detail"], str) and body["detail"]
    return body["detail"]


# ---------- Casos correctos ----------

def test_sin_parametros_devuelve_la_misma_imagen_en_png():
    response = _post()
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    resultado = _abrir(response)
    assert resultado.format == "PNG"
    assert resultado.size == (80, 60)


def test_solo_anchura_mantiene_la_proporcion():
    response = _post(width="40")
    assert response.status_code == 200
    assert _abrir(response).size == (40, 30)


def test_solo_altura_mantiene_la_proporcion():
    response = _post(height="30")
    assert response.status_code == 200
    assert _abrir(response).size == (40, 30)


def test_anchura_y_altura_cambian_la_proporcion():
    response = _post(width="20", height="50")
    assert response.status_code == 200
    assert _abrir(response).size == (20, 50)


@pytest.mark.parametrize(
    "formato, content_type",
    [("png", "image/png"), ("JPEG", "image/jpeg"), ("webp", "image/webp")],
)
def test_convierte_a_cada_formato_admitido(formato, content_type):
    response = _post(format=formato)
    assert response.status_code == 200
    assert response.headers["content-type"] == content_type
    assert _abrir(response).format == formato.upper()


def test_mantiene_el_formato_original_si_no_se_indica_otro():
    response = _post(_imagen_bytes("JPEG"), nombre="foto.jpg", mime="image/jpeg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert _abrir(response).format == "JPEG"


def test_png_transparente_a_jpeg_se_rellena_de_blanco():
    transparente = _imagen_bytes(modo="RGBA", color=(0, 0, 0, 0))
    response = _post(transparente, format="jpeg")
    assert response.status_code == 200
    resultado = _abrir(response)
    assert resultado.mode == "RGB"
    assert resultado.getpixel((0, 0)) == (255, 255, 255)


@pytest.mark.parametrize("formato", ["JPEG", "WEBP"])
def test_menos_calidad_da_un_archivo_mas_pequeno(formato):
    ruido = io.BytesIO()
    Image.effect_noise((300, 200), 100).convert("RGB").save(ruido, format="PNG")

    baja = _post(ruido.getvalue(), format=formato, quality="10")
    alta = _post(ruido.getvalue(), format=formato, quality="95")

    assert baja.status_code == alta.status_code == 200
    assert len(baja.content) < len(alta.content)


def test_redimensiona_y_convierte_a_la_vez():
    response = _post(width="40", format="webp", quality="70")
    assert response.status_code == 200
    resultado = _abrir(response)
    assert resultado.format == "WEBP"
    assert resultado.size == (40, 30)


# ---------- Casos de error ----------

def test_formato_de_salida_no_admitido_responde_400():
    detalle = _assert_error_json(_post(format="gif"), 400)
    assert "formato" in detalle.lower()


def test_dimensiones_por_encima_del_maximo_responden_400():
    detalle = _assert_error_json(_post(width="6000", height="10"), 400)
    assert "5000" in detalle


@pytest.mark.parametrize(
    "contenido, nombre, mime",
    [
        (b"esto no es una imagen", "nota.txt", "text/plain"),
        (b"datos corruptos", "falsa.png", "image/png"),
        (b"", "vacia.png", "image/png"),
    ],
)
def test_archivo_que_no_es_una_imagen_valida_responde_400(contenido, nombre, mime):
    _assert_error_json(_post(contenido, nombre=nombre, mime=mime), 400)


def test_imagen_de_entrada_en_formato_no_admitido_responde_400():
    """Validación común: solo se aceptan PNG, JPEG y WEBP como entrada (aunque se pida otro formato)."""
    gif = _imagen_bytes("GIF")
    detalle = _assert_error_json(
        _post(gif, nombre="anim.gif", mime="image/gif", format="png"), 400
    )
    assert "file" in detalle
    assert "image/gif" in detalle


def test_archivo_de_mas_de_10_mb_responde_400():
    """Validación común: el tamaño máximo de entrada es 10 MB."""
    demasiado_grande = b"0" * (10 * 1024 * 1024 + 1)
    detalle = _assert_error_json(_post(demasiado_grande), 400)
    assert "supera" in detalle.lower()


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("width", "0"),
        ("width", "-5"),
        ("width", "abc"),
        ("height", "0"),
        ("quality", "0"),
        ("quality", "101"),
    ],
)
def test_parametros_fuera_de_rango_responden_422(campo, valor):
    detalle = _assert_error_json(_post(**{campo: valor}), 422)
    assert campo in detalle


def test_sin_archivo_responde_422():
    response = client.post(URL, data={"width": "10"})
    detalle = _assert_error_json(response, 422)
    assert "file" in detalle
