#import "../lib.typ": *
#let slide = slide.with(sec: [Appendix])

#section-slide([Appendix])[Backup slides for questions]

#slide(title: [A1 · Part 1: errors and the unused pool])[
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 0.9cm,
    card([Errors in 196 audited baseline pairs])[
      - 38 not Maithili, mostly Hindi and Bhojpuri
      - 32 mixed language, allowed by the rule
      - 5 audio defects
      - 2 transcript mismatches
      - Strict precision, mixed counted wrong: 0.599 → 0.820
    ],
    card([Untranscribed pool, left out])[
      - 40,000 clips → 4,008 (7.39 h) after acoustic gate, LID and two-ASR agreement
      - Transcripts are unchecked ASR output
      - 4,338 human-transcribed pairs are already enough
      - Keeps the voice-gain test about the filter only
    ],
  )
]

#slide(title: [A2 · Part 2: choosing the base cloner])[
  #{
    show table: set text(size: 18pt)
    table(
      columns: (auto, auto, auto, auto),
      align: (left, center, center, left),
      toprule,
      [Cloner on FLEURS (300 items)], [Points of 3.5], [Size], [Eligible],
      midrule,
      [*OmniVoice*], [*3.263*], [0.6B], [Yes, the final base],
      lightrule,
      [Our Phase 1 (maya2-native + INLP)], [3.187], [about 2.5B], [No],
      lightrule,
      [maya2-native], [3.152], [about 2.5B], [No, released after the PS],
      lightrule,
      [svara-beta], [2.866], [3.3B base], [Yes],
      lightrule,
      [dhee-indic-f5, cleaned prompts], [2.825], [], [Yes],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[Points estimate 2 × similarity + 1.5 × (1 − CER). OmniVoice is the smallest and the best eligible cloner, so it alone forms the quality-size frontier.]
]

#slide(title: [A3 · Part 2: test results per language])[
  #{
    show table: set text(size: 18pt)
    table(
      columns: (auto, auto, auto, auto),
      align: (left, center, center, center),
      toprule,
      [Ours / stock], [Hindi], [Tamil], [English],
      midrule,
      [Similarity], [0.971 / 0.970], [0.969 / 0.970], [0.970 / 0.967],
      lightrule,
      [CER], [0.188 / 0.139], [0.156 / 0.165], [0.064 / 0.053],
      lightrule,
      [p(target)], [0.950 / 0.957], [0.869 / 0.846], [0.900 / 0.932],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[25 items per language. Only the Hindi CER difference has a CI that excludes 0. Each system has 2 wrong-language outputs of 75. Plain-text CER 0.066 vs 0.064.]
]

#slide(title: [A4 · Part 2: why the final voice only ties])[
  #rowlist(
    widths: (0.7fr, 1.6fr),
    size: 17pt,
    y: 9pt,
    ([Lead method absent], [INLP needs a separate speaker vector, and the eligible base has none]),
    ([Similarity at ceiling], [Stock already scores 0.969, above the reference recordings (0.955)]),
    ([CER from digits], [13 digit items are 17% of the test but 60% of our summed CER]),
    ([Data lacks the target], [Every training clip has prompt and text in the same language]),
    ([Small adaptation], [73% of the 10.4 h is Maithili, and the lower 20 layers stay frozen]),
    ([Small test], [The CER difference CI is 0.046 wide with 75 items]),
    ([Maithili unscorable], [No language ID separates Maithili from Hindi (P(mai) ≈ 0.001)]),
  )
]

#slide(title: [A5 · Part 3: ablations and errors])[
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 0.9cm,
    align: (center + horizon, left + horizon),
    {
      show table: set text(size: 17pt)
      table(
        columns: (auto, auto, auto),
        align: (left, center, center),
        toprule,
        [Frontend (test)], [hi–en], [ta–en],
        midrule,
        [Rules v1, English numbers], [0.88], [0.19],
        lightrule,
        [Rules v2, Tamil numbers], [0.88], [0.63],
        lightrule,
        [Rules v3, Tamil digits in IDs], [0.88], [0.71],
        lightrule,
        [*Model + verifier*], [*0.91*], [*0.75*],
        bottomrule,
      )
    },
    card([Errors])[
      - Baseline translated 22 of 50 Tamil–English replies into Hindi
      - Baseline changed numbers (6:45 → 6:35)
      - Ours: 21–30% of replies fall back to rules and inherit their gaps
      - Voice and ASR lose 0.10–0.20 between text and audio
    ],
  )
  #v(0.1cm)
  #cap[maya2-native voice. The verifier raises exact match on unseen templates from 0.968 to 0.978 (rules alone 0.463).]
]

#slide(title: [A6 · Part 3: official replies and the disclosed fix])[
  #{
    show table: set text(size: 18pt)
    table(
      columns: (auto, auto, auto, auto, auto),
      align: (left, center, center, center, center),
      toprule,
      [Lenient (strict)], [Replies], [Ours], [Baseline], [Δ, 95% CI],
      midrule,
      [hi–en], [25], [0.62 (0.42)], [0.43 (0.22)], [+0.18 \[0.07, 0.31\]],
      lightrule,
      [ta–en], [24], [0.51 (0.49)], [0.15 (0.11)], [+0.36 \[0.25, 0.49\]],
      lightrule,
      [All], [49], [0.57 (0.46)], [0.29 (0.16)], [+0.27 \[0.19, 0.36\]],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[Text-level proxy with other teams' accepted readings, seed 20261203, not the official measure. The frozen rules crashed on one reply with an invalid day/month span. A 24-line wrapper leaves it unread, and the other 49 replies are identical to the frozen verifier.]
]

#slide(
  title: [A7 · Part 3: every fact spelled out before the voice reads it],
  takeaway: [The voice is frozen, so every fact is spelled out in the text before it reads it.],
)[
  #grid(
    columns: (1.75fr, 1fr),
    column-gutter: 0.6cm,
    align: (center + horizon, left + horizon),
    {
      show table: set text(size: 15pt)
      set table(inset: (x: 6pt, y: 6pt))
      table(
        columns: (auto, auto, auto),
        align: (left, left, left),
        toprule,
        [Fact], [Raw], [What the voice gets],
        midrule,
        [Amount, hi], [₹4,850], [चार हज़ार आठ सौ पचास रुपये],
        lightrule,
        [Amount, ta], [₹4,850], [நான்காயிரத்து எண்ணூற்று ஐம்பது ரூபாய்],
        lightrule,
        [Time, hi], [6:45], [पौने सात],
        lightrule,
        [Time, ta], [6:45], [ஆறே முக்கால்],
        lightrule,
        [ID, ta], [TKT4829], [T K T நான்கு எட்டு இரண்டு ஒன்பது],
        lightrule,
        [UPI], [priya\@okicici], [priya at the rate O K I C I C I],
        bottomrule,
      )
    },
    card([Rules for a speakable reply])[
      - Numbers in the reply's own language: Tamil words for Tamil (rules 0.19 → 0.63, A5)
      - Times as people say them
      - IDs and e-mails letter by letter, so no ID is read as a word
      - No digit or symbol left, and at least 90% of other words kept, so nothing is translated
    ],
  )
]

#slide(
  title: [A8 · Part 4 naturalness: baseline vs ours],
  takeaway: [Agreement: Hindi 0.087 → 0.391, Tamil 0.495 → 0.757 (ceilings 0.467, 0.805).],
)[
  #dg(
    spacing: (0.55cm, 0.75cm),
    fnode-lane((0, 0), [base]),
    fnode((1, 0), [clip], w: 2.2cm),
    edge("-|>"),
    fnode((2, 0), [UTMOS \ #sub[trained on non-Indian ratings]], w: 5.4cm),
    edge("-|>"),
    fnode((5, 0), [score 1–5], w: 3.4cm),
    fnode-lane((0, 1), [ours]),
    fnode((1, 1), [clip], w: 2.2cm),
    edge("-|>"),
    fnode-on((2, 1), [frozen wav2vec2-base \ layer 3 (hi), 5 (ta), \ mean over time: 768], w: 5.4cm),
    edge("-|>"),
    fnode((3, 1), [#sym.plus UTMOS \ 769 features], w: 3.2cm),
    edge("-|>"),
    fnode-on((4, 1), [ridge, α = 100 \ fit on native \ MUSHRA ratings], w: 4.2cm),
    edge("-|>"),
    fnode((5, 1), [score 0–100], w: 3.4cm),
  )
  #v(0.2cm)
  #rowlist(
    widths: (0.38fr, 2.2fr),
    size: 16pt,
    y: 6pt,
    ([Data], [MANGO, 100 sentences × 5 versions, split 70/15/15 by sentence]),
    ([Choice], [Grouped 5-fold CV over the 70 training sentences picks the layer (13 options) and α (5 options)]),
    ([Noise], [2 noisy copies per clip, 5–30 dB SNR. Noisy-clip agreement 0.05 → 0.37 (hi)]),
  )
]

#slide(
  title: [A9 · Part 4 pronunciation: baseline vs ours],
  takeaway: [Error detection: Hindi 0.925 → 0.975, Tamil 0.550 → 0.700.],
)[
  #dg(
    spacing: (0.55cm, 0.75cm),
    fnode-lane((0, 0), [base]),
    fnode((1, 0), [clip], w: 3.4cm),
    edge("-|>"),
    fnode((2, 0), [Whisper-large-v3 \ #sub[language model inside]], w: 4.6cm),
    edge("-|>"),
    fnode((3, 0), [CER of transcript \ vs intended text], w: 4.4cm),
    edge("-|>"),
    fnode((4, 0), [1 + 4(1 − CER)], w: 3.6cm),
    fnode-lane((0, 1), [ours]),
    fnode((1, 1), [clip + \ intended text], w: 3.4cm),
    edge("-|>"),
    fnode-on((2, 1), [MMS-1B-all CTC \ no LM], w: 4.6cm),
    edge("-|>"),
    fnode-on((3, 1), [mean log P \ per character], w: 4.4cm),
    edge("-|>"),
    fnode((4, 1), [score], w: 3.6cm),
  )
  #v(0.2cm)
  #rowlist(
    widths: (0.38fr, 2.2fr),
    size: 16pt,
    y: 6pt,
    ([Why], [Whisper CER scores a clip with one injected error above its clean version for 31% (hi) and 40% (ta) of sentences]),
    ([Measure], [No listener ratings in dev. Error detection: share of minimal-pair clips scored higher for the text spoken than for its partner]),
    ([Limit], [End-term, human vs TTS AUC is 0.44 (hi) and 0.50 (ta) for ours: it barely separates them]),
  )
]

#slide(
  title: [A10 · Part 4 minimal pairs: baseline vs ours],
  takeaway: [Word ID: Hindi 0.825 → 0.975, Tamil 0.525 → 0.700. MMS as a transcriber gets 0.875 and 0.45, so the gain is from scoring the intended text.],
)[
  #dg(
    spacing: (0.55cm, 0.75cm),
    fnode-lane((0, 0), [base]),
    fnode((1, 0), [clip], w: 3.4cm),
    edge("-|>"),
    fnode((2, 0), [Whisper-large-v3 \ #sub[language model inside]], w: 4.6cm),
    edge("-|>"),
    fnode((3, 0), [transcript \ #sub[LM can repair a near miss]], w: 4.4cm),
    edge("-|>"),
    fnode((4, 0), [nearest of the \ two words], w: 3.6cm),
    fnode-lane((0, 1), [ours]),
    fnode((1, 1), [clip + \ intended text], w: 3.4cm),
    edge("-|>"),
    fnode-on((2, 1), [MMS-1B-all CTC \ no LM], w: 4.6cm),
    edge("-|>"),
    fnode-on((3, 1), [log P(text | पल) \ log P(text | फल)], w: 4.4cm),
    edge("-|>"),
    fnode((4, 1), [likelier word], w: 3.6cm),
  )
  #v(0.2cm)
  #rowlist(
    widths: (0.38fr, 2.2fr),
    size: 16pt,
    y: 6pt,
    ([Example], [पल / फल (pal / phal, "moment" / "fruit"): only the aspiration differs]),
    ([Unclear], [Base answers unclear for 13% (hi) and 20% (ta) of items. Ours never does]),
    ([Errors], [Hindi aspiration 6 → 10 of 10, Tamil ழ 3 → 7 of 10. Tamil ர/ற stay at chance for both]),
  )
]

#slide(
  title: [A11 · Part 4 speaker similarity: baseline vs ours],
  takeaway: [Real > clone: Hindi 0.685 → 0.838, Tamil 0.570 → 0.653.],
)[
  #dg(
    spacing: (0.55cm, 0.75cm),
    fnode-lane((0, 0), [base]),
    fnode((1, 0), [clip + \ reference], w: 3.2cm),
    edge("-|>"),
    fnode((2, 0), [WavLM-SV \ embeddings], w: 4.6cm),
    edge("-|>"),
    fnode((3, 0), [cosine], w: 3cm),
    fnode-lane((0, 1), [ours]),
    fnode((1, 1), [clip + \ reference], w: 3.2cm),
    edge("-|>"),
    fnode-on((2, 1), [ECAPA-TDNN \ embeddings], w: 4.6cm),
    edge("-|>"),
    fnode((3, 1), [cosine], w: 3cm),
  )
  #v(0.2cm)
  #rowlist(
    widths: (0.38fr, 2.2fr),
    size: 16pt,
    y: 6pt,
    ([Test], [MANGO's two speakers per language, as real recordings and same-speaker clones. Share of same-sentence pairs where the real one scores higher]),
    ([Hypothesis], [ECAPA's scores spread more than WavLM-SV's, so real and clone separate more often]),
    ([Tried], [Averaging both: 0.840 / 0.633. Cohort normalisation helped Tamil but hurt Hindi]),
  )
]

#slide(title: [A12 · Part 4: end-term label-free checks])[
  #{
    show table: set text(size: 17pt)
    table(
      columns: (auto, auto, auto, auto, auto),
      align: (left, center, center, center, center),
      toprule,
      [Base / ours], table.cell(colspan: 2)[Hindi], table.cell(colspan: 2)[Tamil],
      midrule,
      [Naturalness AUC], [0.237], [0.261], [0.310], [0.506],
      lightrule,
      [Pronunciation AUC], [0.475], [0.441], [0.469], [0.503],
      lightrule,
      [Similarity AUC], [0.525], [0.555], [0.556], [0.560],
      lightrule,
      [Minimal pairs, target], [0.716], [*0.748*], [0.586], [*0.669*],
      lightrule,
      [Minimal pairs, unclear], [0.065], [*0*], [0.107], [*0*],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[3,720 clips of other teams' sets, 897 marked human. AUC: chance that a human clip scores above a TTS clip. Official Part 4 results come from the organisers.]
]

#slide(title: [A13 · Part 4: errors and negative results])[
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 0.9cm,
    card([Errors])[
      - Ranking errors fall for real vs TTS (20 → 0 of 60) but not TTS vs TTS (16 → 15 of 45)
      - The head mostly learns human vs synthetic
      - Tamil ர/ற stay at chance for both methods
      - CTC fixes Hindi aspiration (6 → 10 of 10) and Tamil ழ (3 → 7 of 10)
    ],
    card([Tried, not frozen])[
      - MMS as a transcriber: 0.875 / 0.45 word ID
      - IndicConformer CTC: 0.85 / 0.60
      - ECAPA + WavLM-SV average: 0.840 / 0.633 real > clone
      - Noise augmentation kept: noisy-clip agreement 0.05 → 0.37 (Hindi)
    ],
  )
]

#slide(title: [A14 · Compute and data])[
  #{
    show table: set text(size: 17pt)
    table(
      columns: (auto, auto, 1fr),
      align: (left, center, left),
      toprule,
      [Part], [GPU-hours], [Where it went],
      midrule,
      [1 Data], [5.25], [4.0 on a T4 for diagnostics, LID and ASR, 1.25 on an RTX 5090],
      lightrule,
      [2 Voice], [about 4.1], [2.8 baselines and tests, 0.8 fine-tunes, 0.5 Phase 1 and INLP],
      lightrule,
      [3 Frontend], [about 28], [1.67 training, the rest the 24B baseline runs, synthesis and ASR],
      lightrule,
      [4 Evaluator], [about 2.5], [1.1 end-term run on 7.64 h of audio, 1.5 development],
      bottomrule,
    )
  }
  #v(0.1cm)
  #cap[One RTX 5090 (32 GB) and Kaggle T4s. Training audio: 7.56 h Maithili for our voice, 2.83 h FLEURS replay, 2.5 h MANGO for the Part 4 heads.]
]
