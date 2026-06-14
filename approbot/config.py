
CALIBRATION_FILE = "color_calibration.json"


STANDARD_COLORS = {
    "N": "Black",
    "P": "Purple",
    "B": "Dark Blue",
    "Y": "Yellow",
    "C": "Sky Blue",
    "G": "Green",
    "R": "Red",
    "A": "Air (nothing)",   
}


EXPRESSIONS = {
    "XNT": ("normal",  None),       # neutral  - eyes off
    "XSD": ("normal",  "#0000ff"),  # sad      - eyes blue
    "XNG": ("angry",   "#ff0000"),  # angry    - eyes red
    "XHP": ("excited", "#00ff00"),  # happy    - eyes green
    "XDN": ("excited", "rainbow"),  # playful  - eyes rainbow
}


EXTRA_STEPS = 0


MOVE_TIME = 1000


STEP_LENGTH = 30


EYE_MOVE_TIME = 250


ARM_UP_ANGLE   = 90
ARM_BACK_ANGLE = -90
ARM_NEUTRAL    = 0
ARM_MOVE_TIME  = 500
