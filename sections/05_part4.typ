#import "../lib.typ": *
#let slide = slide.with(sec: [Part 4 · Judge without a jury])

#slide(
  title: [Part 4: one changed block per criterion],
  takeaway: [Ours wins every dev measure. On the end-term sets, both evaluators mostly score Hindi human clips below TTS.],
)[
  #let crit(name, measure) = align(left, {
    text(size: 18pt, weight: "bold", fill: ink, name)
    linebreak()
    text(size: 13pt, fill: mid, measure)
  })
  #let num(hb, ho, tb, to2) = align(left, text(size: 16pt, {
    text(size: 13pt, fill: mid)[hi ] + [#hb → *#ho*]
    linebreak()
    text(size: 13pt, fill: mid)[ta ] + [#tb → *#to2*]
  }))
  #grid(
    columns: (auto, auto, 1fr, auto),
    column-gutter: (0.5cm, 0.3cm, 0.4cm),
    row-gutter: 0cm,
    // Vertical padding inside each cell keeps the boxes clear of the rules.
    inset: (x: 0pt, y: 0.09cm),
    align: (left + horizon, right + horizon, left + horizon, left + horizon),
    [], [], [], text(size: 16pt, weight: "bold", fill: ink)[Dev, base → ours],
    grid.hline(stroke: 1.1pt + luma(30)),
    // Naturalness
    grid.cell(rowspan: 2, crit([Naturalness], [listener agreement])),
    lane-label[base], flow(chip[UTMOS]),
    grid.cell(rowspan: 2, num([0.087], [0.391], [0.495], [0.757])),
    lane-label[ours], flow(chip(on: true)[wav2vec2 layer] + flow-plus + chip[UTMOS], chip(on: true)[ridge, native ratings]),
    grid.hline(stroke: 0.4pt + luma(205)),
    // Pronunciation
    grid.cell(rowspan: 2, crit([Pronunciation], [error detection])),
    lane-label[base], flow(chip[Whisper, with LM], plain[CER], chip[1 + 4(1 − CER)]),
    grid.cell(rowspan: 2, num([0.925], [0.975], [0.550], [0.700])),
    lane-label[ours], flow(chip(on: true)[MMS CTC, no LM], chip(on: true)[mean log P(intended text)]),
    grid.hline(stroke: 0.4pt + luma(205)),
    // Minimal pairs
    grid.cell(rowspan: 2, crit([Minimal pairs], [word identification])),
    lane-label[base], flow(chip[Whisper, with LM], plain[transcript], chip[nearest word]),
    grid.cell(rowspan: 2, num([0.825], [0.975], [0.525], [0.700])),
    lane-label[ours], flow(chip(on: true)[MMS CTC, no LM], chip(on: true)[likelier of the two texts]),
    grid.hline(stroke: 0.4pt + luma(205)),
    // Similarity
    grid.cell(rowspan: 2, crit([Similarity], [real recording > clone])),
    lane-label[base], flow(chip[WavLM-SV], plain[cosine to reference]),
    grid.cell(rowspan: 2, num([0.685], [0.838], [0.570], [0.653])),
    lane-label[ours], flow(chip(on: true)[ECAPA-TDNN], plain[cosine to reference]),
    grid.hline(stroke: 1.1pt + luma(30)),
  )
  #v(0.05cm)
  #cap[Dark blocks are what we changed. Pronunciation has no listener ratings, so error detection stands in.]
]
