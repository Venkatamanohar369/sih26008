import pathlib
import sys
import time
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from telemetry import parse_line, normalize, DemoGenerator
from degradation import DegradationScorer, condition_of, stage_of
from safety import SafetyMonitor, motor_state_of, switch_state_of
from database import Database


def test_parse_errors():
    assert parse_line("")[1] == "empty"
    assert parse_line("boot msg")[1] == "non-JSON line"
    assert "malformed" in parse_line('{"a":')[1]
    assert parse_line("[1, 2]")[1] == "non-JSON line"
    assert parse_line('{"a":1}')[0] == {"a": 1}


def test_missing_and_fault_never_look_normal():
    t = normalize({"pass_count": 3, "sound": 420, "speed_rpm": 28}, "LIVE")
    assert t["temp_c"] is None and t["status"]["temp"] == "N/A"
    t = normalize({"temp_c": float("nan"), "sound": 99999, "speed_rpm": 5}, "LIVE")
    assert t["status"]["temp"] == "FAULT" and t["status"]["sound"] == "FAULT"
    t = normalize({"temp_c": 30, "status": {"temp": "FAULT"}}, "LIVE")
    assert t["temp_c"] is None and t["status"]["temp"] == "FAULT"


def test_normalize_edge_cases():
    # Infinity / NaN / boolean pass_count must never crash int() conversion
    t = normalize({"pass_count": float("inf"), "safety_switch": True, "motor": "running"}, "LIVE")
    assert t["pass_count"] is None
    assert t["safety_switch"] == "ENABLED"
    assert t["motor"] == "RUNNING"

    t2 = normalize({"pass_count": True, "safety_switch": False, "motor": "bad_value"}, "LIVE")
    assert t2["pass_count"] is None
    assert t2["safety_switch"] == "DISABLED"
    assert t2["motor"] is None


def test_score_progression_and_trend():
    s = DegradationScorer()
    for p in range(1, 6):
        r = s.update(p, "healthy_splice", 0.9, 30, 400)
    assert r["condition"] == "NORMAL"
    for p in range(6, 14):
        r = s.update(p, "belt_damage", 0.9, 30, 400)
    assert r["condition"] == "CRITICAL" and r["trend"] == "INCREASING"


def test_score_rounding_matches_condition_and_load():
    s = DegradationScorer()
    # Confirm condition_of matches the rounded score returned by update()
    r = s.update(1, "belt_damage", 70.0 / 90.0, 30, 400)
    assert r["condition"] == condition_of(r["score"])
    assert r["stage"] == stage_of(r["score"])

    s2 = DegradationScorer()
    s2.load([(1, 10.0), (2, 10.0), (3, 10.0)])
    assert s2.trend()[0] == "STABLE"
    s2.load([(1, 60.0), (2, 40.0), (3, 20.0)])
    assert s2.trend()[0] == "DECREASING"


def test_failed_sensor_adds_nothing():
    s = DegradationScorer()
    assert s.instant("healthy_splice", 0.9, None, None) == 0.0
    assert condition_of(0) == "NORMAL"
    assert stage_of(0) == "NORMAL"
    assert stage_of(20) == "ANOMALY"


def test_safety_heartbeat_and_states():
    mon = SafetyMonitor()
    assert mon.status(time.time())[0] == "NO DATA"
    now = 1000.0
    mon.beat(now)
    assert mon.status(now + 1.0)[0] == "HEALTHY"
    assert mon.status(now + 10.0)[0] == "TIMEOUT"
    mon.reset()
    assert mon.status(now + 10.0)[0] == "NO DATA"

    assert motor_state_of(None) == "UNKNOWN"
    assert motor_state_of({"speed_rpm": 25}) == "RUNNING (inferred)"
    assert motor_state_of({"speed_rpm": 0}) == "STOPPED (inferred)"
    assert motor_state_of({"motor": "RUNNING", "speed_rpm": 0}) == "RUNNING"
    assert "UNKNOWN" in switch_state_of(None)
    assert switch_state_of({"safety_switch": "ENABLED"}) == "ENABLED"


def test_demo_generator_bounds_and_fault_injection():
    demo = DemoGenerator()
    for i in range(120):
        demo.pass_count = i
        t = demo.step(1000.0 + i, stopped=False)
        assert t["status"]["temp"] == "OK"
        assert 25.0 <= t["temp_c"] <= 65.0
    demo.inject_fault = True
    t_fault = demo.step(2000.0, stopped=True)
    assert t_fault["temp_c"] is None and t_fault["status"]["temp"] == "FAULT"
    assert t_fault["motor"] == "STOPPED"


def test_database_source_isolation_and_null_confidence(tmp_path):
    db = Database(path=tmp_path / "test.db")
    assert db.status == "READY"
    tel_demo = normalize({"temp_c": 31.0, "sound": 410, "speed_rpm": 28, "pass_count": 1}, "DEMO")
    tel_live = normalize({"temp_c": 33.0, "sound": 430, "speed_rpm": 29, "pass_count": 1}, "LIVE")
    db.log_telemetry(tel_demo, "RUNNING")
    db.log_telemetry(tel_live, "RUNNING")
    res_none = {"pass": 1, "cls": "none", "conf": None, "x_pct": None, "score": 0.0, "condition": "NORMAL"}
    db.log_degradation("DEMO", res_none, tel_demo, "RUNNING")
    scores = db.get_scores("DEMO", 10)
    assert len(scores) == 1
    assert scores.iloc[0]["detected_class"] == "none"

    assert len(db.get_telemetry("DEMO", 10)) == 1
    assert len(db.get_telemetry("LIVE", 10)) == 1
    db.clear_source("DEMO")
    assert len(db.get_telemetry("DEMO", 10)) == 0
    assert len(db.get_scores("DEMO", 10)) == 0
    assert len(db.get_telemetry("LIVE", 10)) == 1
    db.close()
    assert db.status == "ERROR"


def test_vision_helpers_without_hardware():
    pytest.importorskip("cv2")
    from camera import synthetic_frame
    from yolo_detector import YoloDetector, draw_detections

    frame = synthetic_frame()
    assert frame.shape == (360, 640, 3)
    det = YoloDetector()
    dets, err = det.detect(frame)
    assert dets is None and err is not None
    annotated = draw_detections(frame, [{"cls": "belt_damage", "conf": 0.91, "bbox": (10, 20, 80, 90)}])
    assert annotated.shape == frame.shape


def test_engine_restore_handles_null_confidence(tmp_path, monkeypatch):
    pytest.importorskip("cv2")
    import config
    from engine import Engine

    db_path = tmp_path / "restore.db"
    db = Database(path=db_path)
    tel = normalize({"temp_c": 30.0, "sound": 400, "speed_rpm": 28, "pass_count": 1}, "DEMO")
    db.log_degradation("DEMO", {"pass": 1, "cls": "none", "conf": None, "x_pct": None, "score": 0.0, "condition": "NORMAL"}, tel, "RUNNING")
    db.close()

    monkeypatch.setattr(config, "DB_PATH", db_path)
    eng = Engine()
    try:
        state = eng.get_state()
        assert state["last"] is not None
        assert state["last"]["conf"] is None
        assert state["last"]["position"] is None
    finally:
        eng.db.close()

