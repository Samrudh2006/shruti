# Code-mixed speech: what was searched, what was found, what is missing

The goal was Telugu-English code-mixed speech ("Tenglish") - the way people
actually talk to a voice assistant in Hyderabad: `రేపు meeting 10 కి ఉంది`,
English nouns and numbers inside a Telugu sentence.

## What was searched

Hugging Face dataset search for `telugu`, `code-mixed`, `tenglish`, `hinglish`,
`indic code-mixed`, plus the corpora already known from his own STT work
(FLEURS, Kathbath, IndicVoices, Common Voice, Shrutilipi, Lahaja).

## What exists

- **Text** in Tenglish, plenty: `indiehackers/tenglish_dataset`,
  `LightFury9/CulturaX_tenglish_split*`, `sril32996/tenglish-collo`. No audio.
- **Speech** code-mixed corpora that are open and downloadable with transcripts:
  - `fayez94/code-mixed-bangla-english-asr` - Bangla-English, conversational,
    real recordings, transcripts that genuinely mix scripts
    (`আমার মায়ের জন্য medicine বাবদ প্রতি মাসে almost পনেরো থেকে বিশ হাজার টাকা লাগতো`).
  - `adkta/nep_eng_code-mixed_asr_dataset` - Nepali-English.
  - `NLPC-UOM/Sinhala-English-Code-Mixed-Code-Switched-Dataset` - Sinhala-English.
- **Telugu-English speech**: no openly licensed corpus with audio was found. The
  published Telugu code-mixed work (arXiv 2203.16578 and the challenge corpora
  around it) does not ship an openly downloadable audio set at build time.
- FLEURS Bengali (`google/fleurs`, `bn_in`) would have made a clean monolingual
  partner for the Bangla-English set, but its parquet is larger than the
  datasets-server scan limit (300 MB), so it cannot be fetched through the same
  path; smaller Bengali ASR mirrors on the Hub ship text and file names without
  inline audio.

## What the benchmark does about it

1. Measures a real code-mixed corpus (`cm-bn-en`) with three metrics rather than
   one: WER, English-word retention, and word recall split by script. The
   language pair is Bengali-English, not Telugu-English; the *phenomenon* is the
   same, and the metrics are language-agnostic.
2. Keeps the harness language-agnostic so a Telugu-English corpus drops in
   without code changes.
3. Says plainly that Telugu-English is not measured. No number in this repo is
   extrapolated from Bengali to Telugu.

## How to close the gap

Twenty minutes of recording closes it. `shruti` takes any manifest:

```jsonl
{"id": "te-mix-0001", "suite": "te-mix", "audio": "/path/clip1.wav", "ref": "రేపు meeting 10 కి ఉంది", "lang": "te", "kind": "code-mixed", "duration_s": 3.2}
```

Then:

```
shruti run --suite te-mix --stt hf:/path/to/my-telugu-whisper --tts mms:te \
  --data data --out runs/te-mix.json
```

The metrics that matter for that corpus are already computed: English-word
retention tells you whether the model keeps `meeting`, and word recall by script
tells you whether it drops the English half or the Telugu half.

Recording guidance, so the set is comparable: 20 clips, 3-8 seconds, the same
speaker, roughly half the words in English, and a written reference transcript
typed exactly as spoken (no translation, no normalisation - the scorer does
that).
