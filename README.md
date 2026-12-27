<div align="center">

# PredBelt (SIH26008) — Intelligent Conveyor Belt Health Monitoring

**Edge-AI conveyor belt splice & surface defect monitoring (`YOLOv8n` + `ESP32` serial telemetry + `Raspberry Pi 4B` + `Streamlit` HMI) with per-pass degradation scoring, fault-honest telemetry, and SQLite persistence.**

<p>
  <a href="https://github.com/Venkatamanohar369/sih26008/actions/workflows/ci.yml"><img src="https://github.com/Venkatamanohar369/sih26008/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Venkatamanohar369/sih26008?color=blue" alt="MIT License" /></a>
  <a href="https://github.com/Venkatamanohar369/sih26008/stargazers"><img src="https://img.shields.io/github/stars/Venkatamanohar369/sih26008?style=flat&amp;color=gold" alt="GitHub Stars" /></a>
  <a href="https://github.com/Venkatamanohar369/sih26008/network/members"><img src="https://img.shields.io/github/forks/Venkatamanohar369/sih26008?style=flat" alt="GitHub Forks" /></a>
  <a href="https://github.com/Venkatamanohar369/sih26008/issues"><img src="https://img.shields.io/github/issues/Venkatamanohar369/sih26008" alt="Open Issues" /></a>
</p>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/YOLOv8n-NCNN%20%2F%20PT-00FFFF?logo=yolo&amp;logoColor=black" alt="YOLOv8n NCNN/PT" />
  <img src="https://img.shields.io/badge/ESP32-115200%20UART%20JSON-E7352C?logo=espressif&amp;logoColor=white" alt="ESP32 Serial Telemetry" />
  <img src="https://img.shields.io/badge/Raspberry%20Pi-4B%20Edge%20Host-A22846?logo=raspberrypi&amp;logoColor=white" alt="Raspberry Pi 4B" />
  <img src="https://img.shields.io/badge/Streamlit-Industrial%20HMI-FF4B4B?logo=streamlit&amp;logoColor=white" alt="Streamlit HMI" />
  <img src="https://img.shields.io/badge/SQLite-WAL%20Persistence-003B57?logo=sqlite&amp;logoColor=white" alt="SQLite WAL" />
</p>

<p>
  <a href="#at-a-glance">At a Glance</a> ·
  <a href="#practical-conveyor-hardware--defect-gallery">Hardware Gallery</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#system-architecture">Architecture</a> ·
  <a href="#scoring-telemetry--safety-contract">Scoring &amp; Telemetry</a> ·
  <a href="#raspberry-pi-4b--cloudflare-tunnel">Pi 4B &amp; Tunnel</a> ·
  <a href="#testing--verification">Testing</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

<img src="images/main%20view.jpeg" alt="PredBelt (SIH26008) benchtop conveyor belt prototype with Raspberry Pi, USB webcam, IR pass sensor, DHT sensor, drive motor, and L298N driver" width="760" />

<sub><em>Benchtop conveyor belt prototype rig: USB webcam inspecting the belt, Raspberry Pi edge host, IR pass-count sensor, ambient temperature sensor, DC drive motor, L298N motor driver, and buck power stage.</em></sub>

</div>

---

> **Problem:** Conveyor belt splice openings and surface wear often go unnoticed until sudden tearing stops the line, while naive monitoring scripts either mask dead sensors with `0`s or fight over serial/camera ports when multiple operators open a web dashboard.
>
> **Built:** A single-process background monitoring engine (`engine.py`) fusing USB-webcam **YOLOv8n** defect detection (`healthy_splice`, `splice_anomaly`, `belt_damage`), IR `pass_count`-synchronized scoring (`degradation.py`), and **ESP32 JSON telemetry** (`115200` baud) behind a fault-honest **Streamlit HMI** (`app.py`) with isolated `DEMO` / `LIVE` **SQLite WAL** logging.
>
> **Outcome:** Hardware-prototyped conveyor health dashboard implementing `DETECT -> LOCALIZE -> TRACK -> ASSESS -> PREDICT TREND -> ACT` with explicit sensor `FAULT`/`N/A` reporting, `3 s` stale / `5 s` heartbeat monitoring, zero serial/camera lock contention across browser tabs, and optional Cloudflare Tunnel remote access.

---

## At a Glance

Every specification below is verified directly from the repository source files ([`config.py`](config.py), [`engine.py`](engine.py), [`degradation.py`](degradation.py), [`telemetry.py`](telemetry.py), [`safety.py`](safety.py), [`database.py`](database.py)).

| Metric / Aspect | Verified Implementation |
| :--- | :--- |
| **Vision Model & Classes** | `YOLOv8n` (`imgsz=320`, `conf=0.35`, `~1 inference/s`): `healthy_splice`, `splice_anomaly`, `belt_damage` |
| **Model Formats** | `models/best_ncnn_model` (primary, Pi 4B optimized) with `models/best.pt` fallback |
| **Camera Stream** | Threaded OpenCV capture (`640x480` @ `5 fps`, drops frames stale `> 3.0 s`) |
| **Pass Tracking & Scoring** | Worst defect aggregated per IR `pass_count`; EMA-smoothed `0–100` score (`alpha=0.4`) + least-squares slope over last `8` passes |
| **Condition Cut-offs** | `NORMAL (< 35.0)` · `ANOMALY (>= 15.0)` · `WARNING (>= 35.0)` · `CRITICAL (>= 70.0)` *(prototype defaults in `config.py`)* |
| **ESP32 Telemetry Link** | `115200` baud newline-delimited JSON (`temp_c`, `sound`, `speed_rpm`, `pass_count`, `motor`, `safety_switch`) |
| **Fault & Heartbeat Rules** | `STALE` after `3.0 s` · `COMMUNICATION FAULT` after `5.0 s` · missing/NaN/`"FAULT"` never filled with fake normal values |
| **Storage Isolation** | SQLite WAL (`data/belt_monitor.db`, max `5,000` rows/table); `DEMO` and `LIVE` rows strictly separated by `source` |
| **Remote HMI & Security** | Streamlit (`0.0.0.0:8501`) with `ADMIN_PASSWORD` sidebar lock + optional Cloudflare Tunnel HTTPS |

### Prototype Scope (Implemented vs. Not Claimed)

- **Implemented (MVP):** Visible defect detection (`YOLOv8n`, 3 classes), per-pass aggregation via IR `pass_count`, progressive degradation score + linear trend (`INCREASING` / `STABLE` / `DECREASING`), `NORMAL`/`WARNING`/`CRITICAL` alerting, telemetry-heartbeat monitoring, and SQLite logging.
- **Not implemented / not claimed:** Rupture prediction, failure dates, Remaining Useful Life (RUL), industrial-certified thresholds, or certified machine-safety interlocking. All thresholds in [`config.py`](config.py) are **prototype defaults** that must be calibrated on your own rig, and the physical motor safety switch remains the primary safety mechanism.

---

## Practical Conveyor Hardware & Defect Gallery

Photos from the physical benchtop conveyor prototype in [`images/`](images/):

| View | Practical Rig / Belt Inspection Photo | What It Shows |
| :--- | :---: | :--- |
| **Benchtop Rig Overview** | <img src="images/main%20view.jpeg" alt="Full benchtop conveyor rig with Raspberry Pi, USB webcam, sensors, and motor driver" width="380" /> | Full prototype setup: yellow-walled conveyor frame, black spliced belt, DC drive motor, L298N driver, buck power module, Raspberry Pi host, USB webcam, IR pass sensor, and DHT sensor. |
| **Healthy Belt & Intact Splice** | <img src="images/belt%20view.jpg" alt="Top view of black conveyor belt surface and intact splice seam inside side rails" width="260" /> | Longitudinal view of the black conveyor belt inside the side guide rails, showing the normal belt surface, intact splice seam, and rail-mounted optical/IR sensor alignment. |
| **Open Splice Defect** | <img src="images/splice_open_.jpg" alt="Close-up of an open separated conveyor belt splice exposing the underlying surface" width="380" /> | Close-up of a separated / opening belt splice (`splice_anomaly` / `belt_damage` regime), exposing the gap underneath the parted zipper/splice joint. |

---

## Use Cases & Domain Applications

- **Conveyor Splice & Surface Inspection:** Continuously screen moving belt splices for progressive opening, fraying, or surface damage using low-cost edge vision on a **Raspberry Pi 4B**.
- **Edge Sensor Fusion Prototyping:** Combine camera vision with **ESP32** temperature, acoustic, speed, and IR pass-count telemetry without coupling the web UI to hardware serial handles.
- **Fault-Honest IIoT Demonstrations:** Showcase how industrial HMIs distinguish real healthy operation from `FAULT`, `N/A`, `STALE`, and `COMMUNICATION FAULT` states (with built-in temperature fault injection in `DEMO` mode).
- **SIH / Academic & Lab Benchmarking:** Run zero-hardware simulations on Windows/Linux in `DEMO` mode (`NORMAL` -> `WARNING` -> `CRITICAL` in ~1–2 minutes) or switch to `LIVE` mode on hardware.

---

## Quick Start

### Option A: Windows / Linux / macOS Development (`DEMO` Mode — No Hardware Required)

```powershell
git clone https://github.com/Venkatamanohar369/sih26008.git
cd sih26008

# Windows PowerShell
py -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```

Open **http://localhost:8501** (`DEMO` mode is default; wait ~1–2 minutes to watch `NORMAL -> WARNING -> CRITICAL` progression, or toggle **"Demo: inject temperature sensor fault"** in the sidebar).

### Option B: `LIVE` Mode with Hardware on Windows

1. Install AI dependencies (`ultralytics` + `ncnn`) and place your model (`models/best_ncnn_model/` or `models/best.pt`):
   ```powershell
   pip install -r requirements-ai.txt
   ```
2. Edit `.env` (copied from [`.env.example`](.env.example)):
   ```env
   APP_MODE=LIVE
   SERIAL_PORT=COM3
   CAMERA_INDEX=0
   ADMIN_PASSWORD=your-strong-password
   ```
3. Run `streamlit run app.py`.

---

## System Architecture

```mermaid
flowchart LR
    Cam["USB Webcam (5 fps)<br/>camera.py"] --> Eng["Engine Background Thread<br/>engine.py (~1 inference/s)"]
    Yolo["YOLOv8n (NCNN / PT)<br/>yolo_detector.py"] <--> Eng
    ESP["ESP32 Serial JSON<br/>115200 baud · telemetry.py"] --> Eng
    Eng -->|"New pass_count & valid frames"| Deg["DegradationScorer<br/>degradation.py"]
    Deg -->|"EMA Score + Trend + Condition"| Eng
    Eng -->|"CRITICAL"| Safe["SafetyMonitor & Stop Latch<br/>safety.py"]
    Safe -.->|"Optional MOTOR_STOP"| ESP
    Eng -->|"source = DEMO | LIVE"| DB["SQLite WAL<br/>database.py"]
    Eng -->|"Snapshot only"| UI["Streamlit HMI (:8501)<br/>app.py"]
    UI -->|"HTTPS"| CF["Cloudflare Tunnel"]
```

- **Single hardware owner:** `app.py` reads snapshots via `Engine.get_state()` (`@st.cache_resource`) and never opens `/dev/ttyUSB0` or the webcam directly, so multiple browser tabs never contend for hardware.
- **No blind pass scoring:** If `pass_count` advances while the camera or YOLO is offline (`window_frames == 0`), the pass is **not scored** and is logged in `system_events`.
- **Source isolation:** Every database row in `telemetry`, `detections`, and `degradation_events` is tagged `source='DEMO'` or `source='LIVE'` and never mixed.

For full module responsibilities and fault guarantees, see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Scoring, Telemetry & Safety Contract

### Progressive Degradation Scoring ([`degradation.py`](degradation.py))

```text
instant = min(100, class_weight * confidence + temp_penalty + sound_penalty)
score   = EMA(instant, alpha = 0.4) across belt passes
trend   = linear least-squares slope over the last 8 passes (INCREASING | STABLE | DECREASING)
```

- **Class weights:** `healthy_splice = 0.0`, `splice_anomaly = 50.0`, `belt_damage = 90.0`.
- **Sensor penalties:** `+5.0` at warning (`temp_c >= 40.0` or `sound >= 600`), `+10.0` at critical (`temp_c >= 55.0` or `sound >= 800`).
- **Failed sensor rule:** A `FAULT` or `N/A` sensor contributes **0 points** (never treated as normal) and appears as `FAULT`/`N/A` with chart gaps (`connectgaps=False`).
- **Belt position:** Approximated as bounding-box X as `%` of camera frame width (no belt-length encoder in this prototype).

### ESP32 -> Raspberry Pi JSON Contract (`\n`-terminated, `115200` baud)

```json
{
  "ts": 1727600000,
  "temp_c": 31.2,
  "sound": 420,
  "speed_rpm": 28,
  "pass_count": 12,
  "status": {"temp": "OK", "sound": "OK", "speed": "OK"},
  "motor": "RUNNING",
  "safety_switch": "ENABLED"
}
```

- `motor` (`RUNNING` | `STOPPED`) and `safety_switch` (`ENABLED` | `DISABLED`) are optional; if omitted, the UI shows `"inferred"` / `"UNKNOWN"`.
- Missing field -> `N/A`. `NaN`, non-numeric, out-of-range (`temp_c` outside `[-40, 125]`, `sound` outside `[0, 4095]`, `speed_rpm` outside `[0, 500]`), or `"FAULT"` -> `FAULT`. Send `null` (never `0`) for a dead sensor.
- Optional Pi -> ESP32 command when `ENABLE_STOP_COMMAND=1`: `{"cmd":"MOTOR_STOP"}` — your ESP32 firmware must implement it **and** independently stop the motor if serial goes silent.

---

## Raspberry Pi 4B & Cloudflare Tunnel

<details>
<summary>Raspberry Pi 4B Deployment (64-bit Raspberry Pi OS) &amp; systemd Autostart</summary>

```bash
sudo apt update && sudo apt install -y python3-venv python3-pip libatlas-base-dev
sudo usermod -aG dialout $USER && sudo reboot          # serial permission

git clone https://github.com/Venkatamanohar369/sih26008.git ~/sih26008
cd ~/sih26008
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-ai.txt
cp .env.example .env && nano .env                       # APP_MODE=LIVE, SERIAL_PORT=/dev/ttyUSB0, ADMIN_PASSWORD=...
```

Export your trained model on a PC and copy it to `models/` (class order must be `healthy_splice`, `splice_anomaly`, `belt_damage`):

```bash
yolo export model=best.pt format=ncnn imgsz=320
# copy best_ncnn_model/ into models/ (or place best.pt in models/ as fallback)
```

Start the dashboard:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Optional systemd service (`/etc/systemd/system/beltdash.service`):

```ini
[Unit]
Description=PredBelt (SIH26008) dashboard
After=network-online.target

[Service]
User=pi
WorkingDirectory=/home/pi/sih26008
ExecStart=/home/pi/sih26008/.venv/bin/streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now beltdash
```

</details>

<details>
<summary>Cloudflare Tunnel Remote Access (Separate from the App)</summary>

```bash
curl -L -o cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64.deb
sudo dpkg -i cloudflared.deb

# Option A: Quick temporary URL (changes each run)
cloudflared tunnel --url http://localhost:8501

# Option B: Permanent named tunnel (requires a domain on Cloudflare)
cloudflared tunnel login
cloudflared tunnel create sih26008
cloudflared tunnel route dns sih26008 dash.yourdomain.com
```

Create `~/.cloudflared/config.yml`:

```yaml
tunnel: sih26008
credentials-file: /home/pi/.cloudflared/<TUNNEL-ID>.json
ingress:
  - hostname: dash.yourdomain.com
    service: http://localhost:8501
  - service: http_status:404
```

```bash
cloudflared tunnel run sih26008
sudo cloudflared service install
```

Security note: only port `8501` is tunnelled; serial and motor controls are never exposed as network APIs. Set `ADMIN_PASSWORD` in `.env` and add a Cloudflare Access policy when exposing publicly.

</details>

---

## Testing & Verification

Run the automated test suite (`pytest` is executed on every push and pull request by [GitHub Actions CI](.github/workflows/ci.yml)):

```bash
pip install pytest
python -m pytest -v
```

### Hardware & Integration Verification Checklist

1. **DEMO Progression:** Run `streamlit run app.py`, verify the `DEMO` banner, watch `NORMAL -> WARNING -> CRITICAL` and the advisory `MOTOR STOP COMMAND` banner, and toggle **"Demo: inject temperature sensor fault"** to verify the Temperature card shows **FAULT** and sensor plots show a gap.
2. **LIVE Without Hardware:** Switch to `LIVE` -> verify `ESP32 OFFLINE`, `Serial DISCONNECTED`, `Camera OFFLINE`, and `COMMUNICATION FAULT`.
3. **LIVE Serial & Unplug Recovery:** Stream JSON lines over serial -> verify `ESP32 ONLINE` and `HEALTHY` heartbeat; unplug ESP32 -> `STALE` after `3 s`, `COMMUNICATION FAULT` after `5 s`, auto-reconnect on replug; send malformed lines -> `serial_malformed` increments without crashing.
4. **Vision Outage Isolation:** Unplug camera -> `CAMERA OFFLINE`, passes logged as `NOT scored`.
5. **Offline Resilience:** Disconnect Wi-Fi -> SQLite logging continues in `data/belt_monitor.db` and `logs/app.log`.

---

## Project Layout & Docs

```text
├── .github/workflows/ci.yml    # Automated syntax check & pytest CI
├── docs/
│   ├── ARCHITECTURE.md         # Pipeline design, module contracts & fault guarantees
│   ├── ROADMAP.md              # Implemented MVP vs. planned industrial expansion
│   └── TROUBLESHOOTING.md      # Serial, camera, YOLO NCNN, and tunnel fixes
├── images/                     # Practical benchtop conveyor rig & splice defect photos
├── models/                     # YOLOv8n NCNN / PT weights (gitignored aside from .gitkeep)
├── tests/test_core.py          # Automated parsing, fault, scoring, safety & DB tests
├── app.py                      # Streamlit industrial HMI
├── camera.py                   # Threaded USB webcam capture + synthetic DEMO frames
├── config.py                   # Environment config & prototype default thresholds
├── database.py                 # Parameterized SQLite WAL persistence
├── degradation.py              # Instant/EMA scoring & linear trend computation
├── engine.py                   # Single-instance background pipeline & snapshot state
├── safety.py                   # Telemetry heartbeat & motor/safety-switch helpers
├── telemetry.py                # Serial JSON reader, normalizer & DEMO generator
├── yolo_detector.py            # Ultralytics YOLOv8n NCNN/PT wrapper
├── requirements.txt            # Core HMI & telemetry dependencies
├── requirements-ai.txt         # Optional LIVE inference dependencies (ultralytics, ncnn)
└── .env.example                # Sample runtime configuration
```

---

## Community, Roadmap & Support

<div align="center">

If this project helped you build or study edge-AI conveyor health monitoring, **consider giving it a [star](https://github.com/Venkatamanohar369/sih26008/stargazers)**!

</div>

- **Report a bug:** [Open a Bug Report](https://github.com/Venkatamanohar369/sih26008/issues/new?template=bug_report.md)
- **Request a feature:** [Open a Feature Request](https://github.com/Venkatamanohar369/sih26008/issues/new?template=feature_request.md)
- **Troubleshoot hardware or setup:** See [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)
- **Explore planned upgrades:** See [`docs/ROADMAP.md`](docs/ROADMAP.md)
- **Contribute & Security:** Read [`CONTRIBUTING.md`](CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md), and [`SECURITY.md`](SECURITY.md)

Released under the [MIT License](LICENSE).
