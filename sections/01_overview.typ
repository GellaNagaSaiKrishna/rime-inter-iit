#import "../lib.typ": *
#let slide = slide.with(sec: [Overview])

#slide(
  title: [One pipeline, one frozen voice],
  takeaway: [Part 1 data trains the Part 2 voice, the voice reads the Part 3 replies, and Part 4 scores the audio.],
)[
  #let part(n, name, what, before, after, measure) = stepcard(n, name, width: 6.6cm, height: 5.2cm, size: 16pt, {
    what
    v(0.35cm)
    text(size: 24pt, weight: "bold", fill: ink)[#before → #after]
    linebreak()
    text(size: 14pt, fill: mid, measure)
  })
  #v(0.9cm)
  #grid(
    columns: 4,
    column-gutter: 0.5cm,
    part(1, [Data], [Filter crowd-sourced Maithili pairs], [0.766], [0.978], [pair precision, our audit]),
    part(2, [Voice (lead)], [Clone a voice into hi, ta, en and Maithili], [3.474], [3.446], [official points of 3.5, stock vs ours, a tie]),
    part(3, [Frontend], [Read amounts, dates, IDs and names right], [0.31], [0.74], [Tamil–English facts heard correctly]),
    part(4, [Evaluator], [Score TTS like native listeners], [0.087], [0.391], [Hindi naturalness agreement]),
  )
]
