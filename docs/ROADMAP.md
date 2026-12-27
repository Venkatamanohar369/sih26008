# Project Roadmap — PredBelt (SIH26008)

This roadmap separates **implemented prototype features** from **planned industrial expansion** (also surfaced in the dashboard's `Future Industrial Expansion` expander).

## Implemented Core (`Prototype MVP`)

- [x] **Visible Defect Detection (`yolo_detector.py`):** 3-class YOLOv8n detection (`healthy_splice`, `splice_anomaly`, `belt_damage`) with NCNN (`models/best_ncnn_model`) primary and `.pt` fallback
- [x] **Per-Pass Aggregation (`engine.py`):** Single background pipeline aggregating worst detection per IR `pass_count` so multiple browser tabs never contend for `/dev/ttyUSB0` or `/dev/video0`
- [x] **Progressive Degradation Scoring & Trend (`degradation.py`):** Weighted class confidence + temperature/acoustic penalty, EMA smoothing across passes, and least-squares linear trend (`INCREASING` / `STABLE` / `DECREASING`)
- [x] **Fault-Honest Telemetry & Heartbeat (`telemetry.py`, `safety.py`):** Strict JSON line parsing (`115200` baud), `N/A` and `FAULT` preservation (never fake-normal values), `3.0 s` stale detection, and `5.0 s` heartbeat timeout
- [x] **Isolated SQLite Logging (`database.py`):** WAL-mode parameterized tables (`telemetry`, `detections`, `degradation_events`, `system_events`) with strict `DEMO` / `LIVE` source separation
- [x] **Streamlit HMI & Remote Access:** Dark industrial UI (`app.py`), `ADMIN_PASSWORD` sidebar lock, and Raspberry Pi 4B + Cloudflare Tunnel deployment guide

## Planned Industrial Expansion (`Not Yet Implemented`)

### Sensing & Edge Hardware
- [ ] **MPU6050 Vibration Sensing:** Frame/roller vibration RMS & spectral monitoring
- [ ] **DS18B20 Motor / Roller Temperature:** Direct probe monitoring on drive bearings and rollers
- [ ] **INMP441 Digital I2S Acoustic Sensing:** Calibrated digital audio replacing raw analog ADC counts
- [ ] **Load Cell + HX711 & Belt Tension Sensing:** Real-time material load and belt tension tracking
- [ ] **Thermal Camera Integration:** Radiometric hotspot detection along splices and idlers
- [ ] **Belt-Length Encoder:** True longitudinal position mapping (replacing bounding-box frame-X percentage)

### Analytics, Twin & Plant Integration
- [ ] **Digital Conveyor Representation:** Synchronized visual twin highlighting localized splice/belt zones
- [ ] **PLC / SCADA Integration:** Industrial fieldbus/OPC-UA/Modbus bridge alongside ESP32 serial telemetry
- [ ] **Calibrated RUL & Rupture Models:** Field-calibrated remaining useful life estimation backed by multi-rig endurance data
