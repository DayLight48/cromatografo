import base64
import io

from flask import Flask, render_template, request
from PIL import Image, ImageOps
from werkzeug.exceptions import RequestEntityTooLarge

from colors import extract_colors

MAX_UPLOAD_MB = 10
MAX_PIXELS = 40_000_000  # una imagen más grande, ya decodificada, no cabe en 512 MB de RAM
PREVIEW_SIZE = (640, 640)
DEFAULTS = {"delta": 24, "brightness": True, "gradients": True}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024


@app.get("/")
def home():
    return page(DEFAULTS)


@app.post("/")
def extract():
    options = {
        "delta": request.form.get("delta", ""),
        "brightness": request.form.get("brightness") == "1",
        "gradients": request.form.get("gradients") == "1",
    }
    try:
        options["delta"] = read_delta(options["delta"])
        image = read_image(request.files.get("image"))
        colors = extract_colors(
            image, options["delta"], options["brightness"], options["gradients"]
        )
    except ValueError as error:
        return page(options, error=str(error)), 400
    return page(options, colors=colors, preview=preview_url(image))


def read_delta(value):
    if not (value.isdecimal() and len(value) <= 3 and 1 <= int(value) <= 255):
        raise ValueError("El delta debe ser un número entero entre 1 y 255.")
    return int(value)


def read_image(file):
    if not file or not file.filename:
        raise ValueError("Selecciona una imagen para analizar.")
    try:
        image = Image.open(file.stream)
        if image.width * image.height > MAX_PIXELS:
            raise ValueError(
                f"La imagen supera los {MAX_PIXELS // 1_000_000} megapíxeles permitidos."
            )
        image.draft("RGB", PREVIEW_SIZE)  # JPEG: decodifica ya reducido, mucho más rápido
        return ImageOps.exif_transpose(image)
    except (OSError, Image.DecompressionBombError):
        raise ValueError("El archivo no es una imagen válida (usa PNG, JPG, GIF o WebP).")


def preview_url(image):
    preview = image.convert("RGBA")
    preview.thumbnail(PREVIEW_SIZE)
    buffer = io.BytesIO()
    preview.save(buffer, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode()


def page(options, **result):
    return render_template(
        "index.html", options=options, max_upload_mb=MAX_UPLOAD_MB, **result
    )


@app.errorhandler(RequestEntityTooLarge)
def too_large(error):
    return page(DEFAULTS, error=f"La imagen supera el límite de {MAX_UPLOAD_MB} MB."), 413


if __name__ == "__main__":
    app.run()
