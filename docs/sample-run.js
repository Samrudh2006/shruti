/* One click, one real run, on the landing page.
 *
 * The page argues that a number is worth something only when it comes from a run you can
 * repeat. This runs whisper-tiny in the visitor's tab on a clip committed beside this file,
 * against the reference committed with it, and prints what it measured: the transcript the
 * model produced, the word error rate against those words, and how long the decode took.
 * Nothing here is pre-computed - the figures appear only after the model has run.
 */
const TF_URL = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const ORT_BASE = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.0-dev.20260914-8d85527a0/dist/";
const MODEL = "onnx-community/whisper-tiny";

const el = (id) => document.getElementById(id);
function say(msg, isErr) {
  const s = el("sample-status");
  if (!s) return;
  s.textContent = msg;
  s.classList.toggle("err", !!isErr);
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
async function loadPipeline() {
  const variants = ["default", "compatible"];
  let lastErr = null;
  for (let i = 0; i < variants.length; i++) {
    try {
      const url = i ? TF_URL + "?retry=" + i : TF_URL;
      const mod = await import(url);
      mod.env.allowLocalModels = false;
      mod.env.useBrowserCache = true;
      const file = variants[i] === "default" ? "ort-wasm-simd-threaded.asyncify" : "ort-wasm-simd-threaded";
      mod.env.backends.onnx.wasm.wasmPaths = { mjs: ORT_BASE + file + ".mjs", wasm: ORT_BASE + file + ".wasm" };
      return await mod.pipeline("automatic-speech-recognition", MODEL, { dtype: "q8", device: "wasm" });
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr;
}
let pipelinePromise = null;
let busy = false;

async function run() {
  if (busy) return;
  busy = true;
  const button = el("sample-run");
  button.disabled = true;
  el("sample-result").classList.add("hidden");
  try {
    say("reading the committed clip");
    const clip = await (await fetch("./sample-clip.json", { cache: "no-store" })).json();
    const bytes = await (await fetch("./" + clip.audio, { cache: "no-store" })).arrayBuffer();
    const sha = await sha256Hex(bytes);
    if (sha !== clip.sha256) {
      throw new Error(`the clip served is not the clip committed: sha256 ${sha.slice(0, 12)} against ${clip.sha256.slice(0, 12)}`);
    }
    say("decoding the audio in this tab");
    const { audio, durationS } = await decode16k(bytes);
    if (!pipelinePromise) pipelinePromise = loadPipeline();
    say("loading whisper-tiny (first use downloads about 40 MB)");
    const asr = await pipelinePromise;
    say("transcribing with whisper-tiny");
    const t0 = performance.now();
    const out = await asr(audio, { chunk_length_s: 30, stride_length_s: 5, task: "transcribe" });
    const decodeMs = performance.now() - t0;
    const hyp = (out && out.text ? out.text : "").trim();
    const refWords = tokens(clip.reference);
    const edits = refWords.length ? editDistance(refWords, tokens(hyp)) : null;
    const wer = refWords.length ? edits / refWords.length : null;

    el("sample-hyp").textContent = hyp || "(the model produced no text for this clip)";
    el("sample-wer").textContent = wer === null ? "needs a reference" : wer.toFixed(4);
    el("sample-words").textContent = wer === null ? "-" : `${edits} / ${refWords.length}`;
    el("sample-decode").textContent = (decodeMs / 1000).toFixed(2) + " s";
    el("sample-audio").textContent = durationS.toFixed(2) + " s";
    el("sample-meta").textContent = `${MODEL.split("/").pop()} · q8 · WebAssembly · ${sha.slice(0, 12)} · measured in this tab just now`;
    el("sample-result").classList.remove("hidden");
    say("done - " + (wer === null ? "no reference to score against" : "WER " + wer.toFixed(4)));
  } catch (err) {
    say("the run did not finish: " + (err && err.message ? err.message : err), true);
  } finally {
    busy = false;
    button.disabled = false;
  }
}

const button = el("sample-run");
if (button) button.addEventListener("click", run);
