from frameCraftPresentation import Presentation, PresentationTheme, Slide


deck = Presentation(
    title="frameCraft Presentations",
    theme=PresentationTheme(preset="dark", accent=(90, 200, 220)),
    slides=[
        Slide("intro", "title", "Ideas in motion",
              subtitle="Presentations with frameCraft"),
        Slide("features", "content", "A clear story", bullets=[
            "Present ideas with clean, readable slides",
            "Navigate with PageDown and PageUp",
            "Use the same Python project across environments",
        ]),
        Slide("story", "content", "From idea to presentation",
              text="A good presentation makes space for the idea. "
                   "Use short paragraphs to introduce a topic, then guide your "
                   "audience through the important details at a comfortable pace."),
        Slide("columns", "two_columns", "Two perspectives",
              text="On the left, introduce the challenge and explain why it matters.",
              right_bullets=["On the right, describe the response",
                             "Keep each point focused and easy to follow"]),
    ],
)

deck.start()
