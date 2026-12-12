# Minimal Python application

## Run

On the current Windows/Codex host, put the Lumo Lift into pairing mode and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\python\run.ps1
```

For a portable Python installation:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m lumolift
```

Python 3.10 or newer and a Bluetooth LE adapter are required. The app is
offline-first and does not use the discontinued Lumo account or cloud service.

## macOS

Requirements: Python 3.10 or newer with tkinter, and Bluetooth turned on.

### Setup

Put the Lumo Lift into pairing mode, then run from the repository root:

```bash
python/run.sh
```

The script creates `.venv` and installs the package if either is missing, then
starts the app.

Check that your Python has tkinter with `python3 -c "import tkinter"`. If it
fails, use one of these:

- Homebrew Python: `brew install python-tk@3.13`, matching your Python version.
- Or install Python from [python.org](https://www.python.org/downloads/), which
  includes tkinter. Remove `.venv` afterwards so it is created again.

### Build a standalone app

After running `python/run.sh` once, build `Lumo Lift.app`:

```bash
packaging/macos/build_app.sh
```

The result is `dist/Lumo Lift.app`. Drag it to Applications to open it without a
terminal. Allow Bluetooth when macOS asks; the permission belongs to Lumo Lift,
not to your terminal. If it was denied, enable it under **System Settings →
Privacy & Security → Bluetooth**.

To use your own icon, save a square image as
`packaging/macos/original-icon.png` before building. Git ignores it.

The app is built for the processor of the Mac that builds it. It is not signed
with an Apple developer certificate or notarized, so other Macs may block it.
Build it again after changing the code.

### Bluetooth permission

macOS grants Bluetooth access to the terminal app that starts Python. Allow the
prompt on first use. If the scan finds nothing or the app closes when scanning,
open **System Settings → Privacy & Security → Bluetooth**, enable your terminal
app, and restart it.

### Do not pair in Bluetooth settings

Do not pair the sensor in macOS Bluetooth settings. The app scans for it and
connects directly. A sensor that is already connected elsewhere may not
advertise, so the scan will not find it.

### Local data

Step counters are stored in
`~/Library/Application Support/LumoLift/counters.json`.

### Tests

```bash
PYTHONPATH=python .venv/bin/python -m unittest discover -s tests -v
```

## Application features

| Area | Capability | Evidence/status |
| --- | --- | --- |
| Connection | Discover `Lumo*`, connect, initialize plugin/active communication, perform one refresh/`GET_LIVE` request, restore original flags on disconnect | Hardware-verified transport; app connection confirmed on macOS |
| Device | Manufacturer, firmware revision/capabilities, native voltage/charge/temperature | Hardware-verified |
| Coaching | Read, enable, disable, and verify by read-back | Hardware-verified, including reconnect persistence; off and on confirmed from the app on macOS |
| Feedback delay | Read current delay; set one of 3, 5, 10, 15, 30, 45, 60, or 120 seconds with read-back | Write confirmed from the app on macOS; persistence and alert timing not tested |
| Feedback session | Read total/remaining/good-posture time; start or stop with confirmation | Read verified; start/stop recovered from APK, not yet live-tested |
| Vibration | Request the APK's `BUZZ` test | Physically confirmed from the app on macOS |
| Monitoring | Poll `GET_LIVE`, display JSON events, activity, angle, steps, and posture | Off by default; Stop cancels polling and disables the sensor active-stream flag |
| Step gauges | Progress bars for daily `STEPS` and `STEPSH` (hour-boundary baseline) | Locally persisted across same-day reconnects/app restarts |
| Steps goal | Validate and Apply a local goal (minimum 100, default 10,000) used by both gauges | Local-only; no device BLE goal command exists in the APK |
| User profile | Read hardware/software IDs and owner; edit owner, height, weight, gender, and age | Direct device actions with confirmation; user-field read-back remains unconfirmed |
| Local thresholds | Classify forward/good/back with adjustable display thresholds | UI-independent local calculation; does not modify sensor firmware |

The APK's default display thresholds are forward below 85°, good from 85°
through 95°, and back above 95°. These are used only to interpret live `REC`
events. The device commands `SBB_GET` and `SBF_GET` time out on firmware revision
102424, and no supported setters were found, so the app does not invent device
angle/tolerance controls.

The original APK's steps goal screen validates a minimum of 100 steps and saves
the selected value as `STEP_GOAL` in app preferences. Goals are represented in
the cloud goals database; no `sendCommand`/BLE packet applies a steps goal to
the sensor. The Python app therefore labels its Apply action “local gauge” and
does not claim to write the goal to the device.

The APK also contains a cloud `LKGoal` model with defaults of 10,000 steps and
14,400 good-posture seconds (four hours). That is a cloud/app objective model,
not evidence of an additional sensor configuration endpoint.

Target-posture calibration remains a physical-device operation. The APK handles
`CALIB_START` as an incoming event and does not establish it as a safe outgoing
command.

## Architecture

The UI contains no BLE framing or device policy:

| Module | Responsibility |
| --- | --- |
| `python/lumolift/protocol.py` | Pure packet, CRC, JSON, bulk-control, property, and telemetry codecs |
| `python/lumolift/ble_transport.py` | Serialized GATT bulk-transfer request/response transport and unsolicited events |
| `python/lumolift/client.py` | UI-independent discovery, lifecycle, configuration, read-back, and monitoring API |
| `python/lumolift/monitoring.py` | Pure posture classification with replaceable local thresholds |
| `python/lumolift/steps.py` | Pure step-goal validation and progress calculations |
| `python/lumolift/counters.py` | Local persistent continuity for raw step counters across same-day restarts |
| `python/lumolift/gui.py` | Minimal Tkinter presentation and background-event-loop bridge |
| `python/lumolift/__main__.py` | `python -m lumolift` entry point |

Another UI, command-line client, Android bridge, or automated test harness can
reuse `LumoLiftClient` without importing Tkinter.

The **User profile** tab exposes direct sensor fields for owner, height, weight,
gender, and age. Owner application sends the recovered `OWN(owner, "")` form at
the user's request and verifies it using `OWNER_GET`. User-field commands have
no confirmed read-back.

## Reusable API example

```python
import asyncio
from lumolift.client import LumoLiftClient


async def inspect():
    client = LumoLiftClient()
    try:
        snapshot = await client.connect()
        print(snapshot.version, snapshot.battery)
        print("coaching:", await client.get_coaching_enabled())
        print("delay:", await client.get_feedback_delay())
    finally:
        await client.disconnect()


asyncio.run(inspect())
```

Configuration methods validate inputs and read settings back where a query is
available. `disconnect()` stops monitoring and restores the communication flags
that were present before connection.

## Tests

Run the UI-independent suite from the repository root:

```powershell
$env:PYTHONPATH = (Resolve-Path '.\python').Path
python -m unittest discover -s tests -v
```

The suite currently covers protocol framing, CRCs, bulk-control byte order,
limits, telemetry decoding, JSON decoding, and posture classification. Hardware
smoke tests are kept under `.tools/` and preserve or restore original settings.
