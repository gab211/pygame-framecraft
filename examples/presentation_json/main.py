"""Load a presentation from JSON using the normal presentation engine."""
from frameCraftPresentation import Presentation
from ball import BallExperiment


def main():
    deck = Presentation.from_json("examples/presentation_json/presentation.json",
                                  simulations={"ball": BallExperiment})
    deck.start()


if __name__ == "__main__":
    main()