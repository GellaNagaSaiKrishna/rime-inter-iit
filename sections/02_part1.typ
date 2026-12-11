#import "../lib.typ": *
#let slide = slide.with(sec: [Part 1 · Data from almost nothing])

#slide(
  title: [Part 1: grammar markers filter Maithili pairs],
  takeaway: [OP2 raises precision from 0.766 to 0.978, keeping 4,338 clean pairs (7.56 h) for Part 2.],
)[
  #say(size: 18pt)[
    *465 h* Vaani pool (*21 h* transcribed) → baseline has Hindi bleed-through & noise (*0.766* precision). \
    *OP2* checks audio quality, then keeps clips via *Maithili grammar* (_achi_, _chal_, no _tha_) *or* *audio-LID + ASR rescue*.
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
  #cap[192 resolved pairs of a 196-pair native audit, Wilson CIs. Strict counts mixed-language pairs as wrong. \ 40k untranscribed clips excluded to avoid ASR hallucinations; 0.978 is optimistic (measured on selection set).]
]
