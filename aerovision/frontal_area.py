"""Frontal-area measurement from a frontal webcam silhouette and CdA estimation.

Workflow at home:

1. Place the webcam straight in front of the trainer, lens at roughly hip
   height, as far away as the room allows (reduces perspective error).
2. Hold a calibration board of known size (e.g. an A3 sheet, 0.297 x 0.420 m)
   in the bicycle's centre plane and record its pixel area or edge length.
3. Record the rider silhouette (see :mod:`aerovision.capture`) and convert its
   pixel count to square metres with the calibration.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

# Typical drag coefficient (CdA / A) of a rider + TT bike in an aero position.
# Literature values span roughly 0.55-0.75; use a known baseline CdA when
# available because it removes most of the uncertainty in Cd.
DEFAULT_TT_DRAG_COEFFICIENT = 0.65


@dataclass(frozen=True)
class Calibration:
    """Conversion factor between image pixels and square metres."""

    m2_per_pixel: float

    def __post_init__(self) -> None:
        if self.m2_per_pixel <= 0:
            raise ValueError("m2_per_pixel must be positive")

    @classmethod
    def from_reference_area(cls, reference_pixels: float, reference_area_m2: float) -> "Calibration":
        """Calibrate from an object of known area (e.g. an A3 sheet)."""
        if reference_pixels <= 0 or reference_area_m2 <= 0:
            raise ValueError("reference values must be positive")
        return cls(reference_area_m2 / reference_pixels)

    @classmethod
    def from_reference_length(cls, reference_pixels: float, reference_length_m: float) -> "Calibration":
        """Calibrate from a segment of known length (e.g. a 1 m ruler)."""
        if reference_pixels <= 0 or reference_length_m <= 0:
            raise ValueError("reference values must be positive")
        metres_per_pixel = reference_length_m / reference_pixels
        return cls(metres_per_pixel**2)

    def area(self, pixels: float) -> float:
        """Convert a pixel count to square metres."""
        if pixels < 0:
            raise ValueError("pixels must be non-negative")
        return pixels * self.m2_per_pixel


def count_mask_pixels(mask: Iterable) -> int:
    """Count foreground (truthy) pixels in a 2-D mask.

    Accepts nested Python sequences or NumPy arrays (anything iterable row by row).
    """
    total = 0
    for row in mask:
        for value in row:
            if value:
                total += 1
    return total


def frontal_area_from_mask(mask: Iterable, calibration: Calibration) -> float:
    """Frontal area (m^2) of a binary silhouette mask."""
    return calibration.area(count_mask_pixels(mask))


def estimate_cda(
    frontal_area_m2: float,
    drag_coefficient: float = DEFAULT_TT_DRAG_COEFFICIENT,
) -> float:
    """Absolute CdA estimate from frontal area and an assumed drag coefficient."""
    if frontal_area_m2 <= 0:
        raise ValueError("frontal_area_m2 must be positive")
    if drag_coefficient <= 0:
        raise ValueError("drag_coefficient must be positive")
    return frontal_area_m2 * drag_coefficient


def scale_cda_from_baseline(
    frontal_area_m2: float, baseline_area_m2: float, baseline_cda: float
) -> float:
    """CdA of a new position scaled from a baseline with known CdA.

    Assumes the drag coefficient stays constant between similar positions so
    that CdA is proportional to frontal area. The baseline CdA can come from a
    velodrome/outdoor field test (e.g. Chung method) or a wind tunnel session.
    """
    if min(frontal_area_m2, baseline_area_m2, baseline_cda) <= 0:
        raise ValueError("areas and baseline_cda must be positive")
    return baseline_cda * frontal_area_m2 / baseline_area_m2
