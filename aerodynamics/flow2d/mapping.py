"""Conservative SIDE geometry mapping only; no flow or frontal metrology."""
from dataclasses import dataclass
import hashlib
import math
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from scipy.ndimage import label


@dataclass(frozen=True)
class GridTransform:
    image_shape_yx: tuple[int, int]
    oriented_crop_xy: tuple[int, int]
    padding_cells: tuple[int, int, int]  # upstream, downstream, each transverse
    pixels_per_cell: int
    scale_m_per_px: float
    mirrored: bool
    rotation_deg: int = 0

    def image_to_grid(self, xy: NDArray[np.float64]) -> NDArray[np.float64]:
        """Pixel centres (x,y down) to grid centres (col,row down), reversible."""
        points = np.asarray(xy, dtype=float)
        if points.shape[-1:] != (2,) or not np.isfinite(points).all():
            raise ValueError("Finite (...,2) coordinates required")
        points = points.copy()
        if self.mirrored:
            points[..., 0] = self.image_shape_yx[1] - 1 - points[..., 0]
        return ((points - self.oriented_crop_xy + .5) / self.pixels_per_cell
                + np.array([self.padding_cells[0], self.padding_cells[2]]) - .5)

    def grid_to_image(self, xy: NDArray[np.float64]) -> NDArray[np.float64]:
        points = np.asarray(xy, dtype=float)
        if points.shape[-1:] != (2,) or not np.isfinite(points).all():
            raise ValueError("Finite (...,2) coordinates required")
        points = ((points + .5 - np.array([self.padding_cells[0], self.padding_cells[2]]))
                  * self.pixels_per_cell + self.oriented_crop_xy - .5)
        if self.mirrored:
            points[..., 0] = self.image_shape_yx[1] - 1 - points[..., 0]
        return points


@dataclass(frozen=True)
class RasterDiagnostics:
    source_solid_area_m2: float
    grid_solid_area_m2: float
    changed_solid_area_m2: float
    changed_solid_fraction: float
    source_components: int
    grid_components: int
    source_holes: int
    grid_holes: int
    topology_changed: bool
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class SideGrid:
    solid: NDArray[np.bool_]
    h_m: float
    requested_h_m: float
    transform: GridTransform
    diagnostics: RasterDiagnostics
    source_mask_sha256: str
    grid_mask_sha256: str
    domain_xy_m: tuple[float, float, float, float]
    mapping_version: str = "side-conservative-blocks-1"


def _topology(solid: NDArray[np.bool_]) -> tuple[int, int]:
    # Dual connectivity: diagonal solid pixels connect; fluid requires faces.
    _, components = label(solid, np.ones((3, 3), dtype=int))
    fluid, count = label(~solid)
    exterior = np.unique(np.concatenate((fluid[0], fluid[-1], fluid[:, 0], fluid[:, -1])))
    holes = count - int(np.count_nonzero(exterior))
    return int(components), holes


def _hash(mask: NDArray[np.bool_]) -> str:
    return hashlib.sha256(str(mask.shape).encode() + mask.tobytes()).hexdigest()


def map_side_mask(
    mask: NDArray[np.bool_], scale_m_per_px: float, *,
    facing: Literal["LEFT", "RIGHT"], h_m: float,
    upstream_m: float, downstream_m: float, transverse_m: float,
    clipped: bool = False, view_mode: Literal["SIDE"] = "SIDE",
) -> SideGrid:
    """Map a level, oriented SIDE mask onto square cells with inlet along +x.

    LEFT/RIGHT describes the supplied, unmirrored image (not a CSS preview).
    Blocks mark solid if ANY source pixel is solid, retaining thin geometry.
    No closing or hole filling. Subcell gaps/holes can disappear: diagnostics
    explicitly report topology changes; refine before any numerical use.
    Requested h is rounded UP to an integer multiple of the metric pixel scale.
    Padding is independently rounded up; no cropping or automatic budget resize.
    """
    mask = np.asarray(mask)
    if (mask.ndim != 2 or mask.dtype != np.bool_ or min(mask.shape) < 5
            or max(mask.shape) > 8192 or mask.size > 5_000_000):
        raise ValueError("Boolean 2D image, 5+ pixels/axis, <=5M pixels required")
    if view_mode != "SIDE" or facing not in ("LEFT", "RIGHT"):
        raise ValueError("SIDE view and explicit LEFT/RIGHT facing required")
    if not isinstance(clipped, (bool, np.bool_)):
        raise ValueError("Boolean clipping flag required")
    values = (scale_m_per_px, h_m, upstream_m, downstream_m, transverse_m)
    if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating))
           for v in values):
        raise ValueError("Positive finite metric scale, spacing and paddings required")
    try:
        scale_m_per_px, h_m, upstream_m, downstream_m, transverse_m = map(float, values)
    except (OverflowError, ValueError) as exc:
        raise ValueError("Metric inputs outside finite numerical range") from exc
    if not np.isfinite([scale_m_per_px, h_m, upstream_m, downstream_m, transverse_m]).all() or min(
            scale_m_per_px, h_m, upstream_m, downstream_m, transverse_m) <= 0:
        raise ValueError("Positive finite metric scale, spacing and paddings required")
    if clipped or mask[[0, -1], :].any() or mask[:, [0, -1]].any():
        raise ValueError("Clipped SIDE mask; recapture full geometry before padding")
    if not mask.any():
        raise ValueError("Empty SIDE mask")
    ratio = h_m / scale_m_per_px
    if not np.isfinite(ratio) or ratio > 8192:
        raise ValueError("Spacing to pixel-scale ratio too large")
    factor = max(1, math.ceil(ratio))
    spacing = float(factor * scale_m_per_px)
    if not np.isfinite(spacing):
        raise ValueError("Invalid metric spacing")
    mirrored = facing == "RIGHT"
    oriented = mask[:, ::-1] if mirrored else mask
    ys, xs = np.nonzero(oriented)
    x0, y0 = int(xs.min()), int(ys.min())
    width, height = int(xs.max()) - x0 + 1, int(ys.max()) - y0 + 1
    nx, ny = math.ceil(width / factor), math.ceil(height / factor)
    ratios = np.array([upstream_m, downstream_m, transverse_m]) / spacing
    if not np.isfinite(ratios).all() or np.any(ratios > 262144):
        raise ValueError("Padding exceeds grid budget")
    up, down, trans = (max(1, math.ceil(float(v))) for v in ratios)
    shape = (ny + 2 * trans, nx + up + down)
    if min(shape) < 5 or shape[0] * shape[1] > 262144:
        raise ValueError("Grid requires 5+ cells/axis and <=262144 cells; increase spacing")
    solid = np.zeros(shape, dtype=bool)
    # Scatter occupancy avoids allocating a potentially huge padded pixel image.
    solid[trans + (ys - y0) // factor, up + (xs - x0) // factor] = True
    if solid[[0, -1], :].any() or solid[:, [0, -1]].any():
        raise ValueError("Mapped geometry touches outer ring")
    source_area = float(mask.sum()) * float(scale_m_per_px) * float(scale_m_per_px)
    grid_area = float(solid.sum()) * spacing * spacing
    if not np.isfinite([source_area, grid_area]).all() or source_area <= 0:
        raise ValueError("Metric area outside finite numerical range")
    source_components, source_holes = _topology(mask)
    grid_components, grid_holes = _topology(solid)
    changed = (source_components, source_holes) != (grid_components, grid_holes)
    warnings = ("topology_changed_refine_grid",) if changed else ()
    diagnostics = RasterDiagnostics(
        source_area, grid_area, grid_area - source_area,
        (grid_area - source_area) / source_area,
        source_components, grid_components, source_holes, grid_holes, changed, warnings)
    transform = GridTransform(mask.shape, (x0, y0), (up, down, trans),
                              factor, float(scale_m_per_px), mirrored)
    return SideGrid(solid, spacing, float(h_m), transform, diagnostics,
                    _hash(mask), _hash(solid),
                    (0., shape[1] * spacing, -shape[0] * spacing, 0.))
