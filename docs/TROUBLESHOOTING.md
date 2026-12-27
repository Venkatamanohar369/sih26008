# Troubleshooting Guide — PredBelt (SIH26008)

## 1. Serial & ESP32 Issues (`LIVE` Mode)

- **`no serial port found` / `Serial DISCONNECTED`:**
  - Confirm the USB data cable is connected (many micro-USB/USB-C cables are power-only).
  - On **Linux / Raspberry Pi 4B**, ensure your user belongs to `dialout` and reboot:
    ```bash
    sudo usermod -aG dialout $USER && sudo reboot
    ```
  - Check the detected port (`ls /dev/ttyUSB* /dev/ttyACM*` on Linux or **Device Manager -> Ports** on Windows) and set `SERIAL_PORT` explicitly in `.env` (e.g., `SERIAL_PORT=/dev/ttyUSB0` or `SERIAL_PORT=COM3`).
- **`COMMUNICATION FAULT` or `STALE DATA`:**
  - `telemetry.py` marks data `STALE` after `3.0 s` and triggers `COMMUNICATION FAULT` after `5.0 s` without valid JSON.
  - Verify the ESP32 sketch outputs newline-terminated JSON at `115200` baud (`SERIAL_BAUD=115200`) and that no other serial monitor (Arduino IDE / PlatformIO / `screen`) holds the port open.
- **`serial_malformed` counter rises:**
  - Bootloader logs on ESP32 startup are ignored as `non-JSON line` if they do not start with `{`. Check for truncated lines, missing `\n`, or mismatched baud rate.

## 2. Camera & YOLOv8n Issues (`LIVE` Mode)

- **`CAMERA OFFLINE / NO FRAME`:**
  - Verify `CAMERA_INDEX` in `.env` (`0`, `1`, etc.). On Linux, check `ls /dev/video*`.
  - Passes that occur while the camera is offline are intentionally logged as `NOT scored` in `system_events` rather than scored with stale frames.
- **`YOLO ERROR` / `no model at ...`:**
  - Install AI dependencies: `pip install -r requirements-ai.txt`.
  - Export your model on a PC with matching class order (`healthy_splice`, `splice_anomaly`, `belt_damage`):
    ```bash
    yolo export model=best.pt format=ncnn imgsz=320
    ```
  - Copy the exported `best_ncnn_model/` folder (or `best.pt` fallback) into `models/`.

## 3. Streamlit & Cloudflare Tunnel Issues

- **Sidebar controls disabled (`Read-only view`):**
  - `ADMIN_PASSWORD` is configured in `.env`. Enter the password in the sidebar to unlock mode switching, demo reset, and stop-latch acknowledgement.
- **Page loads through Cloudflare Tunnel but does not live-update:**
  - Start Streamlit with `--server.enableCORS false --server.enableXsrfProtection false` only as a last resort behind a secured tunnel/Access policy, and ensure WebSockets are enabled on your Cloudflare hostname.
- **Switching from `DEMO` to `LIVE` shows old data:**
  - `DEMO` and `LIVE` are stored separately under `source` in `data/belt_monitor.db`. Each mode only displays its own rows.
