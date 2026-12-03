# Research papers for Part 2 and how we can use them

These are ten papers behind our Part 2 plan. Each PDF in this folder is the open-access arXiv version. For each
paper, the first section explains what the paper does and the second says what we can do with it in our project.

Our current state, as context for every "what we can do" section:

- **Model:** maya2-native (`maya-research/maya2-native`), a codec language model. It clones a voice with two conditioning
  paths: an in-context audio prompt and an ECAPA speaker embedding.
- **Baseline:** already at the real-recording ceiling on our 3 speakers.
- **Main finding:** the speaker embedding carries identity, but it also costs Hindi intelligibility. Removing it
  lowers Hindi CER from 0.038 to 0.026 and drops similarity by 0.011.
- **Lead idea:** a language-neutral speaker embedding.
- **Data:** recorded data only, public datasets allowed. For Maithili, Vaani is the only allowed source of speech.

| # | Paper | Venue | File | Role for us |
|---|---|---|---|---|
| 1 | Learning to Speak Fluently in a Foreign Language | Interspeech 2019 | `01_Zhang2019_...pdf` | adversarial speaker-language disentanglement |
| 2 | VALL-E X | arXiv 2023 | `02_VALL-E_X_...pdf` | the closest architecture to maya2-native; language-ID accent control |
| 3 | YourTTS | ICML 2022 | `03_YourTTS_...pdf` | speaker-embedding zero-shot; fine-tuning with under 1 min of speech |
| 4 | XTTS | Interspeech 2024 | `04_XTTS_...pdf` | a multilingual zero-shot design and alternative baseline |
| 5 | F5-TTS | arXiv 2024 | `05_F5-TTS_...pdf` | a non-autoregressive alternative (the base of IndicF5) |
| 6 | kNN-VC | Interspeech 2023 | `06_kNN-VC_...pdf` | Post-processing route: voice conversion |
| 7 | ECAPA-TDNN | Interspeech 2020 | `07_ECAPA-TDNN_...pdf` | the speaker encoder maya2-native conditions on |
| 8 | INLP (Null It Out) | ACL 2020 | `08_INLP_...pdf` | the tool for removing language from the speaker embedding |
| 9 | LoRA | ICLR 2022 | `09_LoRA_...pdf` | cheap, frozen adaptation (Maithili, conditioning adapter) |
| 10 | IndicVoices-R | NeurIPS 2024 (Datasets) | `10_IndicVoices-R_...pdf` | public Indian multi-speaker data for training and dev |

---

## 1. Learning to Speak Fluently in a Foreign Language (Zhang et al., Google, Interspeech 2019)

### What it does
This paper builds one Tacotron-based TTS model that speaks several languages and can move a voice from one language
to another. For example, it makes an English speaker speak fluent Spanish or Mandarin without any bilingual or
parallel training data. The core difficulty is that in the training data each speaker records only one language, so
speaker identity and language are perfectly correlated. A naive model learns "this voice means this language", and
when asked to speak a new language in that voice it either keeps the old accent or loses the voice.

The paper fixes this in two ways. First, it uses a phonemic input (shared phoneme symbols across languages) so that
model capacity is shared between languages instead of being split by script. Second, and most important for us, it
adds a domain-adversarial loss. A speaker classifier is attached to the text encoder's output through a gradient
reversal layer. The classifier tries to predict the speaker from the text encoding, and the reversed gradient pushes
the encoder to remove speaker information from it. Speaker identity then enters only through a separate speaker
embedding, and language through a separate language embedding, so the two can be recombined freely at inference.

The authors also scale up to several speakers per language and add a residual autoencoder input that stabilises
attention during training. They report that the model synthesises intelligible speech for all training speakers in
all training languages, in either a native or a foreign accent, chosen by the language embedding.

### What we can do in our project
This is the clearest prior example of the Architecture route in the problem statement: separate "who is speaking"
from "which language's sounds". Our ablation showed the same entanglement inside maya2-native. The ECAPA speaker memory
carries identity but also something that hurts Hindi pronunciation, because removing it lowered Hindi CER from 0.038
to 0.026.

We can borrow the adversarial idea directly, in a cheap form that fits our compute and data:

1. Freeze maya2-native and insert a small trainable adapter between the ECAPA embedding and the speaker-memory input.
2. Train the adapter with two losses:
   - a speaker loss that keeps the adapted embedding close to the original for the same speaker;
   - an adversarial language classifier, through gradient reversal, that tries to predict the language of the clip
     from the adapted embedding.
3. Train on multilingual public recordings (IndicVoices-R, paper 10, plus Svarah for Indian English), which have
   many speakers per language.

This is a learned alternative to INLP (paper 8). INLP is linear and closed-form; the adversarial adapter can remove
non-linear language cues.

The experiment is a direct comparison: baseline, INLP-projected embedding, and adversarial adapter. Each is scored on
the same items with WavLM-SV and Whisper CER and placed on a similarity-versus-CER Pareto curve. The hypothesis is
that removing language information from the speaker path lowers target-language CER at equal similarity. This
paper's success with Tacotron is the reason to expect it to work, and our ablation is the evidence that the problem
exists in maya2-native.

---

## 2. VALL-E X: Speak Foreign Languages with Your Own Voice (Zhang et al., Microsoft, 2023)

### What it does
VALL-E X extends VALL-E, a TTS model that treats speech generation as language modelling over discrete audio-codec
tokens. VALL-E X is a multilingual conditional codec language model. Its prompts are:

- the source-language speech (as acoustic tokens from a neural codec);
- the phoneme sequence of the source text;
- the phoneme sequence of the target text.

It then predicts the acoustic tokens of the target-language speech, which the codec decoder turns into a waveform.
Because the model continues the acoustic prompt in context, it copies the unseen speaker's voice, emotion and even
the recording environment from a single utterance. This is zero-shot cross-lingual TTS. The same model also does
zero-shot speech-to-speech translation when combined with a recogniser and a translator.

A key problem the paper identifies is foreign accent. Since the prompt is in the source language, the generated
target-language speech tends to inherit the source language's pronunciation. VALL-E X adds a language ID token to
guide generation toward the target language's sounds, and the authors show that this language ID alleviates the
accent problem and can be used to control it. Experiments on English and Chinese show high-quality cross-lingual
speech from a single source-language utterance while keeping the speaker's voice.

### What we can do in our project
maya2-native belongs to the same family. It is a codec language model (Mimi codec) that takes an in-context audio prompt
in the reference language and tags the target span with a language token, so VALL-E X is the closest published
description of how our baseline works. Our pre-registered hypothesis H1 came from this paper: the audio prompt
should leak the source language's accent. Our ablation did not support it on our data. Dropping the audio prompt did
not lower CER, while dropping the speaker embedding did. Explaining that difference is a contribution in itself, and
the report should cite VALL-E X when stating it.

Three concrete uses:

1. **Language-tag strength.** VALL-E X shows the language ID controls accent. maya2-native already has a language tag, so
   we can test whether repeating or emphasising the target tag in the prompt lowers CER for hard pairs such as Tamil
   speaker to Hindi. This is cheap and changes no weights.
2. **Prompt language choice.** Our enrollment is one language only, but we can test prompting with only the part of
   the clip that is phonetically closer to the target (for example English words inside a Hindi enrollment), which is
   a VALL-E X style argument.
3. **Accent evaluation.** VALL-E X measured accent with listeners. We can reuse our accent-error counts (aspiration,
   Tamil zha) as an automatic proxy and later check them against the Part 4 evaluator.

The aim is a clear statement of when prompt leakage happens in Indic codec LMs and when it does not.

---

## 3. YourTTS: Towards Zero-Shot Multi-Speaker TTS and Zero-Shot Voice Conversion for Everyone (Casanova et al., ICML 2022)

### What it does
YourTTS builds on VITS, an end-to-end TTS model that generates waveforms directly with a variational autoencoder,
normalising flows and adversarial training. The paper makes VITS multilingual and zero-shot multi-speaker:

- a language embedding is added to the text encoder;
- the model is conditioned on an external speaker embedding, so a few seconds of an unseen speaker's audio define the
  voice at inference time;
- a speaker consistency loss compares the speaker embedding of the generated speech with that of the reference and
  pushes them together during training.

The results:

- state-of-the-art zero-shot multi-speaker TTS on VCTK at the time;
- zero-shot voice conversion comparable to the state of the art, because the VITS posterior encoder can take speech
  in, swap the speaker embedding and resynthesise;
- promising results in a target language that had only a single-speaker dataset, which matters for low-resource
  languages;
- fine-tuning the model on less than one minute of a new speaker's speech reaches state-of-the-art voice similarity
  with reasonable quality, useful for voices or recording conditions far from the training data.

### What we can do in our project
YourTTS is the main reference for speaker-embedding conditioning, which is exactly the path our ablation identified
as the one carrying both identity and the intelligibility cost. Three ideas transfer to maya2-native:

1. **Speaker consistency loss.** If we train an adapter on the speaker path (paper 1 or 8), we should add a YourTTS
   style consistency term: the ECAPA embedding of generated speech should match the reference. This stops the
   language-removal step from also removing identity. We must use ECAPA or another encoder for this loss, not WavLM,
   because WavLM-SV is the official scorer.
2. **Low-resource language from one speaker.** YourTTS learned a new language from a single-speaker dataset and still
   cloned other voices into it. That is our Maithili situation: maya2-native has no Maithili, and Part 1 will produce a few
   hours from a limited pool. It supports fine-tuning Maithili with LoRA (paper 9) and then cloning zero-shot into
   it.
3. **Short adaptation.** YourTTS fine-tunes with under a minute of speech. The rules allow adaptation if it is frozen
   and shown to work for new speakers, so a per-speaker step on the 30 s enrollment is out of scope. However, the
   paper's evidence that small data can steer the speaker path supports training our adapter on modest public data.

YourTTS also does zero-shot voice conversion, so it can be a second Post-processing candidate next to kNN-VC
(paper 6).

---

## 4. XTTS: A Massively Multilingual Zero-Shot Text-to-Speech Model (Casanova et al., Interspeech 2024)

### What it does
XTTS targets a gap the authors name directly: most zero-shot multi-speaker TTS systems support one language, and the
multilingual ones (YourTTS, VALL-E X, Mega-TTS 2, Voicebox) cover only a few high- or medium-resource languages. XTTS
builds on Tortoise. It is a GPT-style autoregressive model that predicts discrete audio codes from text, followed by
a decoder that produces the waveform, conditioned on the reference speaker's audio.

The paper adds changes for multilingual training, better voice cloning and faster training and inference. XTTS was
trained on 16 languages:

- English, Spanish, French, German, Italian, Portuguese, Polish, Turkish, Russian, Dutch, Czech, Arabic, Chinese,
  Hungarian, Korean and Japanese;
- it reports state-of-the-art results in most of them;
- it performs cross-language zero-shot TTS without a parallel training dataset;
- it is presented as the first massively multilingual zero-shot TTS that supports low- and medium-resource languages.

The model and code were released publicly, which made it a common open baseline. Note that the paper's 16 languages
include neither Hindi nor Tamil. Hindi was added in the later XTTS-v2 release, and Tamil is still not supported.

### What we can do in our project
XTTS matters to us in three ways:

1. **It shows why we did not pick it as the baseline.** The problem statement asks for the strongest eligible
   baseline that covers Hindi, Tamil and English. The XTTS paper covers none of our Indian languages, and even the
   later release lacks Tamil, so it cannot be a full baseline for Part 2. This is useful text for the "Your choices"
   part of the report. It also confirms the gap our project addresses: open multilingual cloners are weakest on
   Indian languages.
2. **A partial comparison point.** XTTS-v2 supports Hindi and English. Running it on our Hindi and English items
   (not Tamil) with the same evaluation gives evidence that maya2-native is the stronger baseline, which judges may ask for.
   It costs about an hour on our GPU.
3. **Design lessons for low-resource languages.** XTTS describes how to add languages with unbalanced data. The same
   problem appears when we add Maithili to maya2-native from a few hours of Part 1 data. We can follow its practice of
   balancing language sampling during fine-tuning, so Maithili does not get drowned out and Hindi does not get
   forgotten. Forgetting matters here because Hindi is both a target language and the closest relative of Maithili.

In short, XTTS is a reference for the "why this baseline" argument and a cheap sanity comparison, not a system we
plan to build on.

---

## 5. F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching (Chen et al., 2024)

### What it does
F5-TTS is a fully non-autoregressive TTS system based on flow matching with a Diffusion Transformer (DiT). Unlike
autoregressive codec LMs, it does not generate tokens one at a time. It turns noise into speech features in a fixed
number of flow steps. It removes the usual extra parts of TTS (no duration model, no separate text encoder, no
phoneme alignment): the text is padded with filler tokens to the length of the speech, and the model learns the
alignment itself while denoising. This idea comes from E2 TTS.

To fix the slow convergence and low robustness of E2 TTS, F5-TTS:

- refines the text with ConvNeXt blocks so it aligns more easily with speech;
- proposes Sway Sampling, an inference-time schedule for the flow steps that improves quality and speed without
  retraining.

It reaches an inference real-time factor of 0.15. Trained on a public 100K-hour multilingual dataset, it shows
natural and expressive zero-shot voice cloning, seamless code-switching and speed control. Code and checkpoints are
released. AI4Bharat's IndicF5 is built on this architecture for Indian languages.

### What we can do in our project
F5-TTS is the main alternative to the maya2-native family, so it is useful in two ways:

1. **A second model family for the comparison.** Our conclusions about where language leaks are currently about one
   autoregressive codec LM. IndicF5 (F5-TTS trained on Indian languages) covers Hindi and Tamil, though not English.
   Running it on our Hindi and Tamil items checks whether the identity-versus-intelligibility trade-off we found is
   specific to maya2-native or general. If the trade-off also appears in a flow-matching model, our lead contribution becomes
   a more general claim.
2. **Prompt-transcript sensitivity.** F5-TTS, like maya2-native, needs the transcript of the reference audio, because the
   reference is part of the sequence being infilled. We found that Whisper mis-transcribes our Hindi and Tamil
   enrollment, and these errors enter the prompt. F5-TTS gives a second model on which to measure how much prompt
   transcript errors hurt, and whether a better Indic ASR fixes it.
3. **Speed and code-switching.** F5-TTS reports code-switching ability, which matters for Part 3 (mixed Hindi-English
   and Tamil-English text in one cloned voice). If maya2-native struggles with code-mixed text, F5-style models are the
   fallback to evaluate.

We would not switch models before the freeze without clear evidence, but IndicF5 is the strongest candidate for a
cross-architecture check.

---

## 6. Voice Conversion With Just Nearest Neighbors (kNN-VC) (Baas, van Niekerk and Kamper, Interspeech 2023)

### What it does
kNN-VC is a deliberately simple any-to-any voice conversion method: it changes the voice of any source utterance to
any target speaker, using only a few examples of the target. It has three steps:

1. Extract self-supervised speech features (from a pretrained WavLM-Large encoder) for the source utterance and for
   the reference utterances of the target speaker.
2. Replace each frame of the source features with the average of its k nearest neighbours among the reference
   frames. Since WavLM features keep phonetic content close together, the nearest target-speaker frames tend to be
   the same sounds spoken by the target voice.
3. Pass the converted features through a pretrained HiFi-GAN vocoder to produce audio.

There is no speaker encoder, no disentanglement training and no per-speaker training. Objective and subjective tests
show that kNN-VC improves speaker similarity over more complex methods with similar intelligibility. It also improves
as more reference audio becomes available. Code and models are released.

### What we can do in our project
kNN-VC is the most practical candidate for the Post-processing route: generate with a strong native-speaker voice,
then convert it to the target speaker. Our data already motivates this route. The maya2-native preset native voice had the
best intelligibility of all systems (CER 0.018) but sounds like someone else (similarity 0.918). Converting it with
the enrollment clip as reference could keep the native pronunciation and restore identity.

Three cautions shape how we would use it:

1. **Metric overlap.** kNN-VC works in WavLM feature space, and the official similarity scorer is WavLM-base-plus-sv.
   Gains might partly reflect the shared feature space rather than real similarity. We would also report ECAPA
   similarity and listener checks, or use a converter based on other features.
2. **Reference length.** kNN-VC needs enough target frames to cover all target-language sounds. Our enrollment is at
   most 30 s in a different language, so some target phones (Tamil zha, Hindi aspirates) may have no close match. We
   can count how often nearest neighbours come from mismatched phones, which is a measurable failure mode.
3. **No generated data.** This is inference-time post-processing, not new training data, so it fits the team's
   recorded-data rule.

The experiment would compare baseline, preset only, and preset plus kNN-VC on the same 60 items.

---

## 7. ECAPA-TDNN: Emphasized Channel Attention, Propagation and Aggregation in TDNN Based Speaker Verification (Desplanques et al., Interspeech 2020)

### What it does
ECAPA-TDNN is a speaker-verification network that maps an utterance of any length to a fixed 192-dimensional speaker
embedding. It improves the x-vector TDNN architecture with three changes inspired by computer vision:

- The frame layers become 1-D Res2Net modules with skip connections and Squeeze-and-Excitation blocks. The SE blocks
  rescale channels using global properties of the whole recording, which widens the temporal context.
- Features from several layers are aggregated and propagated, because different depths capture different levels of
  detail.
- Statistics pooling uses channel-dependent attention, so each channel can focus on a different subset of frames
  when computing its mean and standard deviation.

ECAPA-TDNN clearly outperformed earlier TDNN systems on the VoxCeleb test sets and the 2019 VoxCeleb Speaker
Recognition Challenge, and it became a standard speaker encoder, available in SpeechBrain.

### What we can do in our project
ECAPA-TDNN is not just a reference for us. It is inside our model. maya2-native computes a SpeechBrain ECAPA embedding of
the reference clip and turns it into the speaker memory that conditions generation, the `spk` part of `icl_spk`. Our
key finding is about this vector: it carries identity, and removing it lowers Hindi CER. Understanding what ECAPA
encodes is therefore central.

1. **Probe the embedding for language.** ECAPA was trained on VoxCeleb to separate speakers, not to ignore language.
   We can train a simple linear classifier to predict the clip's language from ECAPA embeddings of multilingual
   speakers (IndicVoices-R). If accuracy is far above chance, language is linearly encoded, which justifies INLP
   (paper 8) and gives a number to report.
2. **Pooling across the enrollment.** The attention pooling explains why one 5-10 s window is a noisy estimate. Our
   Pool system averaged embeddings over all windows and did not help on its own. Next we can weight windows by quality
   or by language-neutral content instead of a plain average.
3. **An independent judge.** We used ECAPA as the reranking judge because it differs from the official WavLM scorer.
   We should keep ECAPA and WavLM separate in every training loss and selection rule, so we never optimise the metric
   we are scored on.

---

## 8. Null It Out: Guarding Protected Attributes by Iterative Nullspace Projection (INLP) (Ravfogel et al., ACL 2020)

### What it does
INLP is a method for removing a chosen piece of information from neural representations. The paper's use case is
fairness: removing gender from word embeddings, or from the representations a classifier uses, so that later
predictions cannot rely on it.

The algorithm is simple and linear:

1. Train a linear classifier to predict the protected attribute (for example gender) from the representations.
2. Compute the projection onto the null-space of that classifier's weights. Projecting the representations there
   removes the directions the classifier used, so it can no longer predict the attribute.
3. Repeat: train a new linear classifier on the projected data, find the next direction that still predicts the
   attribute, and remove it too.
4. Stop when no linear classifier can predict the attribute above chance.

The final result is a single projection matrix applied to every representation. It removes linearly decodable
information about the attribute while keeping as much of the rest as possible. The paper shows reduced bias in word
embeddings and improved fairness in a multi-class classification setting. Because the result is one fixed matrix,
it is cheap, transparent and easy to apply at inference.

### What we can do in our project
INLP is our planned tool for the lead contribution, the language-neutral speaker embedding. The protected attribute
becomes the language of the clip, and the representation is the 192-dimensional ECAPA embedding that maya2-native uses as
speaker memory.

1. **Collect** ECAPA embeddings of many speakers in Hindi, Tamil and English (and other Indian languages) from public
   recorded data: IndicVoices-R, Kathbath, Svarah.
2. **Run INLP:** train linear language classifiers and project them out iteratively until language is no longer
   linearly predictable. Speaker identity should survive because it varies within each language.
3. **Apply** the fixed projection to the enrollment embedding at inference, then re-normalise. The checkpoint
   weights stay unchanged and the projection is frozen, which the rules allow.
4. **Measure** with our existing pipeline:
   - similarity and CER per language on the same items;
   - a sweep of how many directions are removed, giving a similarity-versus-CER Pareto curve;
   - how far language-ID accuracy falls, and how far speaker-verification EER rises, as checks that the method
     removes language and not identity.

The hypothesis is that the projected embedding lowers target-language CER, especially for Hindi from Tamil or
English speakers, at equal similarity. It is training-light (minutes on CPU), fully reproducible, and directly
motivated by our ablation.

---

## 9. LoRA: Low-Rank Adaptation of Large Language Models (Hu et al., ICLR 2022)

### What it does
LoRA is a way to fine-tune a large pretrained model cheaply. Instead of updating all weights, it freezes the
pretrained weights and adds, next to selected weight matrices (usually the attention projections of each Transformer
layer), a trainable low-rank update. Each update is the product of two small matrices, of rank r (often 4 to 16).
Only these small matrices are trained. The idea rests on the observation that the change a model needs for a new
task has low intrinsic rank.

The benefits reported on GPT-3 175B, compared with full fine-tuning with Adam:

- about 10,000 times fewer trainable parameters;
- about 3 times less GPU memory;
- quality on par with or better than full fine-tuning on RoBERTa, DeBERTa, GPT-2 and GPT-3;
- higher training throughput.

Unlike adapter layers, LoRA adds no inference latency, because the low-rank update can be merged into the original
weights after training. Different LoRA modules can also be kept and swapped for different tasks while sharing one
frozen base model. The paper releases a PyTorch package.

### What we can do in our project
maya2-native's backbone is a Transformer language model (it builds on Qwen3), so LoRA applies directly. We have two uses:

1. **Teach maya2-native Maithili (required).** maya2-native has no Maithili, and the problem statement requires training the
   Part 2 system on Part 1's data. The voice-gain test needs two identically trained versions: one on our pipeline
   manifest, one on the baseline manifest.
   - LoRA keeps this cheap enough to run twice on one RTX 5090 with the same seeds, steps and settings.
   - It keeps the base weights frozen, so Hindi, Tamil and English quality should not degrade. We will check this by
     re-running our evaluation after training.
   - About 2 to 5 hours of clean Maithili from Vaani should make speech intelligible.
2. **Learn the language-neutral speaker conditioning.** If the INLP projection (paper 8) is not enough, a small LoRA
   on the layers that read the speaker memory can be trained with the adversarial and consistency losses from papers
   1 and 3. The Q&A confirms that adaptation is allowed if it is frozen and shown to clone new speakers, which LoRA
   naturally satisfies.

LoRA also makes the efficiency argument easy to report: rank, number of trainable parameters and GPU-hours. That
answers the judges' request for compute and Pareto analysis.

---

## 10. IndicVoices-R: Unlocking a Massive Multilingual Multi-speaker Speech Corpus for Scaling Indian TTS (Sankar et al., AI4Bharat, NeurIPS 2024 Datasets and Benchmarks)

### What it does
IndicVoices-R addresses the lack of high-quality TTS data for Indian languages. Web sources like audiobooks or
subtitled video, which power large English TTS models, barely exist for most Indian languages. The authors start from
IndicVoices, a large ASR dataset of natural conversational speech recorded in low-quality environments. They run it
through a pipeline of denoising and speech-enhancement models trained on English, relying on these models'
cross-lingual generalisation, to produce TTS-quality audio.

The result is the largest multilingual Indian TTS dataset derived from ASR data:

- 1,704 hours of speech;
- 10,496 speakers;
- all 22 official Indian languages;
- quality comparable to gold-standard TTS datasets like LJSpeech, LibriTTS and IndicTTS;
- released under CC BY 4.0.

The paper also introduces the IV-R Benchmark, the first benchmark for zero-shot, few-shot and many-shot speaker
generalisation of TTS models on Indian voices, balanced for age, gender and style. It shows that earlier models
generalise poorly to unseen Indian voices, and that fine-tuning an English model on IndicTTS plus IV-R gives better
zero-shot speaker generalisation than IndicTTS alone.

### What we can do in our project
IndicVoices-R is our main public data source after the mid-term, and it fits the team's recorded-data rule because it
is real recorded speech.

1. **Training data for the language-neutral speaker embedding.** INLP (paper 8) and the adversarial adapter
   (paper 1) need many speakers per language with language labels. IV-R has over 10,000 speakers across 22 languages,
   so we can sample, for example, 100 speakers each in Hindi, Tamil and several other languages. That gives 5 to 15
   hours of short clips, enough to learn which ECAPA directions encode language. We pair it with Svarah for
   Indian-accented English.
2. **A harder dev set.** Our 3 speakers saturate the automatic measures. The IV-R Benchmark was built for zero-shot
   speaker generalisation on Indian voices, with balanced gender and age. We can use its speakers (both genders,
   varied conditions) as enrollment clips, which is exactly the coverage our own set lacks (all three speakers appear
   male). This gives measurable differences between systems.
3. **A rule to respect.** IV-R contains Maithili, but for the Part 1 language the Vaani pool is the only allowed
   source of speech. We must exclude IV-R's Maithili data from all training, and say so in the data manifest.
