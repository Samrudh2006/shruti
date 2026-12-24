# Prior art, read at source

Each entry below was read from the project's own repository or paper, not from
memory. Where a project's issue tracker complains about something, the issue
number is given, because a complaint filed by that project's own users is the
best specification of what to fix.

## ASR leaderboards

**Hugging Face Open ASR Leaderboard** (`huggingface/open_asr_leaderboard`).
Reports word error rate and inverse real-time factor per model on English
short-form, English long-form and a multilingual track. It is the reference for
ASR comparison and this tool does not try to replace it: it measures models
nobody submits there (his own fine-tunes), on corpora nobody scores there
(code-mixed speech), with a latency column.

What its own tracker says about the comparison itself:

- #370 *Average rank sorting overly rewarding "barely" supported languages* -
  aggregating across languages with an average rank flatters models that cover
  few languages thinly. A single blended number across corpora has the same
  failure mode, which is why this tool reports every corpus separately and never
  averages a Telugu WER with an English one.
- #368 *do not score an ellipsis as a word in the English normalizer*,
  #350 *normalize curly/typographical apostrophes*, #319 and #317 Polish and
  Turkish normalizer fixes - normalisation is where leaderboard numbers quietly
  move. This tool's normalisation is written down in `docs/METHOD.md`, is
  deliberately small, and is applied identically to every model.
- #339 *streaming transcription evaluation harness* - latency entered the
  leaderboard only as an offline throughput number (RTFx), which says nothing
  about what a person waits for. That gap is the reason `shruti` exists.

**Whisper's own eval scripts** (`openai/whisper`). The reference implementation
for scoring Whisper. Its tracker shows the same normalisation drift at the other
end: #2977 *Expand "shan't" to "shall not" in the English text normalizer*,
#2961 *Keep the spaced ordinal suffix in English transcripts such as "21 st"*,
#2953 *Reject unknown tokenizer tasks instead of silently selecting translation*
- that last one matters here: a model asked for Telugu that silently translates
instead of transcribing produces a WER near 1.0 and looks like a bad model
rather than a misconfiguration. `shruti` always passes an explicit language and
`task="transcribe"`, and reports script purity so a translation or a
transliteration is visible as what it is.

## TTS evaluation

**TTS Arena** (`TTS-AGI/TTS-Arena`, "Crowdsourced text-to-speech evaluation in
the wild"). Human preference, pairwise, at scale. It measures what this tool
cannot: how good speech sounds to people. It also requires a crowd, which is
exactly what a solo project measuring its own models does not have.

The methodological literature on that approach is blunt, and this tool takes it
seriously rather than pretending to replace it:

- *The limits of the Mean Opinion Score for speech synthesis evaluation*
  (Computer Speech & Language, 2023).
- *MOS vs. AB: Evaluating Text-to-Speech Systems Reliably Using Clustered
  Standard Errors* (Interspeech 2023).
- *Stuck in the MOS pit: A critical analysis of MOS test methodology in TTS
  evaluation* (SSW 2023).
- *Are we using enough listeners? No!* (Interspeech 2015).

So `shruti` does not claim a MOS. It measures intelligibility by round trip -
synthesise the corpus's own sentences, transcribe them back, score the result -
plus real-time factor and time to first audio. That is a lower bound on quality
that anyone can reproduce without a listening panel. A listening sheet for human
scoring is generated separately and no human MOS is published.

**UTMOS / SpeechMOS** (`tarepan/SpeechMOS`). The practical open MOS predictor.
Its tracker carries the honest caveats: #21 *UTMOSv2 was released*, #17 *About
the UTMOS results for TTS* - a predicted MOS is a model's opinion, and it drifts
with the predictor version. A number that changes when a dependency is bumped is
not a measurement of the thing being changed, so none is published here.

## Voice-agent latency

**Pipecat** (`pipecat-ai/pipecat`) and **LiveKit Agents** (`livekit/agents`) are
the frameworks real voice agents are built on, and both measure latency
internally: pipecat #7622 *Count timed-out function calls in the latency
breakdown*, #7628 *stop processing metrics on errors in ... segmented STT*,
LiveKit #9460 and #9459 *reduce latency* for STT and TTS providers, #9471
*restore midstream STT failover after the first event*.

Both are instruments for a pipeline you are running, not for choosing a model
before you build one. Nothing in either answers "which open STT should I use for
Telugu, and what will my users wait". That is the question this tool answers.

Pipecat #7605 *skip English expansions for non-English voices* is also the exact
failure this benchmark's code-mixed work is aimed at: an English-language
assumption quietly applied to a non-English input.

## Code-mixed speech

The literature agrees that code-switching is a known-hard case and that
evaluation is unsettled:

- *Benchmarking Evaluation Metrics for Code-Switching Automatic Speech
  Recognition* (arXiv 2211.16319) - WER alone is not adequate for code-switched
  output, and the metrics need to be reported with the segmentation decisions.
- *Code Switched and Code Mixed Speech Recognition for Indic languages*
  (arXiv 2203.16578) - the Indic code-mixing case, including Telugu-English.
- *Multilingual and code-switching ASR challenges for low resource Indian
  languages* (arXiv 2104.00235).
- *Code-Switching in End-to-End Automatic Speech Recognition: A Systematic
  Literature Review* (arXiv 2507.07741).
- *Benchmarking Commercial ASR Systems on Code-Switching Speech* (arXiv
  2605.19069) - Arabic, Persian and German; the Indic case is not covered.

None of the leaderboards above scores a code-mixed corpus. That is the gap this
tool measures directly, with three numbers instead of one: WER, English-word
retention, and word recall split by script. See `docs/CODE-MIXED.md` for what
corpus was used and why.

## What this tool adds, in one line each

1. Accuracy and user-perceived latency in one comparable number per pipeline,
   with the weighting published and a sensitivity table showing whether the
   ranking survives a change of weights.
2. Code-mixed speech measured as a first-class case, with metrics that separate
   the Indic half of a sentence from the English half.
3. The TTS leg measured by round-trip intelligibility on the same sentences the
   STT leg was measured on, so speech out is compared on identical content.
4. Every number traceable to a per-clip record and to the machine it was measured
   on; results from different machines refuse to blend silently.
