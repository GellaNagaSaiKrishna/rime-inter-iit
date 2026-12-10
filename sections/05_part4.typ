#import "../lib.typ": *
#let slide = slide.with(sec: [Part 4 · Judge without a jury])

#slide(
  title: [Part 4: an evaluator fitted on native ratings],
  takeaway: [Ours beats every baseline on dev. On the end-term sets, naturalness does not separate human from TTS (Hindi AUC 0.26).],
)[
  #grid(
    columns: (0.9fr, 1.3fr),
    column-gutter: 0.75cm,
    align: (left + horizon, center + horizon),
    card([Method])[
- *Naturalness:* ridge head on frozen wav2vec2 + UTMOS
- *Minimal pairs:* LM-free MMS CTC on intended text (blocks LM repair)
- *Similarity:* raw ECAPA cosine (cohort norm hurt Hindi)
    ],
    {
      show table: set text(size: 17pt)
      table(
        columns: (auto, auto, auto, auto, auto),
        align: (left, center, center, center, center),
        toprule,
        [Dev, base → ours], table.cell(colspan: 2)[Hindi], table.cell(colspan: 2)[Tamil],
        midrule,
        [Naturalness agreement], [0.087], [*0.391*], [0.495], [*0.757*],
        lightrule,
        [Naturalness ranking], [0.558], [*0.726*], [0.734], [*0.895*],
        lightrule,
        [Minimal-pair word ID], [0.825], [*0.975*], [0.525], [*0.700*],
        lightrule,
        [Similarity real > clone], [0.685], [*0.838*], [0.570], [*0.653*],
        bottomrule,
      )
    },
  )
  #v(0.1cm)
  #cap[Baselines: UTMOS, Whisper and WavLM-SV. Agreement ceilings (listener vs listener): Hindi 0.467, Tamil 0.805. 95% CIs in the report.]
]