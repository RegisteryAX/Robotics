# approbot/robot_controller.py


import time

import config
from color_matcher import ColorMatcher


class RobotController:

    def __init__(self, signals):
        self.marty   = None
        self.signals = signals
        self.matcher = ColorMatcher()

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


    #movement
    def move(self, direction, count):
        if not self.marty:
            return
        try:
            if direction == "U":      # forward
                self.marty.walk(num_steps=count, step_length=config.STEP_LENGTH,
                                move_time=config.MOVE_TIME)
            elif direction == "B":    # backward
                self.marty.walk(num_steps=count, step_length=-config.STEP_LENGTH,
                                move_time=config.MOVE_TIME)
            elif direction == "L":    # left - sidestep, no turning
                self.marty.sidestep("left", num_steps=count,
                                    step_length=config.STEP_LENGTH,
                                    move_time=config.MOVE_TIME)
            elif direction == "R":    # right - sidestep, no turning
                self.marty.sidestep("right", num_steps=count,
                                    step_length=config.STEP_LENGTH,
                                    move_time=config.MOVE_TIME)
        except Exception as e:
            self.signals.log.emit(f"Move error: {e}")

    # ── arms (raise AND lower) ─────────────────────────────────
    def set_arms(self, arm_code):

        if not self.marty:
            return

        arm_parts = [a.strip() for a in arm_code.split("+") if a.strip()]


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
            #utiliser l'helper des mains si dispo
            self.marty.arms(left_angle, right_angle, config.ARM_MOVE_TIME)
        except Exception:
            #sinon avec joint
            try:
                self.marty.move_joint("LeftArm",  left_angle,  config.ARM_MOVE_TIME)
                self.marty.move_joint("RightArm", right_angle, config.ARM_MOVE_TIME)
            except Exception as e:
                self.signals.log.emit(f"Arm error: {e}")

    #eyes expression
    def set_expression(self, exp_code):

        if not self.marty:
            return

        pose, led = config.EXPRESSIONS.get(exp_code, ("normal", None))

        try:
            # face pose
            self.marty.eyes(pose, move_time=400)

            # eye LED color
            if led == "rainbow":
                try:
                    self.marty.disco_named_pattern("rainbow", add_on="eyes")
                except Exception:
                    self.marty.disco_color("#ffffff", add_on="eyes")
            elif led:
                self.marty.disco_color(led, add_on="eyes")
            else:
                self.marty.disco_off(add_on="eyes")
        except Exception as e:
            self.signals.log.emit(f"Expression error: {e}")

    def reset(self):

        if not self.marty:
            return
        try:
            self.set_arms("")              # both arms to n eutral
            self.marty.eyes("normal", move_time=400)
            self.marty.disco_off(add_on="eyes")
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
