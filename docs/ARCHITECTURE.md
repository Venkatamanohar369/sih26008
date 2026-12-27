# Architecture & Data Flow — PredBelt (SIH26008)

## Design Principle

`engine.py` owns **one** `Engine` background pipeline per Python process (`@st.cache_resource` in `app.py`). The Streamlit UI only reads point-in-time snapshots via `Engine.get_state()`, ensuring multiple remote browser sessions never fight over serial ports (`/dev/ttyUSB0`) or camera handles (`/dev/video0`).

## End-to-End Pipeline

```mermaid
flowchart LR
    Cam["USB Webcam (5 fps)<br/>camera.py"] --> Eng["Engine Background Thread<br/>engine.py (~1 inference/s)"]
    Yolo["YOLOv8n NCNN / PT<br/>yolo_detector.py"] <--> Eng
    ESP["ESP32 Serial JSON (115200 baud)<br/>telemetry.py"] --> Eng
    Eng -->|"New pass_count & valid frames"| Deg["DegradationScorer<br/>degradation.py"]
    Deg -->|"EMA score + slope + condition"| Eng
    Eng -->|"CRITICAL condition"| Safe["SafetyMonitor & Stop Latch<br/>safety.py"]
    Safe -->|"Optional MOTOR_STOP"| ESP
    Eng -->|"source = DEMO | LIVE"| DB["SQLite WAL Storage<br/>database.py"]
    Eng -->|"Read-only snapshot"| UI["Streamlit HMI (:8501)<br/>app.py"]
    UI -->|"HTTPS"| CF["Cloudflare Tunnel"]
```

## Module Responsibilities

| Module | Responsibility | Key Contracts / Limits |
| --- | --- | --- |
| [`config.py`](../config.py) | Environment loading (`.env`), paths, prototype thresholds, timing constants | `INFER_INTERVAL_S = 1.0`, `STALE_AFTER_S = 3.0`, `HEARTBEAT_TIMEOUT_S = 5.0` |
| [`camera.py`](../camera.py) | Threaded OpenCV capture + synthetic `DEMO` frame generator | `640x480` @ `5 fps`, drops stale frames `> 3.0 s` |
| [`yolo_detector.py`](../yolo_detector.py) | Lazy Ultralytics loader (`models/best_ncnn_model` -> `models/best.pt`) | `imgsz = 320`, `conf = 0.35`; reports errors explicitly |
| [`telemetry.py`](../telemetry.py) | Serial reader, strict payload validator, and `DEMO` cycle generator | Rejects malformed/non-JSON lines; maps missing/NaN/out-of-range to `N/A`/`FAULT` |
| [`degradation.py`](../degradation.py) | Instant score, EMA smoothing, linear trend slope, condition/stage mapping | `NORMAL (<35)`, `WARNING (>=35)`, `CRITICAL (>=70)`, `ANOMALY (>=15)` |
| [`safety.py`](../safety.py) | Telemetry heartbeat tracker + motor/safety-switch state helpers | `HEALTHY` / `TIMEOUT` / `NO DATA` |
| [`database.py`](../database.py) | Parameterized SQLite WAL persistence with automatic row pruning | Max `5000` rows per table; `DEMO` and `LIVE` never mixed |
| [`engine.py`](../engine.py) | Pipeline orchestration, per-pass worst-defect selection, stop latching | Unscored pass logged to `system_events` if `window_frames == 0` |
| [`app.py`](../app.py) | Dark industrial HMI with live fragments, history tabs, and sidebar auth | `ADMIN_PASSWORD` gates mode switch, demo reset, and latch ack |

## Fault-Honest Guarantees

1. **No fake-normal sensor fill:** A missing temperature, sound, or speed reading becomes `None` (`N/A`); NaN, non-numeric, out-of-range, or `"FAULT"` becomes `None` (`FAULT`). Sensor cards and Plotly history plots show gaps (`connectgaps=False`).
2. **No blind pass scoring:** When `pass_count` increments during a camera or YOLO outage (`frames == 0`), `Engine._on_pass` logs a warning in `system_events` and skips updating the degradation score.
3. **Heartbeat from real data:** `SafetyMonitor.beat()` triggers only on valid parsed JSON telemetry in `LIVE` mode.
