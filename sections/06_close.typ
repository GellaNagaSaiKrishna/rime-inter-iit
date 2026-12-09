#import "../lib.typ": *
#let slide = slide.with(sec: [Rigour and takeaways])

#slide(title: [Rigour and reproducibility])[
  #rowlist(
    widths: (0.62fr, 1.6fr),
    size: 18pt,
    y: 11pt,
    ([Controlled comparisons], [Every part changes one factor: the data, the speaker memory or checkpoint, the frontend, or the scorer]),
    ([Confidence intervals], [Appendix A bootstrap, 1,000 replicates, the same draws for system and baseline]),
    ([Reproduction], [Rerunning the frozen commands reproduced all 60 Part 1 and 150 Part 2 clips byte for byte, and both Part 3 rewrite sets text for text]),
    ([One disclosed fix], [A 24-line Part 3 wrapper for a date-parsing crash on one reply. No frozen file changed, and the other 49 replies are identical]),
    ([Limits], [Small, partly team-written dev sets, one listener per language, and ASR as a stand-in for listeners]),
  )
]

#slide(
  title: [What carries over beyond this task],
  takeaway: [In each part, the smallest model we tried that met the baseline is the one we kept.],
)[
  #lblock(width: 94%)[
    #set text(size: 20pt)
    + In a cloner with only an audio prompt, voice, accent and language come from one input. A separate speaker vector is needed, and projecting language out of it works.
    + A TTS voice reads numbers only in the language it is speaking, so spoken forms must be written in the reply's language.
    + Small models trained on spoken forms that code generates, with a rule fallback, beat a prompted 24B model and rewrite a reply in 0.5 s instead of 327 s.
  ]
]
