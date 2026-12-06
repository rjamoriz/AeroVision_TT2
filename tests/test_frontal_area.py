import pytest

from aerovision.frontal_area import (
    Calibration,
    count_mask_pixels,
    estimate_cda,
    frontal_area_from_mask,
    scale_cda_from_baseline,
)


def test_calibration_from_area_and_length_agree():
    a = Calibration.from_reference_area(10_000, 0.01)  # 100x100 px == 0.1x0.1 m
    b = Calibration.from_reference_length(100, 0.1)
    assert a.m2_per_pixel == pytest.approx(b.m2_per_pixel)
    assert a.area(360_000) == pytest.approx(0.36)


def test_mask_pixel_count_and_area():
    mask = [[0, 1, 1], [1, 0, 0], [255, 255, 0]]
    assert count_mask_pixels(mask) == 5
    cal = Calibration(0.001)
    assert frontal_area_from_mask(mask, cal) == pytest.approx(0.005)


def test_cda_estimates():
    assert estimate_cda(0.36, 0.7) == pytest.approx(0.252)
    assert scale_cda_from_baseline(0.33, 0.36, 0.255) == pytest.approx(0.255 * 0.33 / 0.36)


@pytest.mark.parametrize(
    "call",
    [
        lambda: Calibration(0),
        lambda: Calibration.from_reference_area(0, 1),
        lambda: Calibration.from_reference_length(10, -1),
        lambda: Calibration(1).area(-1),
        lambda: estimate_cda(0),
        lambda: scale_cda_from_baseline(0.3, 0, 0.25),
    ],
)
def test_validation(call):
    with pytest.raises(ValueError):
        call()
