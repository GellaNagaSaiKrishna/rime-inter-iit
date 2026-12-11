#import "../lib.typ": *
#let slide = slide.with(sec: [Takeaways])

// Findings and limits are from the report's Discussion and Limits section.
#slide(
  title: [What carries over, and what limits it],
  takeaway: [In each part, we kept the smallest model that met the baseline.],
)[
  #grid(
    columns: (1.25fr, 1fr),
    column-gutter: 0.9cm,
    align: top,
    card([What generalises])[
      + With a separate speaker vector, the language can be projected out.
      + With only an audio prompt, only training can fix the accent.
      + A TTS voice needs numbers written as spoken words.
      + A small model trained on spoken forms can beat a 24B model.
    ],
    card([Limits])[
      - Small, partly team-written dev sets
      - ASR stands in for listeners
      - Part 1 precision is optimistic
      - Maithili cannot be scored automatically
    ],
  )
]
