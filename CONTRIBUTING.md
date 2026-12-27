# Contributing to PredBelt (SIH26008)

Thank you for collaborating on **PredBelt (SIH26008)**, an edge AI and IIoT prototype for conveyor belt health monitoring. Whether you are improving YOLOv8n defect detection, extending ESP32 telemetry sensors, or refining the Streamlit HMI, please follow the workflow below.

## 1. Local Development Setup

```powershell
# Windows (DEMO mode, no hardware required)
py -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt pytest
copy .env.example .env
streamlit run app.py
```

For `LIVE` mode with real YOLOv8n / NCNN inference and serial telemetry, also install `requirements-ai.txt` and configure `SERIAL_PORT` in `.env`.

## 2. Verification Before Opening a Pull Request

Every change must pass syntax checks and the automated `pytest` suite:

```bash
python -m py_compile app.py camera.py config.py database.py degradation.py engine.py safety.py telemetry.py yolo_detector.py tests/test_core.py
python -m pytest -v
```

If you modify UI rendering (`app.py`) or pipeline state (`engine.py`), also verify `DEMO` mode interactively (`NORMAL` -> `WARNING` -> `CRITICAL`, fault injection toggle, and SQLite persistence in `data/belt_monitor.db`).

## 3. Code & Safety Standards

- **Never mask sensor or vision faults:** Missing/NaN/out-of-range telemetry must remain `None` (`N/A` or `FAULT`), and passes without valid vision frames must never be scored.
- **Keep DEMO and LIVE isolated:** Every database write and chart query must stay tagged by `source` (`DEMO` vs. `LIVE`).
- **Keep thresholds clearly marked as prototype defaults:** Document calibrated vs. prototype values in `config.py` and `README.md`.
- **Never commit secrets or hardware credentials:** `.env`, `data/*.db*`, and `logs/*.log*` are git-ignored.

## 4. Commit Convention

Use small, focused commits describing what changed and why:

- `feat(...)`: new detection, telemetry, scoring, or HMI capabilities
- `fix(...)`: bug fixes in parsing, threading, SQLite, or UI rendering
- `docs(...)`: README, architecture, roadmap, or hardware documentation
- `test(...)`: unit tests in `tests/`
- `ci(...)` / `chore(...)`: GitHub Actions workflows, templates, and repo hygiene
