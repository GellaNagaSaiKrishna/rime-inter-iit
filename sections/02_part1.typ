#import "../lib.typ": *
#let slide = slide.with(sec: [Part 1 · Data from almost nothing])

#let fbox(fill-col: luma(246), stroke-col: faint, stroke-w: 0.9pt, body) = rect(
  width: 100%,
  radius: 4pt,
  fill: fill-col,
  stroke: stroke-w + stroke-col,
  inset: (x: 7pt, y: 5pt),
  align(left, text(size: 15pt, fill: body-ink, body)),
)

#slide(
  title: [Part 1: grammar markers filter Maithili pairs],
  takeaway: [OP2 raises precision from 0.766 to 0.978 and keeps 4,338 pairs (7.56 h).],
)[
  #grid(
    columns: (1.25fr, auto, 1.35fr, auto, 1fr),
    align: center + horizon,
    column-gutter: 6pt,
    fbox[
      *1. Clean-audio gate* \
      10,031 baseline pairs (18.06 h)
    ],
    text(size: 16pt, weight: "bold", fill: mid)[→],
    stack(
      dir: ttb,
      spacing: 4pt,
      fbox(fill-col: white)[*2a. Maithili grammar* \ _achi_, _chal_, no Hindi _tha_],
      fbox(fill-col: white)[*2b. Or rescue* \ audio LID + ASR check],
    ),
    text(size: 16pt, weight: "bold", fill: mid)[→],
    fbox(fill-col: wash, stroke-col: ink, stroke-w: 1.1pt)[
      *3. OP2 output* \
      4,338 pairs, 7.56 h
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
  #cap[192 resolved pairs of a 196-pair native audit, Wilson CIs. Strict counts mixed-language pairs as wrong. \ The 0.978 is measured on the pairs the rule was chosen on, so it is optimistic.]
]
