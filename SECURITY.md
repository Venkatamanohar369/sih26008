# Security Policy

## Supported Scope

**PredBelt (SIH26008)** is a prototype conveyor belt health monitoring HMI designed to run locally on a workstation (`DEMO` mode) or on a Raspberry Pi 4B (`LIVE` mode) behind an optional Cloudflare Tunnel.

| Component | Role |
| --- | --- |
| `app.py` | Streamlit HMI (`0.0.0.0:8501`), read-only when `ADMIN_PASSWORD` is set and unmatched |
| `engine.py`, `telemetry.py`, `camera.py` | Background hardware acquisition & serial I/O (not exposed as network APIs) |
| `database.py` | Parameterized SQLite WAL storage (`data/belt_monitor.db`) |

## Hardening Guidelines

1. **Always set `ADMIN_PASSWORD` in `.env`** before exposing port `8501` via Cloudflare Tunnel or a LAN. Without it, sidebar mode switching, demo reset, and stop-latch acknowledgement are unlocked.
2. **Keep `ENABLE_STOP_COMMAND=0` unless your ESP32 firmware implements independent fail-safe timeouts.** The dashboard is not a certified industrial safety controller; the physical motor safety switch remains the primary stop mechanism.
3. **Use Cloudflare Access** in front of permanent `cloudflared` hostnames and only tunnel port `8501`.
4. **Never commit `.env`** or model credentials/secrets to Git.

## Reporting a Vulnerability

If you find a security issue in this repository:

1. **Do not** publish exploit details in a public issue before maintainers can review it.
2. Open a [GitHub Security Advisory](https://github.com/Venkatamanohar369/sih26008/security/advisories/new) (preferred) or file a brief issue requesting private contact.
3. Include reproduction steps, affected files, and expected vs. actual behavior.
