#import "lib.typ": *
#show: deck

// Title
#page(margin: (x: 0.95cm, y: 0.8cm), header: none, footer: none, {
  marker
  place(top + left, corner-text[Rime · Track 1])
  place(top + right, corner-text[Team 3089])
  place(bottom + left, corner-text[Inter IIT Tech Meet 15.0 · End-term])
  place(bottom + right, context corner-text(counter(page).display("1")))
  align(center + horizon, block(width: 84%, {
    set par(leading: 0.42em)
    text(size: 44pt, weight: "bold", fill: ink)[One Voice, Four Indian Languages]
    v(0.3cm)
    text(size: 25pt, weight: "bold", fill: luma(60))[Clean data, cross-lingual cloning, spoken forms, \ and an evaluator without a jury]
    v(1.1cm)
    text(size: 20pt, fill: luma(80))[Team 3089]
  }))
})

#include "sections/01_overview.typ"
#include "sections/02_part1.typ"
#include "sections/03_part2.typ"
#include "sections/04_part3.typ"
#include "sections/05_part4.typ"
#include "sections/06_close.typ"
#include "sections/07_appendix.typ"
