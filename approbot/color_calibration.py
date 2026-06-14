

import json
import sys

from config import CALIBRATION_FILE, STANDARD_COLORS


def hex_to_rgb(hex_color):
 
    hx = str(hex_color).strip().lstrip("#")
    if len(hx) < 6:
        hx = hx.zfill(6)
    r = int(hx[0:2], 16)
    g = int(hx[2:4], 16)
    b = int(hx[4:6], 16)
    return (r, g, b)


def read_sensor_hex(marty, side):
    
    
    for name in [side, "LeftColorSensor", "RightColorSensor", "left", "right"]:
        try:
            hex_color = marty.get_color_sensor_hex(name)
            if hex_color and str(hex_color).lower() not in ("none", ""):
                return str(hex_color)
        except Exception:
            continue
    return None


def sample_color(marty, side, samples=5):
    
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

    ip = input("\nEnter Marty's IP address : ").strip()
    if not ip:
        ip = "192.168.0.1"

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
        input(f"  → Place sensor over {name} ({code}) and press Enter...")
        rgb = sample_color(marty, side)
        if rgb:
            calibration[code] = {"name": name, "rgb": list(rgb)}
            print(f"     recorded {name}: RGB{rgb}\n")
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
