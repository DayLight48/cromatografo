"""Extracción de los colores más repetidos de una imagen.

Port en NumPy de la clase ImageColorExtract (coolphptools.com/color_extract):
cuantiza cada canal en pasos de `delta`, cuenta y, opcionalmente, fusiona
variantes de degradado y de brillo en el color más frecuente.
"""

import numpy as np
from PIL import Image

SAMPLE_SIZE = (150, 150)  # como el original: rápido y suficiente para las proporciones
MIN_ALPHA = 128


def extract_colors(image, delta=24, reduce_brightness=True, reduce_gradients=True, count=10):
    image = image.convert("RGBA")  # convert() copia: no altera la imagen del llamador
    image.thumbnail(SAMPLE_SIZE, Image.Resampling.BOX)  # promedio por áreas, como GD
    pixels = np.asarray(image).reshape(-1, 4)
    pixels = pixels[pixels[:, 3] >= MIN_ALPHA, :3].astype(np.int32)
    if not len(pixels):
        raise ValueError("La imagen no tiene píxeles visibles.")

    half = delta // 2 - 1 if delta > 2 else 0
    quantize = lambda values: np.minimum((values + half) // delta * delta, 255)
    rgb = quantize(pixels)
    colors, totals = np.unique(rgb[:, 0] << 16 | rgb[:, 1] << 8 | rgb[:, 2], return_counts=True)
    counts = dict(zip(colors.tolist(), totals.tolist()))

    # Valores posibles de un canal tras cuantizar (incluye 255, que no es múltiplo de delta).
    grid = sorted(set(quantize(np.arange(256)).tolist()))
    index = {value: i for i, value in enumerate(grid)}

    def steps(color):
        return [index[color >> 16], index[color >> 8 & 255], index[color & 255]]

    def pack(steps_):
        r, g, b = (grid[i] for i in steps_)
        return r << 16 | g << 8 | b

    def gradient_neighbors(color):
        base = steps(color)
        for move in (-1, 1):
            for channel in range(3):
                moved = base.copy()
                moved[channel] += move
                if 0 <= moved[channel] < len(grid):
                    yield pack(moved)

    def darkest_variant(color):
        # Como el original: solo prueba el mismo tono con su canal más bajo en 0
        # (sus demás intentos desbordan a negativo y casi nunca coinciden).
        rgb = color >> 16, color >> 8 & 255, color & 255
        low, high = min(rgb), max(rgb)
        # Negro, blanco y grises (estos solo con delta alto) no se normalizan.
        if low == high and (delta > 32 or low == 0 or high >= 255 - delta):
            return
        if low:
            r, g, b = (c - low for c in rgb)
            yield r << 16 | g << 8 | b

    if reduce_gradients:
        counts = merge(counts, gradient_neighbors)
    if reduce_brightness:
        counts = merge(counts, darkest_variant)

    top = sorted(counts.items(), key=lambda item: -item[1])[:count]
    return [{"hex": f"#{color:06x}", "percent": n * 100 / len(pixels)} for color, n in top]


def merge(counts, candidates):
    """Recorre de más a menos frecuente y suma cada color al primer candidato ya visto."""
    targets, merged = {}, {}
    for color, n in sorted(counts.items(), key=lambda item: -item[1]):
        target = next((targets[c] for c in candidates(color) if c in targets), color)
        targets[color] = target
        merged[target] = merged.get(target, 0) + n
    return merged
