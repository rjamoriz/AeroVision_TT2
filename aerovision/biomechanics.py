"""Side-view biomechanical analysis of the rider's position.

Keypoints are 2-D image coordinates (pixels) with ``y`` pointing *down*, as
produced by webcams and pose estimators such as MediaPipe. A side camera,
perpendicular to the bicycle, is assumed.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence, Tuple

Point = Tuple[float, float]

REQUIRED_KEYPOINTS = ("ear", "shoulder", "elbow", "wrist", "hip", "knee", "ankle")


def angle_at(a: Point, b: Point, c: Point) -> float:
    """Interior angle ABC in degrees (0-180)."""
    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 == 0 or n2 == 0:
        raise ValueError("coincident points: angle undefined")
    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def angle_between_vectors(u: Point, v: Point) -> float:
    """Unsigned angle between two vectors in degrees."""
    return angle_at((u[0], u[1]), (0.0, 0.0), (v[0], v[1]))


def torso_angle(shoulder: Point, hip: Point) -> float:
    """Back angle relative to horizontal in degrees (0 = flat back)."""
    dx = abs(shoulder[0] - hip[0])
    dy = hip[1] - shoulder[1]  # positive when shoulder is above hip (y down)
    if dx == 0 and dy == 0:
        raise ValueError("coincident points: angle undefined")
    return math.degrees(math.atan2(dy, dx))


@dataclass(frozen=True)
class PositionMetrics:
    """Key fit angles (degrees) describing a riding position."""

    torso_angle: float
    hip_angle: float  # most closed hip angle (top of pedal stroke)
    shoulder_angle: float
    elbow_angle: float
    knee_extension: float  # most open knee angle (bottom of pedal stroke)
    neck_extension: float  # head lift relative to the torso line

    def as_dict(self) -> dict:
        return asdict(self)


def _frame_angles(kp: Mapping[str, Point]) -> dict:
    missing = [k for k in REQUIRED_KEYPOINTS if k not in kp]
    if missing:
        raise KeyError(f"missing keypoints: {', '.join(missing)}")
    torso_vec = (kp["shoulder"][0] - kp["hip"][0], kp["shoulder"][1] - kp["hip"][1])
    neck_vec = (kp["ear"][0] - kp["shoulder"][0], kp["ear"][1] - kp["shoulder"][1])
    return {
        "torso_angle": torso_angle(kp["shoulder"], kp["hip"]),
        "hip_angle": angle_at(kp["shoulder"], kp["hip"], kp["knee"]),
        "shoulder_angle": angle_at(kp["hip"], kp["shoulder"], kp["elbow"]),
        "elbow_angle": angle_at(kp["shoulder"], kp["elbow"], kp["wrist"]),
        "knee_angle": angle_at(kp["hip"], kp["knee"], kp["ankle"]),
        "neck_extension": angle_between_vectors(torso_vec, neck_vec),
    }


def analyze_frame(kp: Mapping[str, Point]) -> PositionMetrics:
    """Position metrics from a single frame of keypoints."""
    a = _frame_angles(kp)
    return PositionMetrics(
        torso_angle=a["torso_angle"],
        hip_angle=a["hip_angle"],
        shoulder_angle=a["shoulder_angle"],
        elbow_angle=a["elbow_angle"],
        knee_extension=a["knee_angle"],
        neck_extension=a["neck_extension"],
    )


def analyze_frames(frames: Sequence[Mapping[str, Point]]) -> PositionMetrics:
    """Aggregate metrics over a pedalling sequence.

    Hip angle uses the minimum (most closed, top of stroke) and knee extension
    the maximum (bottom of stroke); upper-body angles use the median, which is
    robust to occasional pose-estimation glitches.
    """
    if not frames:
        raise ValueError("no frames to analyse")
    angles = [_frame_angles(f) for f in frames]
    return PositionMetrics(
        torso_angle=statistics.median(a["torso_angle"] for a in angles),
        hip_angle=min(a["hip_angle"] for a in angles),
        shoulder_angle=statistics.median(a["shoulder_angle"] for a in angles),
        elbow_angle=statistics.median(a["elbow_angle"] for a in angles),
        knee_extension=max(a["knee_angle"] for a in angles),
        neck_extension=statistics.median(a["neck_extension"] for a in angles),
    )
