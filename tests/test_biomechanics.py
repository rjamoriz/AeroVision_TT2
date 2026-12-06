import math

import pytest

from aerovision.biomechanics import analyze_frame, analyze_frames, angle_at, torso_angle


def test_angle_at_right_angle():
    assert angle_at((1, 0), (0, 0), (0, 1)) == pytest.approx(90)
    assert angle_at((1, 0), (0, 0), (-1, 0)) == pytest.approx(180)


def test_angle_at_coincident_points():
    with pytest.raises(ValueError):
        angle_at((0, 0), (0, 0), (1, 1))


def test_torso_angle_image_coordinates():
    # y grows downward: shoulder above-and-forward of the hip by 45 deg
    assert torso_angle((110, 90), (100, 100)) == pytest.approx(45)
    assert torso_angle((120, 100), (100, 100)) == pytest.approx(0)
    # direction of travel does not matter
    assert torso_angle((90, 90), (100, 100)) == pytest.approx(45)


def _frame(knee_y=150.0):
    return {
        "hip": (0.0, 100.0),
        "shoulder": (100.0, 100.0 - 100.0 * math.tan(math.radians(15))),
        "elbow": (100.0, 140.0),
        "wrist": (140.0, 140.0),
        "knee": (60.0, knee_y),
        "ankle": (40.0, 230.0),
        "ear": (130.0, 60.0),
    }


def test_analyze_frame_angles():
    m = analyze_frame(_frame())
    assert m.torso_angle == pytest.approx(15, abs=1e-6)
    assert 0 < m.hip_angle < 90
    assert m.elbow_angle == pytest.approx(90, abs=1e-6)
    assert m.neck_extension > 0


def test_analyze_frames_uses_min_hip_and_max_knee():
    frames = [_frame(knee_y=y) for y in (130.0, 150.0, 170.0)]
    singles = [analyze_frame(f) for f in frames]
    agg = analyze_frames(frames)
    assert agg.hip_angle == pytest.approx(min(s.hip_angle for s in singles))
    assert agg.knee_extension == pytest.approx(max(s.knee_extension for s in singles))


def test_missing_keypoints_and_empty():
    frame = _frame()
    del frame["ear"]
    with pytest.raises(KeyError):
        analyze_frame(frame)
    with pytest.raises(ValueError):
        analyze_frames([])
