"""Pruebas de la aplicación en conjunto: /health (caso de error), errores globales y rutas auxiliares."""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from main import app
from routers import resize_convert

client = TestClient(app, raise_server_exceptions=False)

# Todas las rutas que aparecen en Swagger (se excluyen /, /docs y /favicon.ico).
RUTAS_API = [
    ruta for ruta in app.routes if isinstance(ruta, APIRoute) and ruta.include_in_schema
]


# ---------- GET /api/v1/health ----------

def test_health_devuelve_json_con_estado_ok():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json()["status"] == "ok"


def test_health_no_admite_post_y_responde_405():
    response = client.post("/api/v1/health")
    assert response.status_code == 405
    assert list(response.json().keys()) == ["detail"]


# ---------- Errores globales (core/exception_handlers.py) ----------

def test_ruta_inexistente_responde_404_con_formato_detail():
    response = client.get("/api/v1/no-existe")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


@pytest.mark.parametrize("ruta", RUTAS_API, ids=lambda ruta: ruta.path)
def test_metodo_no_permitido_responde_405_en_todos_los_endpoints(ruta):
    metodo = "DELETE" if "GET" in ruta.methods else "GET"
    response = client.request(metodo, ruta.path)
    assert response.status_code == 405
    body = response.json()
    assert list(body.keys()) == ["detail"]
    assert isinstance(body["detail"], str)


def test_error_inesperado_responde_500_sin_filtrar_detalles(monkeypatch):
    def _falla(*args, **kwargs):
        raise RuntimeError("fallo interno secreto")

    monkeypatch.setattr(resize_convert, "procesar_imagen", _falla)
    response = client.post(
        "/api/v1/resize-convert",
        files={"file": ("foto.png", _png_minimo(), "image/png")},
    )
    assert response.status_code == 500
    assert response.json() == {"detail": "Error interno del servidor."}
    assert "secreto" not in response.text


def _png_minimo() -> bytes:
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), (0, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


# ---------- Rutas auxiliares (no salen en Swagger) ----------

def test_raiz_redirige_a_docs():
    response = client.get("/", follow_redirects=False)
    assert response.status_code in (301, 302, 307, 308)
    assert response.headers["location"] == "/docs"


def test_docs_sirve_swagger_ui():
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "swagger" in response.text.lower()


def test_favicon_devuelve_un_svg():
    response = client.get("/favicon.ico")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("image/svg+xml")
