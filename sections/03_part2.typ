#import "../lib.typ": *
#let slide = slide.with(sec: [Part 2 · My voice, my languages (lead)])

#slide(
  title: [Part 2: the enrollment language leaks into the clone],
  takeaway: [H1 holds. Removing 6 of 192 dimensions drops language from 99.5% to 42.5% (chance 39%) and keeps gender.],
)[
  #grid(
    columns: (1fr, 1.15fr),
    column-gutter: 0.9cm,
    align: (left + horizon, center + horizon),
    card([Why it is hard])[
      - 30 s of enrollment in one language
      - Voice and language share the only audio
      - H1: the speaker vector encodes language
      - H2: projecting it out (INLP) cuts CER
      - H3: with one input, only training helps
    ],
    linechart(
      w: 9cm, h: 5.2cm, labelw: 3.6cm,
      xs: (0, 1, 2, 3), xticks: ([0], [1], [2], [3]),
      ymin: 30, ymax: 100, yticks: (40, 60, 80, 100), yfmt: v => str(v) + "%",
      xtitle: [INLP iterations (2 dimensions each)],
      series: (
        (name: [Gender], ys: (100, 100, 100, 100), dash: "dashed", dy: 0pt),
        (name: [Language], ys: (99.5, 63.5, 53.5, 42.5), dy: 0pt),
      ),
    ),
  )
  #v(0.1cm)
  #cap[Held-out linear probes on maya2-native's ECAPA speaker memory, FLEURS hi, ta, en. k = 3 fixed before synthesis.]
]

#slide(
  title: [H2: projecting language out halves CER],
  takeaway: [INLP with best-of-4 halves CER (0.119 to 0.059) and cuts wrong-language outputs from 38 to 5, for 0.027 similarity.],
)[
  #{
    show table: set text(size: 18pt)
    table(
      columns: (auto, auto, auto, auto),
      align: (left, center, center, center),
      toprule,
      [Speaker memory (maya2-native)], [Similarity ↑], [CER ↓], [Wrong language ↓],
      midrule,
      [Original (baseline)], [0.915], [0.119], [38],
      lightrule,
      [Removed], [0.842], [0.047], [2],
      lightrule,
      [INLP, 3 iterations], [0.882], [0.073], [8],
      lightrule,
      [Original, best of 4 seeds], [0.920], [0.082], [33],
      lightrule,
      [*INLP + best of 4*], [*0.888*], [*0.059*], [*5*],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[240 FLEURS items. Only the speaker memory changes (same prompt, transcript, checkpoint and seed). Every row differs from the baseline at paired p < 0.05.]
]

#slide(
  title: [H3: with one input, accent and voice move together],
  takeaway: [No training-free fix is both native-sounding and voice-keeping, so the fix has to be in the weights.],
)[
  #{
    show table: set text(size: 18pt)
    table(
      columns: (auto, auto, auto, auto),
      align: (left, center, center, center),
      toprule,
      [Stock OmniVoice, prompt], [Similarity ↑], [CER ↓], [p(target) ↑],
      midrule,
      [*Own voice (stock)*], [*0.923*], [0.054], [0.876],
      lightrule,
      [Own voice + OpenVoice], [0.898], [0.115], [0.844],
      lightrule,
      [Native speaker], [0.755], [0.069], [*0.966*],
      lightrule,
      [Native + OpenVoice], [0.801], [0.092], [0.922],
      lightrule,
      [Native + kNN-VC], [0.829], [0.389], [0.605],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[240 FLEURS items, 95% CIs in the report. p(target) is Whisper's probability of the target language, an accent proxy. OmniVoice has no separate speaker vector, so INLP has nothing to act on.]
]

#slide(
  title: [Final voice: a 9-minute fine-tune ties stock OmniVoice],
  takeaway: [A tie within the CI. The gap is Hindi CER, mostly digits, and the Part 3 frontend halves it.],
)[
  #say(size: 19pt)[OmniVoice (0.6B), top 8 of 28 layers, on the 4,338 Part 1 pairs plus 2.83 h of FLEURS replay. 600 steps, 0.15 GPU-hours, last checkpoint.]
  #v(0.2cm)
  #{
    show table: set text(size: 17.5pt)
    set table(inset: (x: 11pt, y: 5.5pt))
    table(
      columns: (auto, auto, auto, auto),
      align: (left, center, center, center),
      toprule,
      [Organisers' test, 75 items], [Ours], [Stock], [Δ or reference],
      midrule,
      [Points of 3.5], [3.446], [3.474], [−0.029 \[−0.067, +0.007\]],
      lightrule,
      [Similarity], [0.970], [0.969], [ref. 0.955, ratio capped],
      lightrule,
      [Hindi CER], [0.188], [0.139], [+0.049 \[+0.005, +0.105\]],
      lightrule,
      [CER on 13 items with digits], [0.472], [0.383], [ref. 0.247],
      midrule,
      [Points, Part 3 frontend in front], [3.462], [3.474], [−0.013 \[−0.054, +0.021\]],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[Locked outputs, Appendix A 95% CIs. The last row is a post-hoc run, not part of the locked outputs. \ On Maithili, CER is on par with stock (0.093 vs 0.095).]
]
