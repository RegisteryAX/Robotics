# approbot/dance_parser.py
# ─────────────────────────────────────────────────────────────
# Reads a .dance file into moves + color/expression actions.
# ─────────────────────────────────────────────────────────────


def parse_dance_file(path):
    """
    Reads a .dance file and returns:
      - moves:   list of (count, direction)  e.g. [(1, "U"), (2, "B")]
      - actions: dict color_code -> (arm_code, expression_code)
                 e.g. {"N": ("ARU+ALB", "XNG"), "B": ("", "XSD")}

    Direction letters: U=forward, B=back, L=left, R=right
    """
    moves = []
    actions = {}

    with open(path, "r") as f:
        lines = [line.strip() for line in f.readlines()]

    # find where the ACT section starts
    if "ACT" in lines:
        act_index = lines.index("ACT")
    else:
        act_index = len(lines)

    # parse movement lines (skip the SEQ line at index 0)
    for line in lines[1:act_index]:
        if not line:
            continue
        count = int(line[:-1])    # all but last char = number of steps
        direction = line[-1]      # last char = direction letter
        moves.append((count, direction))

    # parse the ACT section (color rules)
    for line in lines[act_index + 1:]:
        if not line:
            continue
        parts = line.split()
        color_code = parts[0]

        arm_parts = []
        expression = "XNT"
        for part in parts[1:]:
            if part.startswith("X"):
                expression = part
            else:
                arm_parts.append(part)

        arm_code = "+".join(arm_parts) if arm_parts else ""
        actions[color_code] = (arm_code, expression)

    return moves, actions
