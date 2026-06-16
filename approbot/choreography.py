import config


class ChoreographyRunner:

    def __init__(self, robot, server, signals):
        self.robot   = robot
        self.server  = server
        self.signals = signals
        self.moves   = []
        self.actions = {}
        self.running = False

    def load(self, moves, actions):
        self.moves   = moves
        self.actions = actions

    def run(self, max_moves):
        """
        Run the choreography for max_moves steps.
        If max_moves > number of moves in the file, the sequence loops.
        """
        
        self.running = True
        total = max_moves if max_moves > 0 else len(self.moves)
        move_index  = 0
        total_score = 0

        self.signals.log.emit(f"Starting choreography - {total} moves")

        for step in range(total):
            if not self.running:
                self.signals.log.emit("Choreography stopped")
                break

            # pick the move (loop if needed)
            count, direction = self.moves[move_index % len(self.moves)]
            move_index += 1

            self.signals.log.emit(
                f"--- Move {step + 1}/{total}: {count}{direction} ---")

            # 1. read color BEFORE moving (where we are standing now)
            color = self.robot.read_color()

            # 2. look up the action for this color
            arm, exp = self.actions.get(color, ("", "XNT"))

            # 3. show the expression (eyes + face) and arms
            self.robot.set_expression(exp)
            self.robot.set_arms(arm)

            # 4. do the movement - use the file's step count directly,
            #    plus any EXTRA_STEPS configured (0 by default).
            steps = count + config.EXTRA_STEPS
            self.robot.move(direction, steps)

            # 5. report to the server (only matters if registered)
            points = self.server.send_step(color, arm, exp)
            total_score += points
            if self.server.is_registered():
                self.signals.score.emit(str(total_score))

            # 6. reset arms/eyes to neutral before the next move
            self.robot.reset()

        # final score
        if self.server.is_registered():
            self.server.get_score()
            self.signals.log.emit(f"Finished! Score: {total_score}")
            # tell the server we are done so it stops showing us
            # as "in choreography" and finalises our score
            self.server.bye()
            self.signals.log.emit("Told server we are done (bye)")
        else:
            self.signals.log.emit(
                "Finished! (No server connected - score stays 0. "
                "Register with a server to get points.)")

        self.running = False

    def stop(self):
        self.running = False