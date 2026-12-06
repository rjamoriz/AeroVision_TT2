import json
import os

import pytest

from aerovision import physics
from aerovision.optimizer import (
    Position,
    RaceScenario,
    estimate_hold_fraction,
    optimize,
    position_from_dict,
    predict,
)

EXAMPLES = os.path.join(os.path.dirname(__file__), "..", "examples")


def test_estimate_hold_fraction():
    assert estimate_hold_fraction() == pytest.approx(0.95)
    assert estimate_hold_fraction(fit_score=100) == pytest.approx(0.95)
    assert estimate_hold_fraction(fit_score=0) == pytest.approx(0.5)
    assert estimate_hold_fraction(fit_score=100, time_in_aero=0.7) == pytest.approx(0.7)


def test_predict_full_hold_matches_physics():
    scenario = RaceScenario(power_w=200)
    r = predict(Position("p", 0.25, hold_fraction=1.0), scenario)
    assert r.time_s == pytest.approx(physics.time_for_distance(180_000, 200, 0.25))


def test_unsustainable_low_cda_can_lose():
    scenario = RaceScenario(power_w=180)
    fast_but_fragile = Position("low", 0.230, hold_fraction=0.65, power_fraction=0.95)
    sustainable = Position("mid", 0.245, hold_fraction=0.95)
    results = optimize([fast_but_fragile, sustainable], scenario)
    assert results[0].position.name == "mid"
    assert results[0].delta_to_best_s == 0
    assert results[1].delta_to_best_s > 0


def test_ineligible_fit_ranked_last():
    scenario = RaceScenario()
    results = optimize(
        [Position("bad-fit", 0.20, fit_score=40), Position("ok", 0.26, fit_score=90)], scenario
    )
    assert [r.position.name for r in results] == ["ok", "bad-fit"]
    assert not results[1].eligible


def test_position_validation():
    with pytest.raises(ValueError):
        Position("x", 0)
    with pytest.raises(ValueError):
        Position("x", 0.25, hold_fraction=1.2)
    with pytest.raises(ValueError):
        optimize([], RaceScenario())


def test_position_from_dict_variants():
    p = position_from_dict({"name": "a", "cda": 0.25})
    assert p.cda == 0.25 and p.hold_fraction == pytest.approx(0.95)
    p = position_from_dict(
        {"name": "b", "frontal_area_m2": 0.33}, baseline={"frontal_area_m2": 0.36, "cda": 0.255}
    )
    assert p.cda == pytest.approx(0.255 * 0.33 / 0.36)
    p = position_from_dict({"name": "c", "frontal_area_m2": 0.4, "drag_coefficient": 0.6})
    assert p.cda == pytest.approx(0.24)
    with pytest.raises(ValueError):
        position_from_dict({"name": "d"})


def test_example_config_recommends_sustainable_position():
    path = os.path.join(EXAMPLES, "positions.json")
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    positions = [position_from_dict(p, cfg["baseline"], EXAMPLES) for p in cfg["positions"]]
    results = optimize(positions, RaceScenario(power_w=cfg["race"]["power_w"]))
    lowest_cda = min(positions, key=lambda p: p.cda)
    assert lowest_cda.name == "aggressive-low"
    assert results[0].position.name != "aggressive-low"
