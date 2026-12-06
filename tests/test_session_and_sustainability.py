import io

import pytest

from aerovision.biomechanics import PositionMetrics
from aerovision.session import Sample, Session, read_session_csv, write_session_csv
from aerovision.sustainability import (
    Criterion,
    aerobic_decoupling,
    assess_fit,
    assess_session,
    linear_slope,
)

GOOD = PositionMetrics(
    torso_angle=15, hip_angle=50, shoulder_angle=92, elbow_angle=100, knee_extension=145, neck_extension=25
)


def test_csv_roundtrip_with_missing_values():
    samples = [Sample(0, 180, 130, 90, 0.35, None), Sample(1, None, 131, None, 0.36, 14.0)]
    buf = io.StringIO()
    write_session_csv(buf, samples)
    buf.seek(0)
    s = read_session_csv(buf)
    assert len(s) == 2
    assert s.samples[1].power_w is None
    assert s.samples[1].torso_angle_deg == 14.0
    assert s.duration_s == 1


def test_csv_requires_time_column():
    with pytest.raises(ValueError):
        read_session_csv(io.StringIO("power_w\n100\n"))
    with pytest.raises(ValueError):
        read_session_csv(io.StringIO("time_s,power_w\n0,abc\n"))


def test_criterion_scoring():
    c = Criterion("x", 0, 10, 20, 30)
    assert c.score(15) == 1
    assert c.score(5) == pytest.approx(0.5)
    assert c.score(25) == pytest.approx(0.5)
    assert c.score(-1) == 0
    assert c.score(31) == 0
    with pytest.raises(ValueError):
        Criterion("bad", 10, 0, 20, 30)


def test_fit_assessment_flags_closed_hip():
    good = assess_fit(GOOD)
    assert good.score == pytest.approx(100)
    assert not good.issues
    bad = assess_fit(PositionMetrics(8, 38, 92, 100, 145, 50))
    assert bad.score < 70
    assert any("hip_angle" in i for i in bad.issues)
    assert any("neck_extension" in i for i in bad.issues)


def test_linear_slope():
    assert linear_slope([(0, 1), (1, 3), (2, 5)]) == pytest.approx(2)
    with pytest.raises(ValueError):
        linear_slope([(0, 1)])


def _session(hr_drift=0.0, area_drift=0.0, situps=False):
    samples = []
    for i in range(0, 3601, 60):
        h = i / 3600
        sit = situps and (i // 60) % 3 == 2
        samples.append(
            Sample(
                time_s=i,
                power_w=180,
                heart_rate_bpm=130 + hr_drift * h,
                frontal_area_m2=0.35 * (1 + area_drift * h) * (1.3 if sit else 1.0),
            )
        )
    return Session(samples)


def test_aerobic_decoupling():
    assert aerobic_decoupling(_session()) == pytest.approx(0)
    assert aerobic_decoupling(_session(hr_drift=15)) > 5
    assert aerobic_decoupling(Session([Sample(0, 100, 120)])) is None


def test_session_assessment_stable_vs_unstable():
    stable = assess_session(_session())
    assert stable.score == pytest.approx(100)
    assert stable.time_in_aero == 1
    assert not stable.issues

    unstable = assess_session(_session(hr_drift=15, area_drift=0.1, situps=True))
    assert unstable.score < 50
    assert unstable.time_in_aero < 0.8
    assert unstable.area_drift_pct_per_hour > 5
    assert len(unstable.issues) >= 3


def test_session_assessment_torso_fallback():
    samples = [Sample(i, torso_angle_deg=30.0 if i % 4 == 0 else 15.0) for i in range(20)]
    a = assess_session(Session(samples))
    assert a.time_in_aero == pytest.approx(0.75)
    assert a.area_cv_pct is None


def test_session_assessment_without_data():
    a = assess_session(Session([Sample(0)]))
    assert a.score is None
