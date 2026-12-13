import io
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from main import app
from routers import crop_rotate
from utils import image_validation

client = TestClient(app, raise_server_exceptions=False)


def _make_image(fmt: str = "PNG", size: tuple[int, int] = (32, 32)) -> bytes:
    fmt_upper = fmt.upper()
    mode = "RGB" if fmt_upper in {"JPEG", "GIF"} else "RGBA"
    color = (25, 110, 190) if mode == "RGB" else (25, 110, 190, 255)
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, format=fmt_upper)
    return buf.getvalue()


@pytest.mark.parametrize(
    ("fmt", "filename", "mime"),
    [
        ("PNG", "ok.png", "image/png"),
        ("JPEG", "ok.jpg", "image/jpeg"),
        ("WEBP", "ok.webp", "image/webp"),
    ],
)
def test_allowed_formats_pass_validation_in_crop_rotate(fmt: str, filename: str, mime: str):
    """PNG, JPEG y WEBP válidos pasan la validación común y devuelven 200."""
    response = client.post(
        "/api/v1/crop-rotate",
        params={"angle": 0},
        files={"file": (filename, _make_image(fmt), mime)},
    )
    assert response.status_code == 200


def test_empty_file_rejected_with_field_name():
    """Archivo vacío en 'file' devuelve 400 y menciona el campo y el motivo."""
    response = client.post(
        "/api/v1/crop-rotate",
        files={"file": ("vacio.png", b"", "image/png")},
    )
    assert response.status_code == 400
    body = response.json()
    assert list(body.keys()) == ["detail"]
    assert "file" in body["detail"]
    assert "vacío" in body["detail"].lower()


@pytest.mark.parametrize(
    ("filename", "mime", "content"),
    [
        ("anim.gif", "image/gif", _make_image("GIF")),
        ("nota.txt", "text/plain", b"no es una imagen"),
        ("falsa.png", "image/png", b"datos corruptos"),
    ],
)
def test_invalid_format_or_corrupt_logo_rejected_with_field_name(
    filename: str,
    mime: str,
    content: bytes,
):
    """Formato no admitido o imagen corrupta en 'logo' devuelve 400 con el nombre del campo."""
    response = client.post(
        "/api/v1/watermark",
        files={
            "file": ("base.png", _make_image("PNG"), "image/png"),
            "logo": (filename, content, mime),
        },
    )
    assert response.status_code == 400
    body = response.json()
    assert list(body.keys()) == ["detail"]
    assert "logo" in body["detail"]


def test_oversized_file_rejected_via_testclient():
    """Superar el límite de bytes devuelve 400 con mensaje descriptivo."""
    big_png = _make_image("PNG", size=(200, 200))

    async def _small_limit_validate(file, field_name: str = "file", max_size_bytes: int = 64) -> bytes:
        return await image_validation.validate_image_upload(
            file,
            field_name=field_name,
            max_size_bytes=64,
        )

    with patch.object(crop_rotate, "validate_image_upload", side_effect=_small_limit_validate):
        response = client.post(
            "/api/v1/crop-rotate",
            files={"file": ("grande.png", big_png, "image/png")},
        )

    assert response.status_code == 400
    body = response.json()
    assert list(body.keys()) == ["detail"]
    assert "supera" in body["detail"].lower()