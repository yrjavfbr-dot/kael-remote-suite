# Kael Remote Suite

A consent-based, self-hosted device presence and notification console.

## Included
- Responsive dashboard for paired devices.
- One-time pairing codes and per-device API tokens.
- Visible Python agent with explicit local approval before pairing.
- Heartbeats, online/offline status, revocation, and audit events.
- Opt-in harmless text notifications.
- Manual bind host/port configuration and public-IP discovery helper.
- No stealth, persistence, arbitrary shell, keylogging, screen capture, file browsing, or hidden control.

## Quick start
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m server.app
```
Open http://127.0.0.1:8080. Change KAEL_ADMIN_PASSWORD before exposing the service.

## Pair a device
1. Sign in and create a pairing code.
2. On a device you own/control, run:
```bash
python agent/kael_agent.py --server http://127.0.0.1:8080 --pair-code YOUR_CODE
```
3. Review the server and device information; type PAIR to approve.
4. Store the device token securely.

Use HTTPS behind a production reverse proxy; do not expose Flask's development server directly.

## Configuration
Set KAEL_HOST, KAEL_PORT, KAEL_ADMIN_USER, KAEL_ADMIN_PASSWORD, KAEL_SECRET_KEY, and KAEL_DATABASE in .env. The Network page displays the observed public IP only; it does not scan or test inbound ports.

## Mobile
The dashboard is responsive in mobile browsers. The agent targets Python 3.10+ desktops/servers; Android packaging is not included.

## Security
Use unique credentials and a long secret, HTTPS, firewall/VPN restrictions, and pair only devices you are authorized to administer. Notifications require local opt-in.
