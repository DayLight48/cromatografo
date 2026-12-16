import numpy as np
import pytest
from PIL import Image

from colors import extract_colors


def image_of(*blocks, alpha=None):
    """Imagen de 10x10 (o más) con bloques de (color, nº de píxeles) en orden."""
    pixels = [color for color, n in blocks for _ in range(n)]
    array = np.array(pixels, dtype=np.uint8).reshape(10, -1, 3)
    image = Image.fromarray(array, "RGB")
    if alpha is not None:
        image.putalpha(Image.fromarray(np.array(alpha, np.uint8).reshape(10, -1), "L"))
    return image


def plain(image, **options):
    return extract_colors(image, reduce_brightness=False, reduce_gradients=False, **options)


def test_returns_hex_and_share_ordered_by_frequency():
    image = image_of(((0, 0, 255), 30), ((255, 0, 0), 70))
    assert plain(image) == [
        {"hex": "#ff0000", "percent": pytest.approx(70)},
        {"hex": "#0000ff", "percent": pytest.approx(30)},
    ]


def test_similar_colors_are_quantized_together():
    image = image_of(((98, 99, 100), 50), ((100, 100, 100), 50))
    assert plain(image) == [{"hex": "#606060", "percent": pytest.approx(100)}]


def test_transparent_pixels_are_ignored():
    image = image_of(((255, 0, 0), 50), ((0, 0, 255), 50), alpha=[255] * 75 + [0] * 25)
    assert plain(image) == [
        {"hex": "#ff0000", "percent": pytest.approx(200 / 3)},
        {"hex": "#0000ff", "percent": pytest.approx(100 / 3)},
    ]


def test_fully_transparent_image_is_rejected():
    with pytest.raises(ValueError):
        plain(image_of(((255, 0, 0), 100), alpha=[0] * 100))


def test_returns_at_most_ten_colors():
    palette = [((i * 12, 255 - i * 12, (i % 2) * 240), 5) for i in range(20)]
    result = plain(image_of(*palette))
    assert len(result) == 10


def test_large_images_are_downscaled_with_same_shares():
    array = np.zeros((1000, 1000, 3), np.uint8)
    array[:, :600] = (255, 0, 0)
    result = plain(Image.fromarray(array))
    assert [c["hex"] for c in result][:2] == ["#ff0000", "#000000"]
    assert result[0]["percent"] == pytest.approx(60, abs=1)


def test_brightness_variant_merges_into_its_darkest_version():
    image = image_of(((96, 48, 0), 60), ((144, 96, 48), 40))
    result = extract_colors(image, reduce_gradients=False)
    assert result == [{"hex": "#603000", "percent": pytest.approx(100)}]


def test_brightness_only_looks_at_darkest_version():
    # Como el original: #606030 no absorbe #787848 (su versión más oscura es #303000).
    image = image_of(((96, 96, 48), 60), ((120, 120, 72), 40))
    assert len(extract_colors(image, reduce_gradients=False)) == 2


def test_black_and_white_are_never_merged():
    image = image_of(((0, 0, 0), 60), ((255, 255, 255), 40))
    assert len(extract_colors(image, reduce_gradients=False)) == 2


def test_greys_are_kept_apart_with_high_delta():
    image = image_of(((0, 0, 0), 60), ((96, 96, 96), 40))
    assert len(extract_colors(image, delta=48, reduce_gradients=False)) == 2


def test_greys_merge_into_black_with_low_delta():
    image = image_of(((0, 0, 0), 60), ((96, 96, 96), 40))
    assert len(extract_colors(image, delta=24, reduce_gradients=False)) == 1


def test_gradient_reaches_saturated_channel():
    image = image_of(((240, 0, 0), 60), ((255, 0, 0), 40))
    assert len(extract_colors(image, reduce_brightness=False)) == 1


def test_gradient_neighbors_merge_into_most_common():
    image = image_of(((144, 96, 48), 60), ((168, 96, 48), 40))
    result = extract_colors(image, reduce_brightness=False)
    assert result == [{"hex": "#906030", "percent": pytest.approx(100)}]


def test_gradient_ignores_colors_two_steps_away():
    image = image_of(((144, 96, 48), 60), ((192, 96, 48), 40))
    assert len(extract_colors(image, reduce_brightness=False)) == 2


def test_filters_change_nothing_when_off():
    image = image_of(((144, 96, 48), 60), ((168, 96, 48), 40))
    assert len(plain(image)) == 2
