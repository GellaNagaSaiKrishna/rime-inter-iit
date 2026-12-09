#import "../lib.typ": *
#let slide = slide.with(sec: [Part 3 · Say it right])

#slide(
  title: [Part 3: a 1.5B frontend trained on spoken forms from code],
  takeaway: [Tamil–English facts heard correctly rise from 0.31 to 0.74, at 0.5 s per reply against 327 s for the 24B baseline.],
)[
  #grid(
    columns: (0.78fr, 1.4fr),
    column-gutter: 0.8cm,
    align: (left + horizon, center + horizon),
    card([Method])[
      - 128 templates, slots filled by code
      - Rules write the spoken form, so labels are correct
      - Qwen2.5-1.5B + LoRA, 1.67 GPU-h
      - Verifier falls back to rules
    ],
    {
      show table: set text(size: 16.5pt)
      table(
        columns: (auto, auto, auto, auto),
        align: (left, center, center, center),
        toprule,
        [Facts, names], [Base], [Ours], [Δ, 95% CI],
        midrule,
        [Test, hi–en], [0.86], [0.86], [0.00 \[−0.07, 0.06\]],
        lightrule,
        [Test, ta–en], [0.31], [*0.74*], [+0.43 \[0.27, 0.57\]],
        midrule,
        [Official, text], [0.29], [*0.57*], [+0.27 \[0.19, 0.36\]],
        bottomrule,
      )
    },
  )
  #v(0.1cm)
  #cap[Test: 100 own replies, ASR of the frozen voice. Official: other teams' replies, text-level proxy. Against the rules alone the model ties in audio, so most of the gain comes from correct spoken forms.]
]
