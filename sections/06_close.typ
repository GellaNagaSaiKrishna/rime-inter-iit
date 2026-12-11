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
      + In a cloner with only an audio prompt, voice, accent and language come from one input. Projecting language out of a separate speaker vector works.
      + A TTS voice reads numbers only in the language it is speaking, so spoken forms must be written in the reply's language.
      + Small models trained on spoken forms from code, with a rule fallback, beat a prompted 24B model and are more than 10× faster.
    ],
    card([Limits])[
      - Small, partly team-written dev sets
      - One listener per language
      - ASR stands in for listeners
      - Part 1 precision is optimistic
      - Maithili cannot be scored automatically
    ],
  )
]
