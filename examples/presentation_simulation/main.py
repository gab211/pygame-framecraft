"""A frameCraft scene embedded in a presentation, without another loop."""
import frameCraft as fc
import frameCraftGFX as gfx
import frameCraftUI as ui
from frameCraftPresentation import Presentation, SimulationAdapter, Slide


class BallExperiment(SimulationAdapter):
    def enter(self, context):
        self.ball = fc.ENTITY("experiment_ball", pos=(0, 0))
        self.paused = False
        self.reset()
        for direction in ("left", "right", "up", "down"):
            fc.BIND("ball_" + direction, direction)

        def update(frame):
            if not self.paused:
                for direction, velocity in (("left", (-240, 0)), ("right", (240, 0)),
                                            ("up", (0, -240)), ("down", (0, 240))):
                    if frame.pressed("ball_" + direction):
                        self.vx, self.vy = velocity
                self.x = max(30, min(1250, self.x + self.vx * frame.dt))
                self.y = max(190, min(690, self.y + self.vy * frame.dt))
                if self.x in (30, 1250):
                    self.vx = -self.vx
                if self.y in (190, 690):
                    self.vy = -self.vy
            width, height = frame.window
            if width > 0 and height > 0:
                viewport = ui.Viewport((0, 0, width, height), (0, 0, 1280, 720))
                self.ball.x, self.ball.y = viewport.to_screen(self.x, self.y)
                gfx.set_gfx(self.ball, [gfx.P_CIRCLE(0, 0, max(1, int(25 * viewport.scale)),
                                                     fill=(80, 190, 220))])
        fc.RULE(update)
        update(context)

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def reset(self):
        self.x, self.y = 640.0, 400.0
        self.vx, self.vy = 240.0, 0.0


def main():
    deck = Presentation(title="Interactive presentation", slides=[
        Slide("intro", "title", "An experiment", subtitle="PageDown to begin"),
        Slide("experiment", "simulation", "Move the ball with the arrow keys",
              simulation=BallExperiment),
        Slide("end", "title", "Thank you", subtitle="PageUp to try again"),
    ])
    deck.start()


if __name__ == "__main__":
    main()