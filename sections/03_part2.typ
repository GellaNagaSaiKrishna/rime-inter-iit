// Part 2 (lead part): problem, H1, H2, H3, final voice.
// Every number is from the final report, Section 3 (Tables p2, p2vc, p2test) and Appendix B.
#import "../lib.typ": *
#let slide = slide.with(sec: [Part 2 · My voice, my languages (lead)])

// Scatter plot on fixed axes. points: (x, y, label, dx, dy, strong).
// refs: dashed reference lines, ("x" or "y", value, label).
#let scatter(
  w: 10cm, h: 6cm,
  xmin: 0, xmax: 1, ymin: 0, ymax: 1,
  xticks: (), yticks: (), xfmt: str, yfmt: str,
  xtitle: none, ytitle: none,
  points: (), refs: (), corner: none,
  size: 14pt,
) = {
  let lm = 1.9cm
  let px(x) = w * (x - xmin) / (xmax - xmin)
  let py(y) = h - h * (y - ymin) / (ymax - ymin)
  let at(x, y, body) = place(top + left, dx: lm + x, dy: y, body)
  box(width: lm + w + 0.4cm, height: h + 1.5cm, {
    set text(size: size, number-width: "tabular", fill: mid)
    // grid and tick labels
    for t in yticks {
      at(0pt, py(t), line(length: w, stroke: 0.4pt + faint))
      place(top + left, dx: 0.55cm, dy: py(t) - 0.5em, box(width: lm - 0.75cm, align(right, yfmt(t))))
    }
    for t in xticks {
      at(px(t) - 1cm, h + 0.2cm, box(width: 2cm, align(center, xfmt(t))))
    }
    at(0pt, 0pt, rect(width: w, height: h, stroke: 0.6pt + luma(120)))
    if xtitle != none { at(0pt, h + 0.85cm, box(width: w, align(center, text(fill: body-ink, xtitle)))) }
    if ytitle != none {
      place(top + left, dx: 0pt, dy: 0pt, box(height: h, width: 0.5cm, align(center + horizon,
        rotate(-90deg, reflow: true, text(fill: body-ink, ytitle)))))
    }
    // corner note, e.g. "better" marker
    if corner != none { at(corner.at(0), corner.at(1), corner.at(2)) }
    // reference lines
    for r in refs {
      if r.at(0) == "x" {
        at(px(r.at(1)), 0pt, line(angle: 90deg, length: h, stroke: (paint: luma(110), thickness: 0.9pt, dash: "dashed")))
      } else {
        at(0pt, py(r.at(1)), line(length: w, stroke: (paint: luma(110), thickness: 0.9pt, dash: "dashed")))
      }
    }
    // points and labels
    for p in points {
      let strong = p.at(5, default: false)
      let r = if strong { 6pt } else { 4.5pt }
      at(px(p.at(0)) - r, py(p.at(1)) - r, circle(radius: r, fill: if strong { ink } else { luma(120) }, stroke: 1pt + white))
      at(px(p.at(0)) + p.at(3), py(p.at(1)) + p.at(4),
        text(size: size, fill: if strong { ink } else { body-ink }, weight: if strong { "bold" } else { "regular" }, p.at(2)))
    }
  })
}

// ---------- 1. The problem ----------

#slide(
  title: [Part 2: the clone keeps the enrollment language],
  takeaway: [In the maya2-native baseline, 38 of 240 outputs come out in the wrong language, 29 of them from English-enrolled speakers.],
)[
  // Columns 2 and 4 are empty junctions, so connectors bend in the gaps, never inside a box.
  #dg(
    spacing: (0.55cm, 0.25cm),
    fnode((0, 1), [enrollment \ #sub[≤ 30 s, one language]], w: 4.4cm),
    fnode((1, 1), [5–10 s window \ #sub[cut at pauses]], w: 3.6cm),
    fnode((3, 0), [speaker vector \ #sub[ECAPA, in some cloners]], w: 5.2cm),
    fnode((3, 1), [audio prompt \ #sub[#sym.plus its Whisper transcript]], w: 5.2cm),
    fnode((3, 2), [text to speak \ #sub[in the target language]], w: 5.2cm),
    fnode-on((5, 1), [cloner], w: 2.4cm),
    fnode((6, 1), [speech in hi, ta, \ en or Maithili], w: 3.8cm),
    edge((0, 1), (1, 1), "-|>"),
    edge((1, 1), (2, 1), (2, 0), (3, 0), "-|>"),
    edge((1, 1), (3, 1), "-|>"),
    edge((3, 0), (4, 0), (4, 1), (5, 1), "-|>"),
    edge((3, 1), (5, 1), "-|>"),
    edge((3, 2), (4, 2), (4, 1), (5, 1), "-|>"),
    edge((5, 1), (6, 1), "-|>"),
  )
  #v(0.15cm)
  #rowlist(
    widths: (0.25fr, 2.2fr),
    size: 17pt,
    y: 5pt,
    ([H1], [The speaker vector encodes the enrollment language]),
    ([H2], [Removing it cuts CER at a small identity cost]),
    ([H3], [With one input, only training can fix the accent]),
  )
]

// ---------- 2. H1 ----------

#slide(
  title: [H1: the speaker vector carries the language],
  takeaway: [Removing 6 of 192 dimensions: language 99.5% → 42.5% (chance 39%), gender stays 100%.],
)[
  #dg(
    spacing: (0.7cm, 0.5cm),
    fnode((0, 0), [speaker vector \ #sub[ECAPA, 192 dims]], w: 4cm),
    edge("-|>"),
    fnode-on((1, 0), [linear probe finds \ language directions], w: 4.6cm),
    edge("-|>"),
    fnode-on((2, 0), [project them out \ #text(fill: luma(215))[2 dims per round]], w: 4.4cm),
    edge("-|>"),
    fnode((3, 0), [renormalise, \ same prompt and seed], w: 4.6cm),
  )
  #v(0.15cm)
  #linechart(
    w: 9.5cm, h: 3.3cm, labelw: 3.4cm,
    xs: (0, 1, 2, 3), xticks: ([0], [2], [4], [6]),
    ymin: 30, ymax: 100, yticks: (40, 60, 80, 100), yfmt: v => str(v) + "%",
    xtitle: [Dimensions removed (of 192)],
    series: (
      (name: [Gender], ys: (100, 100, 100, 100), dash: "dashed", dy: 0pt),
      (name: [Language], ys: (99.5, 63.5, 53.5, 42.5), dy: 0pt),
    ),
  )
  #cap[Held-out probes on maya2-native, FLEURS hi, ta, en. 3 rounds, fixed before any synthesis.]
]

// ---------- 3. H2 ----------

#slide(
  title: [H2: removing the language halves CER],
  takeaway: [INLP + best-of-4 halves CER (0.119 → 0.059) and cuts wrong-language outputs from 38 to 5, for 0.027 similarity.],
)[
  #grid(
    columns: (auto, 1fr),
    column-gutter: 0.8cm,
    align: (center + horizon, left + horizon),
    scatter(
      w: 10.5cm, h: 6cm,
      xmin: 0.83, xmax: 0.93, ymin: 0.04, ymax: 0.13,
      xticks: (0.84, 0.88, 0.92), yticks: (0.05, 0.08, 0.11),
      xfmt: v => str(v), yfmt: v => str(v),
      xtitle: [Similarity (higher is better)], ytitle: [CER],
      corner: (8.7cm, 5.35cm, text(size: 13pt, fill: mid)[better ↘]),
      points: (
        (0.915, 0.119, [Baseline], -2.4cm, -0.25cm, false),
        (0.842, 0.047, [No speaker memory], 0.25cm, -0.25cm, false),
        (0.882, 0.073, [INLP], -1.4cm, -0.3cm, false),
        (0.920, 0.082, [Best of 4], -2.55cm, -0.25cm, false),
        (0.888, 0.059, [INLP + best of 4], 0.3cm, -0.05cm, true),
      ),
    ),
    card([Only the speaker memory changes])[
      - Same prompt, transcript, checkpoint and seed
      - Dropping the memory costs 0.073 similarity
      - INLP alone gets 64% of that CER gain at 45% of its identity cost
      - Every system differs from the baseline at paired p < 0.05
    ],
  )
]

// ---------- 4. H3 ----------

#slide(
  title: [H3: on the eligible base, voice and accent move together],
  takeaway: [No arm is both more native and voice-keeping.],
)[
  // The training-free fix: native accent from TTS, then voice-to-voice conversion back to the speaker. Dark: added to stock.
  #dg(
    spacing: (0.6cm, 0.35cm),
    fnode-on((0, 0), [native prompt \ #text(fill: luma(215))[target language]], w: 3.9cm),
    edge("-|>"),
    fnode((1, 0), [OmniVoice TTS \ #sub[stock]], w: 4cm),
    edge("-|>"),
    fnode((2, 0), [native accent \ #sub[wrong voice]], w: 3.6cm),
    edge("-|>"),
    fnode-on((3, 0), [voice to voice \ #text(fill: luma(215))[OpenVoice or kNN-VC]], w: 5.6cm),
    edge("-|>"),
    fnode((4, 0), [enrollment's voice \ #sub[CER and accent suffer]], w: 4.6cm),
  )
  #v(0.1cm)
  #grid(
    columns: (auto, 1fr),
    column-gutter: 0.8cm,
    align: (center + horizon, left + horizon),
    scatter(
      w: 12.5cm, h: 4.9cm,
      xmin: 0.72, xmax: 0.95, ymin: 0.55, ymax: 1.0,
      xticks: (0.75, 0.85, 0.95), yticks: (0.6, 0.8, 1.0),
      xfmt: v => str(v), yfmt: v => str(v),
      xtitle: [Similarity (higher is better)], ytitle: [p(target)],
      refs: (("x", 0.923, none), ("y", 0.876, none)),
      corner: (11.11cm, 0.08cm, box(width: 1.33cm, height: 1.21cm, fill: wash, align(center + horizon, text(size: 12pt, fill: mid)[none]))),
      points: (
        (0.923, 0.876, [Stock], 0.15cm, 0.2cm, true),
        (0.898, 0.844, [Stock + OpenVoice], -3.6cm, 0.1cm, false),
        (0.755, 0.966, [Native or closest native], 0.45cm, -0.2cm, false),
        (0.742, 0.961, [], 0cm, 0cm, false),
        (0.801, 0.922, [Native + OpenVoice], 0.3cm, -0.1cm, false),
        (0.829, 0.605, [Native + kNN-VC], -1.2cm, 0.2cm, false),
      ),
    ),
    card([OmniVoice has one input])[
      - No speaker vector, so INLP has nothing to act on
      - Voice conversion alone doubles CER (stock + OpenVoice)
    ],
  )
  #cap[240 FLEURS items. Dark: added to stock. Dashed: stock. p(target): Whisper's language confidence.]
]

// ---------- 5. Final voice ----------

#slide(
  title: [Final voice: adds Maithili, ties stock OmniVoice],
  takeaway: [A tie within the CI that adds Maithili. The accent did not improve: no training clip pairs an accented voice with native speech.],
)[
  #grid(
    columns: (1fr, 1.05fr),
    column-gutter: 0.8cm,
    align: (left + horizon, center + horizon),
    card([Recipe])[
      - OmniVoice (0.6B), the best eligible cloner
      - 4,338 Part 1 Maithili pairs + 2.83 h FLEURS replay
      - No forgetting on dev: 3.433 vs 3.436
      - Last checkpoint, not tuned on test
    ],
    {
      show table: set text(size: 17pt)
      set table(inset: (x: 10pt, y: 5pt))
      table(
        columns: (auto, auto, auto),
        align: (left, center, center),
        toprule,
        [Test set, 75 items], [Ours], [Stock],
        midrule,
        [Similarity points (capped)], [2.000], [2.000],
        lightrule,
        [CER points], [1.446], [*1.474*],
        lightrule,
        [*Points of 3.5*], [3.446], [*3.474*],
        midrule,
        [CER, 62 plain items], [0.066], [0.064],
        lightrule,
        [CER, 13 items with digits], [0.472], [0.383],
        lightrule,
        [p(target)], [0.906], [0.912],
        midrule,
        [Maithili CER, 80 sentences], [0.093], [0.095],
        bottomrule,
      )
    },
  )
  #cap[Δ points −0.029 [−0.067, +0.007]. Both clones score above the reference recordings in similarity (0.970, 0.969 vs 0.955). With the Part 3 frontend in front (post-hoc): 3.462.]
]
