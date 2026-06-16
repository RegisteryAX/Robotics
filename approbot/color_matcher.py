

import json
import os

from config import CALIBRATION_FILE


def hex_to_rgb(hex_color):
    """Turn '#1a2b3c' into (26, 43, 60)."""
    hx = str(hex_color).strip().lstrip("#")
    if len(hx) < 6:
        hx = hx.zfill(6)
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


class ColorMatcher:
    
    #Holds the calibrated colors and matches new readings to them.
    

    def __init__(self):
        self.calibration = {}   #rgb
        self.loaded = False

    def load(self):
        #Load color_calibration.json. Returns True if successful.
        if not os.path.exists(CALIBRATION_FILE):
            return False
        try:
            with open(CALIBRATION_FILE, "r") as f:
                data = json.load(f)
            self.calibration = {
                code: tuple(info["rgb"]) for code, info in data.items()
            }
            self.loaded = True
            return True
        except Exception:
            return False

    def match(self, hex_color):
        #give a hex reading and use the euclidian distance to know the color
        
        if not self.calibration:
            return "N"   # no calibration default to black

        r, g, b = hex_to_rgb(hex_color)

        best_code = "N"
        best_distance = float("inf")

        for code, (cr, cg, cb) in self.calibration.items():
            distance = ((r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2) ** 0.5
            if distance < best_distance:
                best_distance = distance
                best_code = code

        return best_code
