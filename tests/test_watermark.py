import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from main import app
from services.watermark_service import aplicar_marca_de_agua

client = TestClient(app)

URL = "/api/v1/watermark"


def _imagen_bytes(formato="PNG", size=(200, 100), color=(0, 0, 255)):
    """Crea una imagen de un solo color en memoria y devuelve sus bytes."""
    modo = "RGBA" if formato == "PNG" and len(color) == 4 else "RGB"
    buffer = io.BytesIO()
    Image.new(modo, size, color).save(buffer, format=formato)
    return buffer.getvalue()


def _logo_con_transparencia():
    """Logo 40x40 transparente con un cuadrado rojo opaco de 20x20 en el centro."""
    logo = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    logo.paste((255, 0, 0, 255), (10, 10, 30, 30))
    buffer = io.BytesIO()
    logo.save(buffer, format="PNG")
    return buffer.getvalue()


def _abrir(response):
    return Image.open(io.BytesIO(response.content))


# ---------- Casos correctos ----------

def test_marca_de_texto_devuelve_png():
    response = client.post(
        URL,
        files={"file": ("foto.png", _imagen_bytes(), "image/png")},
        data={"text": "ImageCraft"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    resultado = _abrir(response)
    assert resultado.size == (200, 100)
    # La imagen ya no es de un solo color: se ha dibujado algo encima.
    assert len(resultado.convert("RGB").getcolors()) > 1


def test_mantiene_formato_jpeg():
    response = client.post(
        URL,
        files={"file": ("foto.jpg", _imagen_bytes("JPEG"), "image/jpeg")},
        data={"text": "ImageCraft"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert _abrir(response).format == "JPEG"


def test_marca_con_logo():
    response = client.post(
        URL,
        files={
            "file": ("foto.png", _imagen_bytes(), "image/png"),
            "logo": ("logo.png", _logo_con_transparencia(), "image/png"),
        },
        data={"position": "center", "opacity": "1"},
    )
    assert response.status_code == 200
    resultado = _abrir(response).convert("RGB")
    assert resultado.getpixel((100, 50)) == (255, 0, 0)  # centro del logo: rojo


@pytest.mark.parametrize(
    "position, dentro, fuera",
    [
        ("bottom-right", (180, 80), (20, 20)),
        ("top-left", (20, 20), (180, 80)),
        ("top-right", (180, 20), (20, 80)),
        ("bottom-left", (20, 80), (180, 20)),
        ("center", (100, 50), (20, 20)),
    ],
)
def test_posiciones(position, dentro, fuera):
    imagen = Image.new("RGB", (200, 100), (0, 0, 255))
    logo = Image.new("RGBA", (30, 30), (255, 0, 0, 255))
    resultado = aplicar_marca_de_agua(imagen, logo=logo, position=position, opacity=1).convert("RGB")
    assert resultado.getpixel(dentro) == (255, 0, 0)
    assert resultado.getpixel(fuera) == (0, 0, 255)


def test_posicion_por_defecto_es_abajo_derecha():
    imagen = Image.new("RGB", (200, 100), (0, 0, 255))
    logo = Image.new("RGBA", (30, 30), (255, 0, 0, 255))
    resultado = aplicar_marca_de_agua(imagen, logo=logo, opacity=1).convert("RGB")
    assert resultado.getpixel((180, 80)) == (255, 0, 0)


def test_opacidad_controla_la_transparencia():
    imagen = Image.new("RGB", (200, 100), (0, 0, 0))
    logo = Image.new("RGBA", (30, 30), (255, 255, 255, 255))

    invisible = aplicar_marca_de_agua(imagen, logo=logo, position="center", opacity=0)
    media = aplicar_marca_de_agua(imagen, logo=logo, position="center", opacity=0.5)
    opaca = aplicar_marca_de_agua(imagen, logo=logo, position="center", opacity=1)

    assert invisible.convert("L").getpixel((100, 50)) == 0
    assert 100 < media.convert("L").getpixel((100, 50)) < 155
    assert opaca.convert("L").getpixel((100, 50)) == 255


def test_respeta_transparencia_del_logo_png():
    imagen = Image.new("RGB", (200, 100), (0, 0, 255))
    logo = Image.open(io.BytesIO(_logo_con_transparencia()))
    resultado = aplicar_marca_de_agua(imagen, logo=logo, position="center", opacity=1).convert("RGB")
    # El logo (40x40) queda centrado en (80..120, 30..70); su borde es transparente.
    assert resultado.getpixel((100, 50)) == (255, 0, 0)  # parte opaca del logo
    assert resultado.getpixel((83, 33)) == (0, 0, 255)  # parte transparente: se ve el fondo


def test_logo_grande_se_reduce():
    imagen = Image.new("RGB", (200, 100), (0, 0, 255))
    logo = Image.new("RGBA", (1000, 1000), (255, 0, 0, 255))
    resultado = aplicar_marca_de_agua(imagen, logo=logo, position="top-left", opacity=1).convert("RGB")
    assert resultado.size == (200, 100)
    assert resultado.getpixel((190, 90)) == (0, 0, 255)  # no tapa toda la imagen


# ---------- Casos de error ----------

def test_sin_texto_ni_logo_responde_400():
    response = client.post(URL, files={"file": ("foto.png", _imagen_bytes(), "image/png")})
    assert response.status_code == 400
    assert "detail" in response.json()


def test_texto_vacio_responde_400():
    response = client.post(
        URL,
        files={"file": ("foto.png", _imagen_bytes(), "image/png")},
        data={"text": "   "},
    )
    assert response.status_code == 400


def test_archivo_que_no_es_imagen_responde_400():
    response = client.post(
        URL,
        files={"file": ("nota.txt", b"esto no es una imagen", "text/plain")},
        data={"text": "ImageCraft"},
    )
    assert response.status_code == 400


def test_logo_que_no_es_imagen_responde_400():
    response = client.post(
        URL,
        files={
            "file": ("foto.png", _imagen_bytes(), "image/png"),
            "logo": ("logo.txt", b"no soy un logo", "text/plain"),
        },
    )
    assert response.status_code == 400


@pytest.mark.parametrize("opacity", ["-0.1", "1.5", "abc"])
def test_opacidad_fuera_de_rango_responde_422(opacity):
    response = client.post(
        URL,
        files={"file": ("foto.png", _imagen_bytes(), "image/png")},
        data={"text": "ImageCraft", "opacity": opacity},
    )
    assert response.status_code == 422


def test_posicion_no_valida_responde_422():
    response = client.post(
        URL,
        files={"file": ("foto.png", _imagen_bytes(), "image/png")},
        data={"text": "ImageCraft", "position": "arriba"},
    )
    assert response.status_code == 422


def test_logo_vacio_con_texto_usa_el_texto():
    # Algunos clientes envían logo="" cuando no se adjunta archivo.
    response = client.post(
        URL,
        files={"file": ("foto.png", _imagen_bytes(), "image/png")},
        data={"text": "ImageCraft", "logo": ""},
    )
    assert response.status_code == 200
