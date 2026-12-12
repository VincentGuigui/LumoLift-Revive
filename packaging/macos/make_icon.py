"""Make the app icon (macOS only).

With no arguments, draw the project's icon and write LumoLift.icns next to this
script. With "SOURCE.png OUTPUT.icns", convert that image instead.
"""

from pathlib import Path
import subprocess
import sys
import tempfile

from AppKit import (
    NSBezierPath,
    NSBitmapImageFileTypePNG,
    NSBitmapImageRep,
    NSColor,
    NSDeviceRGBColorSpace,
    NSGradient,
    NSGraphicsContext,
)
from Foundation import NSMakeRect

SIZE = 1024


def colour(red, green, blue):
    return NSColor.colorWithSRGBRed_green_blue_alpha_(
        red / 255, green / 255, blue / 255, 1.0
    )


def rounded(x, y, width, height, radius):
    return NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
        NSMakeRect(x, y, width, height), radius, radius
    )


def draw(path: Path) -> None:
    image = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, SIZE, SIZE, 8, 4, True, False, NSDeviceRGBColorSpace, 0, 0
    )
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(
        NSGraphicsContext.graphicsContextWithBitmapImageRep_(image)
    )

    # Background tile, following the macOS icon grid. The origin is bottom left.
    NSGradient.alloc().initWithStartingColor_endingColor_(
        colour(14, 92, 104), colour(38, 180, 168)
    ).drawInBezierPath_angle_(rounded(100, 100, 824, 824, 185), 90)

    # Vertebrae: (centre x, bottom y, width), along a gentle upright curve.
    colour(255, 255, 255).setFill()
    for centre, bottom, width in (
        (512, 214, 250),
        (482, 308, 224),
        (470, 402, 198),
        (490, 496, 180),
        (512, 590, 162),
    ):
        rounded(centre - width / 2, bottom, width, 70, 35).fill()

    # Head, in a warm accent colour.
    colour(255, 190, 92).setFill()
    NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(434, 690, 156, 156)).fill()

    NSGraphicsContext.restoreGraphicsState()
    image.representationUsingType_properties_(
        NSBitmapImageFileTypePNG, {}
    ).writeToFile_atomically_(str(path), True)


def write_icns(master: Path, output: Path) -> None:
    with tempfile.TemporaryDirectory() as directory:
        iconset = Path(directory) / "icon.iconset"
        iconset.mkdir()
        for points in (16, 32, 128, 256, 512):
            for scale, suffix in ((1, ""), (2, "@2x")):
                pixels = str(points * scale)
                target = iconset / f"icon_{points}x{points}{suffix}.png"
                subprocess.run(
                    ["sips", "-z", pixels, pixels, str(master), "--out", str(target)],
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(output)], check=True
        )


def main() -> None:
    if len(sys.argv) == 3:
        write_icns(Path(sys.argv[1]), Path(sys.argv[2]))
        return
    with tempfile.TemporaryDirectory() as directory:
        master = Path(directory) / "master.png"
        draw(master)
        write_icns(master, Path(__file__).resolve().parent / "LumoLift.icns")


if __name__ == "__main__":
    main()
