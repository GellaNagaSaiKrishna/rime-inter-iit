#import "../lib.typ": *
#let slide = slide.with(sec: [Part 3 · Say it right])

// ---------- Method: training once, then every reply ----------
#slide(
  title: [Part 3: how the frontend works],
  takeaway: [#box[₹4,850 → चार हज़ार आठ सौ पचास रुपये] #h(1.5cm) #box[6:45 → ஆறே முக்கால்]],
)[
  // Row 1 is an empty junction row for the adapter connector. Column 0 holds the lane labels.
  #dg(
    spacing: (0.45cm, 0.3cm),
    fnode-lane((0, 0), [train \ once]),
    fnode((1, 0), [128 templates \ #sub[with fact slots]], w: 3.9cm),
    fnode((2, 0), [code fills slots \ #sub[amounts, dates, IDs]], w: 3.9cm),
    fnode((3, 0), [rules write the \ spoken form], w: 3.9cm),
    fnode((4, 0), [24k pairs \ #sub[raw, spoken]], w: 3.9cm),
    fnode-on((5, 0), [LoRA on \ Qwen2.5-1.5B], w: 3.4cm),
    edge((1, 0), (2, 0), "-|>"),
    edge((2, 0), (3, 0), "-|>"),
    edge((3, 0), (4, 0), "-|>"),
    edge((4, 0), (5, 0), "-|>"),
    edge((5, 0), (5, 1), (2, 1), (2, 2), "-|>"),
    fnode-lane((0, 2), [every \ reply]),
    fnode((1, 2), [raw agent reply \ #sub[digits, ₹, IDs]], w: 3.9cm),
    fnode-on((2, 2), [1.5B model \ rewrites], w: 3.9cm),
    fnode-on((3, 2), [verifier \ #text(fill: luma(215))[3 checks]], w: 3.9cm),
    fnode((4, 2), [frozen Part 2 \ voice], w: 3.9cm),
    fnode((5, 2), [speech], w: 3.4cm),
    edge((1, 2), (2, 2), "-|>"),
    edge((2, 2), (3, 2), "-|>"),
    edge((3, 2), (4, 2), "-|>"),
    edge((4, 2), (5, 2), "-|>"),
    fnode((3, 3), [rules v3 rewrite \ #sub[if a check fails]], w: 3.9cm),
    edge((3, 2), (3, 3), "-|>"),
    edge((3, 3), (4, 3), (4, 2), "-|>"),
  )
  #v(0.15cm)
  #cap[Verifier: no digit or symbol left, every reliable rules fact kept, at least 90% of own words kept. \ Baseline: sarvam-m 24B replaces the model and verifier. Voice, seed, ASR and scorer stay the same.]
]

// ---------- Results ----------
#slide(
  title: [Part 3: a 1.5B frontend trained on spoken forms from code],
  takeaway: [Tamil–English facts heard correctly rise from 0.31 to 0.74, more than 10× faster than the 24B baseline.],
)[
  #grid(
    columns: (1.25fr, 1fr),
    column-gutter: 0.7cm,
    align: (center + horizon, left + horizon),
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
    card([Also])[
      - Tamil replies translated into Hindi: 22 of 50 → 0
      - Same Tamil gain with two other voices
      - Ties the rules alone in audio: the gain is the spoken forms
    ],
  )
  #v(0.1cm)
  #cap[Test: 100 own replies, ASR of the frozen voice. Official: 49 replies by other teams, text-level proxy with their accepted readings.]
]
