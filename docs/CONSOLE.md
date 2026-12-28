# What the console measured

Every number the console reports is produced in the visitor's own tab, so this file
records what it produced in the runs that were checked, with the method beside each
figure. Nothing here is a published benchmark row: published rows come from
`runs/*.json`, produced by the Python harness on a recorded machine. These are
measurements of a browser page, on one machine, in one browser, and they are dated
for that reason.

Measured 2026-12-27 in the cloud browser against the live page
(`samrudh2006.github.io/shruti/console.html`), whisper builds `q8` through
transformers.js on WebAssembly, no GPU. The audio is Google FLEURS validation
speech (CC-BY-4.0), one clip per language, each scored against that clip's own
published transcript.

## The same clip through each model

### English, 6.54 s (sha256 e4216341b54a)

| model | transcript | WER | script purity | decode | RTF | first text |
|---|---|---:|---:|---:|---:|---:|
| whisper-tiny | "When you call someone who is thousands of miles away, you're using a satellite." | 0.0667 | 1.000 | 1.65 s | 0.252 | 1.36 s |
| whisper-base | "When you call someone who is thousands of miles away, you are using a satellite." | 0.0000 | 1.000 | 3.10 s | 0.474 | 2.67 s |

### Telugu, 10.98 s (sha256 be9e440f03aa)

| model | transcript | WER | script purity | decode | RTF | first text |
|---|---|---:|---:|---:|---:|---:|
| whisper-tiny | "Ciao!" | 1.0000 (19 of 19 words) | 0.000 | 1.05 s | 0.095 | 1.02 s |
| whisper-base | "dhb" | 1.0000 (19 of 19 words) | 0.000 | 1.93 s | 0.176 | 1.88 s |
| whisper-small | Devanagari for Telugu speech: "चाला सन्दर्बाल्ए विदेसाल्ए वोक ग्याप येर कोर्स्लो चरेडम लग" | 1.0526 (20 of 19 words) | 0.000 | 18.65 s | 1.699 | 8.53 s |

whisper-small's run was measured the same way on the same clip: 250 MB of weights,
107.95 s to load, and it wrote Devanagari - the wrong script - for Telugu speech,
with a word error rate above 1.0, which means the transcript is further from the
reference than an empty transcript would be.

### Hindi, 12.24 s (sha256 6182aea3b3ac)

| model | transcript | WER | script purity | decode | RTF | first text |
|---|---|---:|---:|---:|---:|---:|
| whisper-tiny | "Major khin khanam poh Madhya Sahagar mein samashheetroom ki tarar roti subjiya and mass Vishesh Roop se sur ka maas par adhari thetheya. And jetoon ki tel kao piya kar thetheya." | 1.0333 | 0.000 | 2.13 s | 0.174 | 1.08 s |
| whisper-base | "Mejr ki ngaanam phumadhi sagar me saaman shetra ki tarar roti sabjiya aur mas, vise shrupp se suwar ka mas, paar adharaath hai, aur jai tun ki tel kaupi hokkaar tha hai." | 1.0667 | 0.000 | 3.94 s | 0.322 | 2.10 s |

What these three tables say, stated plainly:

- On English both builds transcribe correctly, and base is more accurate at
  roughly twice the decode.
- On Telugu none of the three builds is usable. Tiny answers "Ciao!", base
  answers "dhb", and small writes Devanagari for Telugu speech at WER 1.0526
  after 250 MB of weights and 18.65 s of decode. Neither the script nor the words
  survive in any of them.
- On Hindi neither build writes a single Devanagari character. Both romanise into
  Latin, and base is slightly *worse* than tiny (1.0667 against 1.0333) at nearly
  twice the decode.

So a model that does not write the script cannot be rescued by size. That is the
one claim this table supports, and it is supported by two languages, not by every
Indian language: three clips is three clips.

## Models that do write the language

The three whisper builds above are what a page can run by default. They are not what a Telugu or Hindi speaker needs. Measured on
2026-12-27 in the same browser, same clips, same normalisation:

| model | language | what it wrote | wrong / words | first load | cached reload | decode | size, licence |
|---|---|---|---:|---:|---:|---:|---|
| `John-Elliot/whisper-telugu-small-onnx` | Telugu | Telugu, correct; only a comma differs | 0 / 19 | 86.5 s on one link, about 7 min on another | 1.56 s | 15.7-19 s per 11 s | 289 MB, Apache-2.0 |
| `onnx-community/indicwav2vec-hindi-ONNX` | Hindi | Devanagari, usable | 6 / 30 | download about 2.5 min on this link on 2026-12-28, not separately timed | not measured | 8.82 s per 12.24 s in the browser (0.72x real time); 2.0 s per 12.2 s in node | 317 MB, upstream Apache-2.0, export states none |

Two things worth keeping:

- The cached reload is the number a returning visitor experiences: 1.56 s for a 289 MB model, because the browser kept the weights.
  The 86.5 s is a first-visit cost, not a property of the model: the first load is a 289 MB download, so its time is the
  connection's. The same download took 86.5 s on the connection measured at 01:00 and about seven minutes in a fresh browser
  profile at 02:26 on 2026-12-28, which is why the page now says so instead of quoting one number as if it were the model's.
- `onnx-community/whisper-hindi-small-ONNX`, the obvious-looking Hindi choice, fails in transformers.js because its generation
  config lacks the multilingual flag. It is named here so the next person does not spend an hour concluding the page is wrong.

The Hindi ONNX export states no licence, so the page links it and does not vendor it.


## What the page transfers

Transfer sizes from the browser's own resource timing, so compressed bytes on the
wire, not file sizes. Measured on the live page after a real run.

| what | bytes |
|---|---:|
| document (`console.html`), as GitHub Pages serves it, gzip | 22,407 |
| the same document, uncompressed | 72,507 |
| same-origin assets: fonts, css, favicon | 135,896 |
| engine, default build: library + loader + `ort-wasm-simd-threaded.asyncify.wasm` | 4,863,452 |
| engine, smaller build: library + loader + `ort-wasm-simd-threaded.wasm` | 2,845,739 |

The smaller-runtime figure was re-measured on a cold load in a fresh browser after
this page gained the session table: 2,845,739 bytes exactly, library included
(141,744), so nothing in it is a cache artefact.

The document row was 14,755 bytes before the session table, the export buttons and the
per-model hints; that figure is superseded and no longer reproducible here. Measured on
2026-12-28 from the browser's own navigation timing on a cold load: 22,583 bytes
transferred, 22,283 encoded body, 71,381 decoded - and `curl` against the same URL with
`Accept-Encoding: gzip` returns the same body, so the encoded figure is the gzip size and
not a cache artefact. The page has grown twice since that reading; the row above is the
same `curl` run on 2026-12-28 after the session export learned to carry its reference, and
it is the number to quote for the page as it stands. The uncompressed row is the file itself and
`check_console_claims.py` holds it to the committed bytes.

The smaller runtime is the default and saves 2,017,713 bytes (41.5% of the engine).
The two builds were compared on the same clip and produced the same transcript at
WER 0.0667, and the line above every result names the build that ran.

Model weights are not in that table. The weights CDN sends no
`Timing-Allow-Origin`, so the browser reports 0 bytes for them; the figure stays a
content-length size, about 40 MB for whisper-tiny, and it is a size, not a
measured transfer.

## Where the first wait goes

A run used to wait for the runtime start at the button press: 44.15 s measured on
2026-12-28 in a tab whose whisper-tiny weights were already cached, before the model
could decode anything. The page now warms the default model three seconds after load,
so that cost is paid while the visitor is reading rather than while they are watching
a button.

Measured on the live page the same morning, fresh tab, same 6.54 s English clip:
model load at the button press **0 ms**, first text 966 ms, real-time factor 0.174,
1 of 15 reference words wrong. The same clip on the unwarmed page had reported
44.15 s of model load.

The wait moved; it did not disappear. A first-time visitor still downloads 40 MB plus
the runtime, only in the background and only after three seconds of quiet. A returning
visitor pays the runtime start and nothing else, because the weights are cached. What
changed is which moment it lands on.

## The fallback, proven rather than assumed

The smaller runtime is not guaranteed to load in every browser, so the page tries
it first and, on failure, retries the compatible build in a fresh module instance.
That path was exercised by pointing the smaller build at a path that does not
exist (`?wasm=broken`): the page fell back, said so, and produced the same
transcript at WER 0.0667 with `WebAssembly (default build)` on the result line.

Two things that first attempt got wrong, recorded because they are the reason the
test exists:

- Retrying inside the same module instance does not work. ONNX Runtime keeps the
  failed initialisation inside the module, so the retry re-throws the first error.
- Importing the retry instance with a cache-busting query broke the library's own
  runtime path resolution, which then asked for a file under
  `/npm/@huggingface/`. Every attempt now pins absolute runtime URLs, and
  `scripts/check_engine.py` verifies that the cache-busted retry URL serves
  byte-identical engine code to the pinned one.

## What the page tells a visitor who is about to get a wrong number

Three cases, all measured on 2026-12-28, all handled on the page rather than left to
the reader.

- **The wrong model for the language.** A Telugu clip with the language left on detect
  runs whisper tiny: WER 1.0000, 19 of 19 reference words wrong, script purity 0.000.
  The result carries a row saying so - "this model for your language: no, whisper-tiny
  romanises Telugu; whisper-telugu-small-onnx writes it, and the language box switches
  to it". Picking the language switches the model before the run, so the row only
  appears for someone who typed a reference in that script and left the box alone.
- **A reference that covers part of the clip.** A 112.10 s clip with a 15-word
  reference scores WER 54.6000, which is arithmetically right and useless as a rate.
  The status line and the row both give the two word counts and say the reference
  covers only part of the clip, so the number is not read as accuracy.
- **A file that was not 16 kHz.** The decode context is created at 16 kHz, so the
  browser resamples every file into it and the buffer's rate is always 16000. The label
  used to report that back as the source rate; it now reads the file's own fmt chunk
  (a 44.1 kHz stereo WAV shows "44100 Hz source") and says "decoded to 16 kHz" for
  formats it cannot read.

## What is not claimed

- Not a benchmark. One clip per language, one browser, one machine, no GPU.
- No claim about how these models do on Telugu or Hindi in general.
- No claim about another device's speed: the latency figures are this device's.
- The TTS leg (browser speech synthesis, timed to first audio) has not produced a
  measured value anywhere yet. It fails honestly where the browser has no voice,
  and it is not claimed to work.
