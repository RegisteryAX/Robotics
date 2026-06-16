# approbot/color_calibration.py
# ─────────────────────────────────────────────────────────────
# Color calibration tool.
#
# Run this BEFORE using the main robot app. It walks you through
# each color: you place Marty's color sensor over a pad, press
# Enter, and it records the hex/RGB the sensor actually sees.
# Everything is saved to color_calibration.json.
#
# The main app then loads this file and matches live readings to
# the closest calibrated color - which is far more reliable than
# guessing fixed RGB values, because it uses YOUR pads under YOUR
# lighting.
#
# Run:  python color_calibration.py
# ─────────────────────────────────────────────────────────────

import json
import sys

from config import CALIBRATION_FILE, STANDARD_COLORS


def hex_to_rgb(hex_color):
    """Turn '#1a2b3c' (or '1a2b3c') into (26, 43, 60)."""
    hx = str(hex_color).strip().lstrip("#")
    if len(hx) < 6:
        hx = hx.zfill(6)
    r = int(hx[0:2], 16)
    g = int(hx[2:4], 16)
    b = int(hx[4:6], 16)
    return (r, g, b)


def read_sensor_hex(marty, side):
    """
    Try a few add-on name formats because different firmware
    versions name the color sensor differently.
    Returns a hex string or None.
    """
    for name in [side, "LeftColorSensor", "RightColorSensor", "left", "right"]:
        try:
            hex_color = marty.get_color_sensor_hex(name)
            if hex_color and str(hex_color).lower() not in ("none", ""):
                return str(hex_color)
        except Exception:
            continue
    return None


def sample_color(marty, side, samples=5):
    """
    Take several readings and average them, so one bad reading
    doesn't ruin the calibration.
    """
    reds, greens, blues = [], [], []
    for _ in range(samples):
        hex_color = read_sensor_hex(marty, side)
        if hex_color:
            r, g, b = hex_to_rgb(hex_color)
            reds.append(r)
            greens.append(g)
            blues.append(b)

    if not reds:
        return None

    avg = (
        sum(reds)   // len(reds),
        sum(greens) // len(greens),
        sum(blues)  // len(blues),
    )
    return avg


def main():
    print("=" * 50)
    print("  MARTY COLOR CALIBRATION")
    print("=" * 50)

    ip = input("\nEnter Marty's IP address [192.168.0.53]: ").strip()
    if not ip:
        ip = "192.168.0.53"

    side = input("Which sensor side? (left/right) [left]: ").strip()
    if not side:
        side = "left"

    # connect to the robot
    try:
        from martypy import Marty
        marty = Marty("wifi", ip)
        print(f"\nConnected to Marty at {ip}\n")
    except Exception as e:
        print(f"Could not connect: {e}")
        sys.exit(1)

    calibration = {}

    print("For each color, place Marty's color sensor over the pad,")
    print("then press Enter to record it.\n")
    print("For 'Air', lift Marty's foot / hold it in the air with")
    print("nothing under the sensor.\n")

    for code, name in STANDARD_COLORS.items():
        # We take TWO separate readings per color (reposition the sensor
        # between them) and average them. This makes the calibration more
        # reliable than a single placement, because it covers small
        # differences in angle / position over the pad.
        readings = []
        for n in (1, 2):
            input(f"  → Place sensor over {name} ({code}) "
                  f"- reading {n}/2, press Enter...")
            rgb = sample_color(marty, side)
            if rgb:
                readings.append(rgb)
                print(f"     reading {n}: RGB{rgb}")
            else:
                print(f"     reading {n}: no value")

        if readings:
            # average the two readings component by component
            r = sum(c[0] for c in readings) // len(readings)
            g = sum(c[1] for c in readings) // len(readings)
            b = sum(c[2] for c in readings) // len(readings)
            avg = (r, g, b)
            calibration[code] = {"name": name, "rgb": list(avg)}
            print(f"     recorded {name}: RGB{avg}\n")
        else:
            print(f"     WARNING: no reading for {name}, skipping\n")

    # save to JSON
    with open(CALIBRATION_FILE, "w") as f:
        json.dump(calibration, f, indent=2)

    print("=" * 50)
    print(f"  Calibration saved to {CALIBRATION_FILE}")
    print("=" * 50)
    print("\nRecorded colors:")
    for code, data in calibration.items():
        print(f"  {code} ({data['name']}): RGB{tuple(data['rgb'])}")

    try:
        marty.close()
    except Exception:
        pass


if __name__ == "__main__":
    main()