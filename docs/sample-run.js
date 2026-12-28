/* One click, one real run, on the landing page.
 *
 * The run box is not empty while a model loads. The published result is written
 * into the page itself - the transcript, the word error rate, the wrong-word
 * count, the decode time on the measured machine, the clip's sha256 - so a reader
 * has the number before a single byte of the model arrives. This file fetches the
 * committed run, hashes it, checks the page's figures against it, and then, when
 * the visitor presses the button, runs whisper-tiny in the tab on the clip
 * committed beside the page.
 *
 * What the visitor is looking at is stated, not implied: "the published result"
 * before the run, "computed in this tab, just now" after it, with the published
 * row kept underneath so the two can be compared. The failure this avoids is an
 * overlay that covers the result the page just showed, which reads as the page
 * undoing its own claim. The model runs underneath the numbers; its phase and its
 * seconds live in the status pill.
 */
const TF_URL = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const ORT_BASE = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.0-dev.20260914-8d85527a0/dist/";
const MODEL = "onnx-community/whisper-tiny";
const RUN_FILE = "./runs/en-tiny.json";
const CLIP_FILE = "./sample-clip.json";

const el = (id) => document.getElementById(id);
const box = el("sample");

function setPhase(text) {
  const p = el("sample-phase");
  if (p) p.textContent = text;
}
function say(msg, isErr) {
  const s = el("sample-status");
  if (!s) return;
  setPhase(msg);
  s.classList.toggle("err", !!isErr);
}
function fmtDur(ms) {
  const s = ms / 1000;
  if (s < 60) return s.toFixed(s < 10 ? 1 : 0) + " s";
  const m = Math.floor(s / 60);
  return m + ":" + String(Math.floor(s % 60)).padStart(2, "0");
}
let startedAt = 0, ticker = null;
function startClock() {
  startedAt = performance.now();
  paintClock();
  if (ticker) clearInterval(ticker);
  ticker = setInterval(paintClock, 500);
}
function paintClock() {
  const c = el("sample-clock");
  if (!c) return;
  c.textContent = startedAt ? " · " + fmtDur(performance.now() - startedAt) : "";
}
function stopClock() {
  if (ticker) clearInterval(ticker);
  ticker = null;
  const c = el("sample-clock");
  if (c) c.textContent = "";
}
/* The same normalisation the console uses, character for character. Two surfaces of one
   project must not score the same transcript differently: a first version of this file kept
   apostrophes, so "you're" against a reference saying "you are" cost two edits here and none
   on the console, and the landing page reported 0.1333 for a run the console calls 0.0667. */
function normalize(text) {
  if (!text) return "";
  let s = text.normalize("NFKC").replace(/[\u200b\u200c\u200d\u200e\u200f\ufeff]/g, "").toLowerCase();
  s = s.replace(/[\p{P}\p{S}\p{Cc}\p{Cf}]/gu, " ");
  return s.replace(/\s+/g, " ").trim();
}
function tokens(text) {
  const n = normalize(text);
  return n ? n.split(" ") : [];
}
function editDistance(r, h) {
  let prev = Array.from({ length: h.length + 1 }, (_, j) => j);
  for (let i = 1; i <= r.length; i++) {
    const cur = [i];
    for (let j = 1; j <= h.length; j++) {
      cur[j] = r[i - 1] === h[j - 1] ? prev[j - 1] : Math.min(prev[j - 1] + 1, prev[j] + 1, cur[j - 1] + 1);
    }
    prev = cur;
  }
  return prev[h.length];
}
async function decode16k(arrayBuffer) {
  const AC = window.AudioContext || window.webkitAudioContext;
  const ctx = new AC({ sampleRate: 16000 });
  const buf = await ctx.decodeAudioData(arrayBuffer.slice(0));
  const n = buf.length, mono = new Float32Array(n);
  for (let c = 0; c < buf.numberOfChannels; c++) {
    const d = buf.getChannelData(c);
    for (let i = 0; i < n; i++) mono[i] += d[i] / buf.numberOfChannels;
  }
  const dur = buf.duration;
  await ctx.close();
  return { audio: mono, durationS: dur };
}
async function sha256Hex(buf) {
  const d = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
/* The runtime build is pinned by absolute URL: leaving it to the library's own resolution
   breaks when the module is imported with a cache-buster, and the smaller build is not
   available on every browser, so the compatible one is a second attempt rather than a
   failure. Same order as the console. */
let build = "";
async function loadPipeline() {
  /* The plain build first. It is 2.0 MB less on the wire than the asyncify build
     (4.7 MB against 2.7 MB compressed for the wasm file) and produces the same
     transcript, which is what the console measured and what this page now does.
     Asyncify stays as the fallback, for a browser that cannot start the plain one. */
  const variants = ["compatible", "default"];
  let lastErr = null;
  for (let i = 0; i < variants.length; i++) {
    try {
      const url = i ? TF_URL + "?retry=" + i : TF_URL;
      const mod = await import(url);
      mod.env.allowLocalModels = false;
      mod.env.useBrowserCache = true;
      const file = variants[i] === "default" ? "ort-wasm-simd-threaded.asyncify" : "ort-wasm-simd-threaded";
      mod.env.backends.onnx.wasm.wasmPaths = { mjs: ORT_BASE + file + ".mjs", wasm: ORT_BASE + file + ".wasm" };
      const asr = await mod.pipeline("automatic-speech-recognition", MODEL, { dtype: "q8", device: "wasm" });
      build = variants[i] === "default" ? "asyncify" : "plain";
      return asr;
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr;
}

/* The published row, read from the committed run rather than trusted from the markup.
 *
 * The figures are already in the HTML, which is the point - they are there before this
 * script runs, before the network answers, before any model is fetched. This function
 * makes them checkable: it hashes the run file it fetches, compares every figure the page
 * states against that file, and prints the digest it verified. If the page and the run
 * disagree, the page says so instead of showing a number it cannot stand behind. */
let published = null;
async function checkPublished() {
  const prov = el("sample-prov"), badge = el("sample-badge");
  if (!box || !prov) return;
  try {
    const bytes = await (await fetch(RUN_FILE, { cache: "no-store" })).arrayBuffer();
    const digest = await sha256Hex(bytes);
    const data = JSON.parse(new TextDecoder().decode(bytes));
    const run = (data.runs || []).find((r) => r.id === box.dataset.runId);
    const clip = run && (run.clips || []).find((c) => c.id === box.dataset.clip);
    if (!clip) throw new Error("no clip " + box.dataset.clip + " in " + RUN_FILE);
    const words = tokens(clip.ref).length;
    const wrong = Math.round(clip.wer * words);
    const want = {
      hyp: clip.hyp,
      wer: clip.wer.toFixed(4),
      words: wrong + " / " + words,
      decode: (clip.stt_ms / 1000).toFixed(2) + " s",
      audio: clip.duration_s.toFixed(2) + " s",
      ref: clip.ref,
    };
    const got = {
      hyp: el("sample-hyp").textContent.trim(),
      wer: el("sample-wer").textContent.trim(),
      words: el("sample-words").textContent.trim(),
      decode: el("sample-decode").textContent.trim(),
      audio: el("sample-audio").textContent.trim(),
      ref: el("sample-ref").textContent.trim(),
    };
    const drift = Object.keys(want).filter((k) => want[k] !== got[k]);
    if (drift.length) {
      badge.textContent = "the page disagrees with the run file";
      badge.className = "badge drift";
      prov.textContent = "runs/en-tiny.json says " + drift.map((k) => k + " " + want[k]).join(", ") +
        ", the page says " + drift.map((k) => got[k]).join(", ") + " - the run file is the record";
      return;
    }
    published = { digest, hyp: clip.hyp, wer: clip.wer, words: want.words, decode: want.decode, ref: clip.ref };
    prov.innerHTML = "from <b class=\"mono\">runs/en-tiny.json</b> sha256 <b class=\"mono\">" +
      digest.slice(0, 12) + "</b>, clip <b class=\"mono\">" + box.dataset.clip +
      "</b>, one CPU core &middot; every figure above checked against that file &middot; press the button to recompute it here";
  } catch (err) {
    prov.textContent = "the committed run did not load (" + (err && err.message ? err.message : err) +
      "), so the figures above cannot be checked against it here";
  }
}

let pipelinePromise = null;
let busy = false;

async function run() {
  if (busy) return;
  busy = true;
  const button = el("sample-run");
  const badge = el("sample-badge");
  const cmp = el("sample-published");
  button.disabled = true;
  startClock();
  try {
    say("reading the committed clip");
    const clip = await (await fetch(CLIP_FILE, { cache: "no-store" })).json();
    const bytes = await (await fetch("./" + clip.audio, { cache: "no-store" })).arrayBuffer();
    const sha = await sha256Hex(bytes);
    if (sha !== clip.sha256) {
      throw new Error(`the clip served is not the clip committed: sha256 ${sha.slice(0, 12)} against ${clip.sha256.slice(0, 12)}`);
    }
    say("decoding the audio in this tab");
    const { audio, durationS } = await decode16k(bytes);
    if (!pipelinePromise) pipelinePromise = loadPipeline();
    say("loading whisper-tiny (first use downloads about 46 MB: 40.8 MB of int8 weights, 2.5 MB of tokenizer, 2.7 MB of runtime)");
    const asr = await pipelinePromise;
    say("transcribing with whisper-tiny");
    const t0 = performance.now();
    const out = await asr(audio, { chunk_length_s: 30, stride_length_s: 5, task: "transcribe" });
    const decodeMs = performance.now() - t0;
    const elapsed = performance.now() - startedAt;
    stopClock();
    const hyp = (out && out.text ? out.text : "").trim();
    const refWords = tokens(clip.reference);
    const edits = refWords.length ? editDistance(refWords, tokens(hyp)) : null;
    const wer = refWords.length ? edits / refWords.length : null;

    /* Same block, now labelled as the run that just happened. The published row does not
       disappear; it moves into the line underneath, so a reader can compare the two. */
    badge.textContent = "computed in this tab, just now";
    badge.className = "badge here";
    el("sample-hyp").textContent = hyp || "(the model produced no text for this clip)";
    el("sample-wer").textContent = wer === null ? "needs a reference" : wer.toFixed(4);
    el("sample-words").textContent = wer === null ? "-" : `${edits} / ${refWords.length}`;
    el("sample-decode").textContent = (decodeMs / 1000).toFixed(2) + " s";
    el("sample-decode-label").textContent = "decode, this tab";
    el("sample-audio").textContent = durationS.toFixed(2) + " s";
    el("sample-meta").innerHTML = `${MODEL.split("/").pop()} &middot; q8 &middot; WebAssembly${build ? " (" + build + " build)" : ""} &middot; clip sha256 ` +
      `<b class="mono">${sha.slice(0, 12)}</b> &middot; measured in this tab ${fmtDur(elapsed)} after the click`;
    if (published) {
      el("sample-prov").innerHTML = "this tab, on your device &middot; the published row from " +
        "<b class=\"mono\">runs/en-tiny.json</b> sha256 <b class=\"mono\">" + published.digest.slice(0, 12) +
        "</b> is kept underneath for comparison";
    } else {
      el("sample-prov").textContent = "this tab, on your device, just now";
    }

    const sameHyp = published ? normalize(published.hyp) === normalize(hyp) : null;
    const sameWer = published && wer !== null ? published.wer.toFixed(4) === wer.toFixed(4) : null;
    cmp.classList.remove("hidden");
    if (!published) {
      cmp.innerHTML = "there is no published row loaded here to compare this against: the committed run did not load in this session.";
    } else {
      const verdict = sameHyp && sameWer
        ? "the two agree on the transcript and on the word error rate"
        : "they differ" + (sameHyp ? " on the rate" : " on the transcript") +
          ": the published run wrote <i>" + published.hyp + "</i>";
      cmp.innerHTML = "the published row, kept: <b>" + published.wer.toFixed(4) + "</b> word error rate &middot; <b>" +
        published.words + "</b> wrong / words &middot; <b>" + published.decode +
        "</b> decode on one CPU core, from <b class=\"mono\">runs/en-tiny.json</b> sha256 <b class=\"mono\">" +
        published.digest.slice(0, 12) + "</b> &middot; " + verdict;
    }
    say("done - " + (wer === null ? "no reference to score against" : "WER " + wer.toFixed(4)) +
      " in this tab, " + fmtDur(elapsed) + " from the click");
  } catch (err) {
    stopClock();
    const badge = el("sample-badge");
    if (badge) {
      badge.textContent = "the published result";
      badge.className = "badge";
    }
    say("the run did not finish, so the figures above are still the published result: " +
      (err && err.message ? err.message : err), true);
  } finally {
    busy = false;
    button.disabled = false;
  }
}

const button = el("sample-run");
if (button) button.addEventListener("click", run);
if (box) checkPublished();
