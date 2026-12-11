#import "../lib.typ": *
#let slide = slide.with(sec: [Part 1 · Data from almost nothing])

#let fbox(fill-col: rgb("#f8fafc"), stroke-col: rgb("#475569"), body) = rect(
  width: 100%,
  radius: 4pt,
  fill: fill-col,
  stroke: 0.9pt + stroke-col,
  inset: (x: 7pt, y: 5pt),
  align(left, text(size: 13pt, body)),
)

#slide(
  title: [Part 1: grammar markers filter Maithili pairs],
  takeaway: [OP2 raises precision from 0.766 to 0.978, keeping 4,338 clean pairs (7.56 h) for Part 2.],
)[
  #grid(
    columns: (1.05fr, auto, 1.9fr, auto, 0.9fr),
    align: center + horizon,
    column-gutter: 5pt,
    fbox[
      *1. Input & Acoustic Gate* \
      10,031 baseline pairs (18.06 h) \
      • Speech frames ≥ 0.50 \
      • Clipped samples ≤ 0.001
    ],
    text(size: 16pt, weight: "bold")[→],
    stack(
      dir: ttb,
      spacing: 4pt,
      fbox(fill-col: rgb("#f0fdf4"), stroke-col: rgb("#16a34a"))[
        *2a. Maithili Grammar* \
        ≥ 1 form (_achi_, _chal_), marker ratio ≥ 0.55, no Hindi aux (_tha_)
      ],
      fbox(fill-col: rgb("#eff6ff"), stroke-col: rgb("#2563eb"))[
        *2b. Undetermined-Text Rescue* _(or)_ \
        Text LID undet., no hi/bho tokens, MMS-LID P(hi) ≤ 0.20, MMS CER ≤ 0.45
      ],
    ),
    text(size: 16pt, weight: "bold")[→],
    fbox(fill-col: rgb("#fefce8"), stroke-col: rgb("#ca8a04"))[
      *3. OP2 Output* \
      *4,338 pairs* \
      *7.56 hours* \
      Precision: *0.978*
    ],
  )
  #v(0.2cm)
  #{
    show table: set text(size: 15.5pt)
    set table(inset: (x: 9pt, y: 4.5pt))
    table(
      columns: (auto, auto, auto, auto, auto),
      align: (left, center, center, center, right),
      toprule,
      [Rule], [Precision], [95% CI], [Strict], [Hours kept],
      midrule,
      [Baseline (tag stripping)], [0.766], [0.701–0.820], [0.599], [18.06],
      lightrule,
      [Anti-Hindi (block Hindi cues)], [0.879], [0.800–0.929], [0.717], [8.52],
      lightrule,
      [Rescue, tight (strict LID + ASR)], [0.943], [0.882–0.974], [0.774], [9.78],
      lightrule,
      [All signals (AND all checks)], [0.972], [0.904–0.992], [0.778], [6.63],
      lightrule,
      [*OP2 (frozen)* (grammar OR rescue)], [*0.978*], [*0.922–0.994*], [*0.820*], [*7.56*],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[192 resolved pairs of a 196-pair native audit, Wilson CIs. Strict counts mixed-language pairs as wrong. \ 40k untranscribed clips excluded to avoid ASR hallucinations; 0.978 is optimistic (measured on selection set).]
]
