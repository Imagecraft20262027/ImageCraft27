"""Comprueba que la documentación OpenAPI (Swagger, /docs) cumple los criterios del equipo.

Recorre TODOS los endpoints que publica la app: cuando se integre un router nuevo
(por ejemplo el de filtros), estas pruebas lo revisan sin tocar nada.

Cada endpoint debe tener: tag, resumen propio, descripción, parámetros y campos del
formulario explicados, y las respuestas descritas.
"""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

SPEC = app.openapi()
METODOS_HTTP = {"get", "post", "put", "patch", "delete"}

OPERACIONES = [
    (metodo.upper(), ruta, operacion)
    for ruta, metodos in SPEC["paths"].items()
    for metodo, operacion in metodos.items()
    if metodo in METODOS_HTTP
]
IDS = [f"{metodo} {ruta}" for metodo, ruta, _ in OPERACIONES]

# Resumen que FastAPI inventa a partir del nombre de la función (p. ej. "Resize Convert").
RESUMENES_AUTOMATICOS = {
    (ruta.path_format, metodo): ruta.name.replace("_", " ").title()
    for ruta in app.routes
    if isinstance(ruta, APIRoute) and ruta.include_in_schema
    for metodo in ruta.methods
}


def _campos_del_formulario(operacion):
    """Devuelve {nombre: esquema} de los campos multipart/form-data de la operación."""
    cuerpo = operacion.get("requestBody")
    if not cuerpo:
        return {}
    esquema = cuerpo["content"]["multipart/form-data"]["schema"]
    nombre = esquema["$ref"].split("/")[-1]
    return SPEC["components"]["schemas"][nombre]["properties"]


def test_openapi_json_se_sirve_correctamente():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    assert spec["openapi"].startswith("3.")
    assert spec["info"]["title"] == "ImageCraft API"
    assert spec["paths"], "La API no publica ningún endpoint."


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_endpoint_tiene_tag(metodo, ruta, operacion):
    assert operacion.get("tags"), f"{metodo} {ruta} no tiene tag."


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_endpoint_tiene_resumen_propio(metodo, ruta, operacion):
    resumen = operacion.get("summary", "")
    automatico = RESUMENES_AUTOMATICOS.get((ruta, metodo))
    assert resumen and resumen != automatico, (
        f"{metodo} {ruta} usa el resumen automático ({resumen!r}); "
        "añade summary=... al decorador."
    )


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_endpoint_tiene_descripcion(metodo, ruta, operacion):
    descripcion = (operacion.get("description") or "").strip()
    assert len(descripcion) >= 20, f"{metodo} {ruta} no tiene una descripción útil."


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_parametros_de_la_url_estan_explicados(metodo, ruta, operacion):
    sin_explicar = [
        p["name"] for p in operacion.get("parameters", []) if not p.get("description")
    ]
    assert not sin_explicar, f"{metodo} {ruta}: parámetros sin descripción: {sin_explicar}"


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_campos_del_formulario_estan_explicados(metodo, ruta, operacion):
    sin_explicar = [
        nombre
        for nombre, esquema in _campos_del_formulario(operacion).items()
        if not esquema.get("description")
    ]
    assert not sin_explicar, f"{metodo} {ruta}: campos sin descripción: {sin_explicar}"


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_respuesta_correcta_tiene_descripcion_propia(metodo, ruta, operacion):
    descripcion = operacion["responses"]["200"]["description"]
    assert descripcion != "Successful Response", (
        f"{metodo} {ruta}: describe qué devuelve la respuesta 200."
    )


@pytest.mark.parametrize("metodo, ruta, operacion", OPERACIONES, ids=IDS)
def test_endpoints_con_entrada_documentan_el_error_400(metodo, ruta, operacion):
    if "requestBody" not in operacion:
        pytest.skip("El endpoint no recibe datos.")
    assert "400" in operacion["responses"], f"{metodo} {ruta} no documenta el error 400."


def test_todos_los_tags_usados_estan_descritos():
    usados = {tag for _, _, op in OPERACIONES for tag in op.get("tags", [])}
    descritos = {t["name"]: t.get("description") for t in SPEC.get("tags", [])}
    sin_descripcion = sorted(t for t in usados if not descritos.get(t))
    assert not sin_descripcion, (
        f"Tags sin descripción en openapi_tags (main.py): {sin_descripcion}"
    )
