#import "../lib.typ": *
#let slide = slide.with(sec: [Part 1 · Data from almost nothing])

#slide(
  title: [Part 1: grammar markers filter Maithili pairs],
  takeaway: [OP2 raises precision from 0.766 to 0.978 and keeps 4,338 pairs (7.56 h).],
)[
  #say(size: 18pt)[
    Vaani: *465 h* of Maithili, *18.06 h* transcribed, but it still holds Hindi and noise. \
    *OP2* keeps clean clips with *Maithili forms* (_achi_, _chal_, no _tha_) or a *LID + ASR* rescue.
  ]
  #v(0.2cm)
  #{
    show table: set text(size: 17.5pt)
    set table(inset: (x: 11pt, y: 5.5pt))
    table(
      columns: (auto, auto, auto, auto, auto),
      align: (left, center, center, center, right),
      toprule,
      [Rule], [Precision], [95% CI], [Strict], [Hours kept],
      midrule,
      [Baseline (tag stripping)], [0.766], [0.701–0.820], [0.599], [18.06],
      lightrule,
      [Anti-Hindi], [0.879], [0.800–0.929], [0.717], [8.52],
      lightrule,
      [Rescue, tight], [0.943], [0.882–0.974], [0.774], [9.78],
      lightrule,
      [All signals], [0.972], [0.904–0.992], [0.778], [6.63],
      lightrule,
      [*OP2 (frozen)*], [*0.978*], [*0.922–0.994*], [*0.820*], [*7.56*],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[192 resolved pairs of a 196-pair native audit, Wilson CIs. Strict counts mixed-language pairs as wrong. \ Measured on the pairs the rule was chosen on, so 0.978 is optimistic. 40k untranscribed clips left out.]
]
