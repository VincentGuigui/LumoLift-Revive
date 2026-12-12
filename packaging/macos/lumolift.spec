# PyInstaller recipe for "Lumo Lift.app". Build it with build_app.sh.
from pathlib import Path

here = Path(SPECPATH)
project_root = here.parent.parent
icon = here / "original-icon.icns"
if not icon.exists():
    icon = here / "LumoLift.icns"

analysis = Analysis(
    [str(here / "app_entry.py")],
    pathex=[str(project_root / "python")],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    exclude_binaries=True,
    name="Lumo Lift",
    console=False,
)
files = COLLECT(exe, analysis.binaries, analysis.datas, name="Lumo Lift")
app = BUNDLE(
    files,
    name="Lumo Lift.app",
    icon=str(icon),
    bundle_identifier="com.lumolift.revive",
    version="0.1.0",
    info_plist={
        # macOS stops an app that uses Bluetooth without saying why.
        "NSBluetoothAlwaysUsageDescription": (
            "Lumo Lift uses Bluetooth to connect to your posture sensor."
        ),
        "NSHighResolutionCapable": True,
    },
)
