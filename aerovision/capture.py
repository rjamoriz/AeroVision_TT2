"""Webcam capture helpers (optional: ``pip install aerovision[vision]``).

* Frontal camera  -> rider silhouette -> frontal area (m^2) per second.
* Side camera     -> MediaPipe pose landmarks -> keypoints for
  :mod:`aerovision.biomechanics`.

OpenCV / MediaPipe are imported lazily so the analysis core works without them.
"""

from __future__ import annotations

import csv
import time
from typing import Dict, Mapping, Optional, Sequence

from .biomechanics import Point
from .frontal_area import Calibration
from .session import COLUMNS

# MediaPipe Pose landmark indices.
_MP_INDEX = {
    "left": {"ear": 7, "shoulder": 11, "elbow": 13, "wrist": 15, "hip": 23, "knee": 25, "ankle": 27},
    "right": {"ear": 8, "shoulder": 12, "elbow": 14, "wrist": 16, "hip": 24, "knee": 26, "ankle": 28},
}


def keypoints_from_mediapipe(
    landmarks: Sequence, width: int, height: int, side: str = "left"
) -> Dict[str, Point]:
    """Convert normalised MediaPipe landmarks to pixel keypoints for one body side.

    ``side`` is the side of the body facing the camera.
    """
    if side not in _MP_INDEX:
        raise ValueError("side must be 'left' or 'right'")
    return {
        name: (landmarks[idx].x * width, landmarks[idx].y * height)
        for name, idx in _MP_INDEX[side].items()
    }


def _require_cv2():
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on optional extras
        raise RuntimeError(
            "OpenCV is required for capture: pip install 'aerovision[vision]'"
        ) from exc
    return cv2, np


def build_background(frames):  # pragma: no cover - requires OpenCV
    """Median of frames of the empty scene (bike on trainer, no rider)."""
    _, np = _require_cv2()
    return np.median(np.stack(frames), axis=0).astype("uint8")


def segment_rider(frame, background, threshold: int = 30):  # pragma: no cover - requires OpenCV
    """Binary mask (0/255) of the largest foreground blob versus ``background``."""
    cv2, np = _require_cv2()
    diff = cv2.absdiff(frame, background)
    gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros_like(mask)
    if contours:
        largest = max(contours, key=cv2.contourArea)
        cv2.drawContours(out, [largest], -1, 255, thickness=cv2.FILLED)
    return out


def measure_frontal_area(  # pragma: no cover - requires a webcam
    calibration: Calibration,
    output_csv: str,
    camera_index: int = 0,
    duration_s: float = 600.0,
    background_frames: int = 30,
    threshold: int = 30,
    preview: bool = True,
    clock=time.monotonic,
) -> None:
    """Record per-second frontal area to a session CSV.

    The first ``background_frames`` are taken as the empty scene, so start
    with the bike on the trainer and the rider out of view, then get on.
    """
    cv2, np = _require_cv2()
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"cannot open camera {camera_index}")
    try:
        bg = []
        while len(bg) < background_frames:
            ok, frame = cap.read()
            if ok:
                bg.append(frame)
        background = build_background(bg)
        input("Background captured. Get on the bike and press Enter to start...")
        start = clock()
        bucket: list = []
        second = 0
        with open(output_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(list(COLUMNS.values()))
            while clock() - start < duration_s:
                ok, frame = cap.read()
                if not ok:
                    continue
                mask = segment_rider(frame, background, threshold)
                bucket.append(calibration.area(int(np.count_nonzero(mask))))
                elapsed = int(clock() - start)
                if elapsed > second and bucket:
                    area = sum(bucket) / len(bucket)
                    writer.writerow([second, "", "", "", f"{area:.5f}", ""])
                    fh.flush()
                    bucket, second = [], elapsed
                if preview:
                    cv2.imshow("AeroVision - frontal silhouette (q to stop)", mask)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    finally:
        cap.release()
        if preview:
            cv2.destroyAllWindows()


def detect_side_keypoints(frame, pose=None, side: str = "left") -> Optional[Mapping[str, Point]]:  # pragma: no cover
    """Run MediaPipe Pose on a BGR frame and return side-view keypoints."""
    cv2, _ = _require_cv2()
    try:
        import mediapipe as mp  # type: ignore
    except ImportError as exc:
        raise RuntimeError("MediaPipe is required: pip install 'aerovision[vision]'") from exc
    if pose is None:
        pose = mp.solutions.pose.Pose(static_image_mode=True)
    result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    if not result.pose_landmarks:
        return None
    h, w = frame.shape[:2]
    return keypoints_from_mediapipe(result.pose_landmarks.landmark, w, h, side)
