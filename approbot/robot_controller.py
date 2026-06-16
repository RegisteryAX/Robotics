# approbot/robot_controller.py
# ─────────────────────────────────────────────────────────────
# Everything that talks to the Marty robot.
#
# Key fixes vs the old version:
#  - movements use sidestep (lateral) so Marty does NOT pivot/turn
#    and therefore does not fall over
#  - arms are explicitly raised AND lowered (they no longer stay up)
#  - eye LEDs are set for every expression
#  - no long blocking sleeps, so the dance is not painfully slow
# ─────────────────────────────────────────────────────────────

import time

import config
from color_matcher import ColorMatcher


class RobotController:

    def __init__(self, signals):
        self.marty   = None
        self.signals = signals
        self.matcher = ColorMatcher()

        # load color calibration if available
        if self.matcher.load():
            self.signals.log.emit("Color calibration loaded")
        else:
            self.signals.log.emit(
                "No calibration found - run color_calibration.py first!")

    # ── connection ─────────────────────────────────────────────
    def connect(self, ip):
        try:
            from martypy import Marty
            self.marty = Marty("wifi", ip)
            self.signals.log.emit(f"Connected to robot at {ip}")
            self.signals.status.emit("connected")
        except Exception as e:
            self.signals.log.emit(f"Connection failed: {e}")
            self.signals.status.emit("disconnected")

    def disconnect(self):
        try:
            if self.marty:
                self.marty.close()
                self.marty = None
            self.signals.log.emit("Disconnected from robot")
            self.signals.status.emit("disconnected")
        except Exception as e:
            self.signals.log.emit(f"Disconnect error: {e}")

    def is_connected(self):
        return self.marty is not None

    # ── sensors ────────────────────────────────────────────────
    def read_battery(self):
        if not self.marty:
            self.signals.log.emit("Not connected")
            return
        try:
            level = self.marty.get_battery_remaining()
            self.signals.battery.emit(f"{level}%")
        except Exception as e:
            self.signals.log.emit(f"Battery error: {e}")

    def _read_sensor_hex(self, side):
        """Try several add-on name formats, return a hex string or None."""
        for name in [side, "LeftColorSensor", "RightColorSensor", "left", "right"]:
            try:
                hex_color = self.marty.get_color_sensor_hex(name)
                if hex_color and str(hex_color).lower() not in ("none", ""):
                    return str(hex_color)
            except Exception:
                continue
        return None

    def read_color(self, side="left"):
        """
        Read the sensor and return the standard color code, using the
        calibration to find the closest match.
        """
        if not self.marty:
            return "N"
        try:
            hex_color = self._read_sensor_hex(side)
            if not hex_color:
                self.signals.color.emit("A")   # nothing read = air
                return "A"

            code = self.matcher.match(hex_color)
            self.signals.color.emit(code)
            self.signals.log.emit(f"Color: {hex_color} -> {code}")
            return code
        except Exception as e:
            self.signals.log.emit(f"Color error: {e}")
            return "N"

    # ── movement (no pivoting!) ────────────────────────────────
    def move(self, direction, count):
        """
        Move the robot 'count' steps in 'direction'.
        Uses sidestep for left/right so Marty never turns/pivots.

        NOTE: martypy's sidestep uses 'steps=' (not 'num_steps=')
        and walk uses 'num_steps='. They are different on purpose.
        """
        if not self.marty:
            return
        try:
            if direction == "U":      # forward
                self.marty.walk(num_steps=count, turn=0,
                                step_length=config.STEP_LENGTH,
                                move_time=config.MOVE_TIME)
            elif direction == "B":    # backward
                self.marty.walk(num_steps=count, turn=0,
                                step_length=-config.STEP_LENGTH,
                                move_time=config.MOVE_TIME)
            elif direction == "L":    # left - sidestep, no turning
                self.marty.sidestep("left", steps=count,
                                    step_length=config.STEP_LENGTH,
                                    move_time=config.MOVE_TIME)
            elif direction == "R":    # right - sidestep, no turning
                self.marty.sidestep("right", steps=count,
                                    step_length=config.STEP_LENGTH,
                                    move_time=config.MOVE_TIME)
        except Exception as e:
            self.signals.log.emit(f"Move error: {e}")

    # ── arms (raise AND lower) ─────────────────────────────────
    def set_arms(self, arm_code):
        """
        Apply arm positions based on the arm code (e.g. "ALU+ARU").
        IMPORTANT: this sets BOTH arms every time - any arm not named
        in the code is explicitly returned to neutral, so arms never
        get stuck up.
        """
        if not self.marty:
            return

        arm_parts = [a.strip() for a in arm_code.split("+") if a.strip()]

        # decide target angle for each arm based on the code
        left_angle  = config.ARM_NEUTRAL
        right_angle = config.ARM_NEUTRAL

        if "ALU" in arm_parts:
            left_angle = config.ARM_UP_ANGLE
        if "ALB" in arm_parts:
            left_angle = config.ARM_BACK_ANGLE
        if "ARU" in arm_parts:
            right_angle = config.ARM_UP_ANGLE
        if "ARB" in arm_parts:
            right_angle = config.ARM_BACK_ANGLE

        try:
            # martypy has a direct arms() helper - use it if available
            self.marty.arms(left_angle, right_angle, config.ARM_MOVE_TIME,
                            blocking=False)
        except Exception:
            # fallback to move_joint by name if arms() not available
            try:
                self.marty.move_joint("LeftArm",  left_angle,  config.ARM_MOVE_TIME)
                self.marty.move_joint("RightArm", right_angle, config.ARM_MOVE_TIME)
            except Exception as e:
                self.signals.log.emit(f"Arm error: {e}")

    # ── eyes / expression ──────────────────────────────────────
    def set_expression(self, exp_code):
        """
        Set the face pose AND the eye LED color for an expression.

        For the LED we use the Disco.EYES enum (hardware-addressed)
        instead of the string "eyes", because the string name depends
        on how the add-on is configured and often doesn't match.
        """
        if not self.marty:
            return

        pose, led = config.EXPRESSIONS.get(exp_code, ("normal", None))

        # import the enum for the eyes LED add-on
        try:
            from martypy import Marty as _M
            eyes_addon = _M.Disco.EYES
        except Exception:
            eyes_addon = "eyes"   # fallback to string name

        try:
            # face pose - non-blocking and fast
            self.marty.eyes(pose, move_time=config.EYE_MOVE_TIME, blocking=False)

            # eye LED color
            if led == "rainbow":
                try:
                    # signature is disco_named_pattern(add_on, pattern)
                    self.marty.disco_named_pattern(eyes_addon, "pinwheel")
                except Exception:
                    self.marty.disco_color((255, 255, 255), add_on=eyes_addon)
            elif led:
                self.marty.disco_color(led, add_on=eyes_addon)
            else:
                self.marty.disco_off(add_on=eyes_addon)
        except Exception as e:
            self.signals.log.emit(f"Expression error: {e}")

    def reset(self):
        """Return arms to neutral, face to normal, eyes off."""
        if not self.marty:
            return

        try:
            from martypy import Marty as _M
            eyes_addon = _M.Disco.EYES
        except Exception:
            eyes_addon = "eyes"

        try:
            self.set_arms("")              # both arms to neutral
            self.marty.eyes("normal", move_time=config.EYE_MOVE_TIME, blocking=False)
            self.marty.disco_off(add_on=eyes_addon)
        except Exception as e:
            self.signals.log.emit(f"Reset error: {e}")

    # ── simple manual actions ──────────────────────────────────
    def dance(self):
        if self.marty:
            try:
                self.marty.dance()
            except Exception as e:
                self.signals.log.emit(f"Dance error: {e}")

    def stop(self):
        if self.marty:
            try:
                self.marty.stop()
                self.reset()
            except Exception as e:
                self.signals.log.emit(f"Stop error: {e}")
