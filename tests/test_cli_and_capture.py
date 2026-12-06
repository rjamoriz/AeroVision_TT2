import os
from types import SimpleNamespace

import pytest

from aerovision.capture import keypoints_from_mediapipe
from aerovision.cli import main

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


def test_predict(capsys):
    assert main(["predict", "--power", "200", "--cda", "0.25"]) == 0
    out = capsys.readouterr().out
    assert "km/h" in out and "Time for 180 km" in out


def test_analyze(capsys):
    assert main(["analyze", os.path.join(EXAMPLES, "session_aggressive.csv")]) == 0
    out = capsys.readouterr().out
    assert "Sustainability" in out and "Time in aero" in out


def test_optimize(capsys):
    assert main(["optimize", os.path.join(EXAMPLES, "positions.json"), "--power", "190"]) == 0
    out = capsys.readouterr().out
    assert "190 W" in out
    assert "Recommended position: moderate-high-hands" in out


def test_errors_are_reported(capsys):
    assert main(["analyze", "does-not-exist.csv"]) == 1
    assert "error" in capsys.readouterr().err


def test_keypoints_from_mediapipe():
    landmarks = [SimpleNamespace(x=i / 100, y=i / 200) for i in range(33)]
    kp = keypoints_from_mediapipe(landmarks, 1000, 500, side="right")
    assert kp["shoulder"] == pytest.approx((120.0, 30.0))
    assert set(kp) == {"ear", "shoulder", "elbow", "wrist", "hip", "knee", "ankle"}
    with pytest.raises(ValueError):
        keypoints_from_mediapipe(landmarks, 1, 1, side="front")
