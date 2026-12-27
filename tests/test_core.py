import sys
import pathlib
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from telemetry import parse_line, normalize
from degradation import DegradationScorer, condition_of, stage_of
from safety import SafetyMonitor, motor_state_of, switch_state_of
from database import Database


def test_parse_errors():
    assert parse_line("")[1] == "empty"
    assert parse_line("boot msg")[1] == "non-JSON line"
    assert "malformed" in parse_line('{"a":')[1]
    assert parse_line('{"a":1}')[0] == {"a": 1}


def test_missing_and_fault_never_look_normal():
    t = normalize({"pass_count": 3, "sound": 420, "speed_rpm": 28}, "LIVE")
    assert t["temp_c"] is None and t["status"]["temp"] == "N/A"
    t = normalize({"temp_c": float("nan"), "sound": 99999, "speed_rpm": 5}, "LIVE")
    assert t["status"]["temp"] == "FAULT" and t["status"]["sound"] == "FAULT"
    t = normalize({"temp_c": 30, "status": {"temp": "FAULT"}}, "LIVE")
    assert t["temp_c"] is None and t["status"]["temp"] == "FAULT"


def test_score_progression_and_trend():
    s = DegradationScorer()
    for p in range(1, 6):
        r = s.update(p, "healthy_splice", 0.9, 30, 400)
    assert r["condition"] == "NORMAL"
    for p in range(6, 14):
        r = s.update(p, "belt_damage", 0.9, 30, 400)
    assert r["condition"] == "CRITICAL" and r["trend"] == "INCREASING"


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


def test_database_source_isolation(tmp_path):
    db = Database(path=tmp_path / "test.db")
    assert db.status == "READY"
    tel_demo = normalize({"temp_c": 31.0, "sound": 410, "speed_rpm": 28, "pass_count": 1}, "DEMO")
    tel_live = normalize({"temp_c": 33.0, "sound": 430, "speed_rpm": 29, "pass_count": 1}, "LIVE")
    db.log_telemetry(tel_demo, "RUNNING")
    db.log_telemetry(tel_live, "RUNNING")
    assert len(db.get_telemetry("DEMO", 10)) == 1
    assert len(db.get_telemetry("LIVE", 10)) == 1
    db.clear_source("DEMO")
    assert len(db.get_telemetry("DEMO", 10)) == 0
    assert len(db.get_telemetry("LIVE", 10)) == 1
    db.conn.close()
