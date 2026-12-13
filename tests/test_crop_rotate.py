from io import BytesIO
from fastapi.testclient import TestClient
from PIL import Image
from main import app

client = TestClient(app)


def _create_test_image(width: int = 100, height: int = 60, fmt: str = "PNG") -> bytes:
    """Genera una imagen en memoria para las pruebas."""
    img = Image.new("RGB", (width, height), color=(255, 0, 0))
    buffer = BytesIO()
    img.save(buffer, format=fmt)
    return buffer.getvalue()


def test_crop_image():
    image_bytes = _create_test_image(100, 60)
    response = client.post(
        "/api/v1/crop-rotate",
        params={"left": 10, "top": 10, "right": 60, "bottom": 40},
        files={"file": ("test.png", image_bytes, "image/png")},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    result = Image.open(BytesIO(response.content))
    assert result.size == (50, 30)


def test_rotate_image_90_degrees():
    image_bytes = _create_test_image(100, 60)
    response = client.post(
        "/api/v1/crop-rotate",
        params={"angle": 90, "expand": True},
        files={"file": ("test.png", image_bytes, "image/png")},
    )
    assert response.status_code == 200
    result = Image.open(BytesIO(response.content))
    assert result.size == (60, 100)


def test_crop_and_rotate_combined():
    image_bytes = _create_test_image(100, 80)
    response = client.post(
        "/api/v1/crop-rotate",
        params={"left": 0, "top": 0, "right": 40, "bottom": 20, "angle": 90},
        files={"file": ("test.png", image_bytes, "image/png")},
    )
    assert response.status_code == 200
    result = Image.open(BytesIO(response.content))
    assert result.size == (20, 40)


def test_incomplete_crop_coordinates_returns_400():
    image_bytes = _create_test_image(100, 60)
    response = client.post(
        "/api/v1/crop-rotate",
        params={"left": 10, "right": 50},
        files={"file": ("test.png", image_bytes, "image/png")},
    )
    assert response.status_code == 400


def test_out_of_bounds_crop_returns_400():
    image_bytes = _create_test_image(100, 60)
    response = client.post(
        "/api/v1/crop-rotate",
        params={"left": 0, "top": 0, "right": 200, "bottom": 60},
        files={"file": ("test.png", image_bytes, "image/png")},
    )
    assert response.status_code == 400


def test_invalid_file_returns_400():
    response = client.post(
        "/api/v1/crop-rotate",
        files={"file": ("fake.txt", b"esto no es una imagen", "text/plain")},
    )
    assert response.status_code == 400
