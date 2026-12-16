import io

import numpy as np
import pytest
from PIL import Image

import app as app_module
from app import app


@pytest.fixture
def client():
    return app.test_client()


def image_file(array, format="PNG"):
    buffer = io.BytesIO()
    Image.fromarray(np.array(array, np.uint8)).save(buffer, format)
    buffer.seek(0)
    return buffer


def two_colors(first=(255, 0, 0), second=(0, 0, 255)):
    array = np.zeros((10, 10, 3), np.uint8)
    array[:7], array[7:] = first, second
    return image_file(array)


def post(client, file=None, filename="foto.png", **fields):
    data = {"delta": "24", "brightness": "1", "gradients": "1", **fields}
    if file is not None:
        data["image"] = (file, filename)
    return client.post("/", data=data, content_type="multipart/form-data")


def test_home_page_shows_form_with_defaults(client):
    response = client.get("/")
    assert response.status_code == 200
    assert 'name="image"' in response.text
    assert 'value="24"' in response.text


def test_extracts_colors_with_shares(client):
    response = post(client, two_colors())
    assert response.status_code == 200
    assert 'data-hex="#ff0000"' in response.text
    assert 'data-hex="#0000ff"' in response.text
    assert "70.0" in response.text


def test_shows_at_most_ten_colors(client):
    noise = np.random.default_rng(0).integers(0, 256, (60, 60, 3))
    response = post(client, image_file(noise), delta="8")
    assert response.text.count("data-hex=") == 10


def test_shows_preview_of_uploaded_image(client):
    assert "data:image/webp;base64," in post(client, two_colors()).text


def test_keeps_submitted_options(client):
    response = post(client, two_colors(), delta="48", brightness="0")
    assert 'value="48"' in response.text
    assert 'name="brightness" value="0" checked' in response.text


def test_filter_switches_are_honoured(client):
    variants = lambda: two_colors((96, 48, 0), (144, 96, 48))
    merged = post(client, variants(), gradients="0", brightness="1")
    apart = post(client, variants(), gradients="0", brightness="0")
    assert merged.text.count("data-hex=") == 1
    assert apart.text.count("data-hex=") == 2


def test_large_jpeg_is_accepted(client):
    photo = image_file(np.full((2000, 3000, 3), (200, 120, 40)), "JPEG")
    response = post(client, photo, filename="foto.jpg")
    assert response.status_code == 200
    assert response.text.count("data-hex=") >= 1


@pytest.mark.parametrize("delta", ["", "abc", "0", "256", "2.5"])
def test_invalid_delta_is_rejected(client, delta):
    response = post(client, two_colors(), delta=delta)
    assert response.status_code == 400
    assert "delta" in response.text
    assert "data-hex=" not in response.text


def test_missing_file_is_rejected(client):
    response = post(client)
    assert response.status_code == 400
    assert "Selecciona una imagen" in response.text


def test_non_image_file_is_rejected(client):
    response = post(client, io.BytesIO(b"no soy una imagen"), filename="notas.txt")
    assert response.status_code == 400
    assert "no es una imagen" in response.text


def test_fully_transparent_image_is_rejected(client):
    response = post(client, image_file(np.zeros((10, 10, 4))))
    assert response.status_code == 400
    assert "visibles" in response.text


def test_too_many_pixels_is_rejected(client, monkeypatch):
    monkeypatch.setattr(app_module, "MAX_PIXELS", 99)
    response = post(client, two_colors())
    assert response.status_code == 400
    assert "megapíxeles" in response.text


def test_oversized_upload_shows_friendly_page(client):
    response = post(client, io.BytesIO(b"0" * (11 * 1024 * 1024)))
    assert response.status_code == 413
    assert response.mimetype == "text/html"
    assert "10 MB" in response.text
