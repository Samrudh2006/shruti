import re, io, sys

p = "/workspace/shruti/docs/console.html"
s = open(p, encoding="utf-8").read()

# 1. compare table header: add the denominator column
old_head = "<thead><tr><th>model</th><th>transcript</th><th>WER</th><th>script purity</th><th>decode</th><th>RTF</th><th>first text</th></tr></thead>"
new_head = "<thead><tr><th>model</th><th>transcript</th><th>WER</th><th>wrong / words</th><th>script purity</th><th>decode</th><th>RTF</th><th>first text</th></tr></thead>"
assert s.count(old_head) == 1, "thead anchor"
s = s.replace(old_head, new_head)

# 2. compare row: add the denominator cell after WER
old_cell = '  cell(r && r.wer !== null ? r.wer.toFixed(4) : "needs a reference", "n");\n  cell(r && r.sp !== null ? r.sp.toFixed(3) : "pick a language", "n");'
new_cell = '  cell(r && r.wer !== null ? r.wer.toFixed(4) : "needs a reference", "n");\n  cell(r && r.wer !== null ? `${r.edits} / ${r.refWords}` : "-", "n");\n  cell(r && r.sp !== null ? r.sp.toFixed(3) : "pick a language", "n");'
assert s.count(old_cell) == 1, "compare cell anchor"
s = s.replace(old_cell, new_cell)

# 3. session rendering: keep rows, render table + aggregate
start = s.index("function addSessionRow(r) {")
end = s.index("function addSessionRowFromMeasure(m) {")
tail_end = s.index("\n}\n", s.index("stt: { wall_ms: m.decodeMs", end)) + 3
new_block = '''const sessionRows = [];
function addSessionRow(r) {
  sessionRows.push(r);
  renderSession();
}
function renderSession() {
  const tbody = $("session-rows");
  tbody.innerHTML = "";
  for (const r of sessionRows) {
    const tr = document.createElement("tr");
    const cell = (t, cls) => { const td = document.createElement("td"); if (cls) td.className = cls; td.textContent = t; tr.appendChild(td); };
    cell((r.audio.name || "clip") + " \\u00b7 " + r.audio.sha256.slice(0, 8) + " \\u00b7 " + r.audio.duration_s.toFixed(2) + " s");
    cell(r.engine.model.split("/").pop(), "n");
    cell(r.engine.wasm_build, "n");
    cell(r.wer === null ? "needs a reference" : r.wer.toFixed(4), "n");
    cell(r.wer === null ? "-" : r.edits + " / " + r.refWords, "n");
    cell((r.stt.wall_ms / 1000).toFixed(2) + " s", "n");
    cell(r.stt.rtf.toFixed(3), "n");
    tbody.appendChild(tr);
  }
  /* the aggregate: sum of wrong words over sum of reference words. A word error
     rate with a denominator instead of one clip's fraction. */
  const agg = new Map();
  for (const r of sessionRows) {
    if (r.wer === null || !r.refWords) continue;
    const key = r.engine.model + "|" + r.engine.wasm_build;
    const a = agg.get(key) || { model: r.engine.model.split("/").pop(), build: r.engine.wasm_build, clips: 0, words: 0, edits: 0 };
    a.clips += 1; a.words += r.refWords; a.edits += r.edits;
    agg.set(key, a);
  }
  const at = $("session-agg");
  at.innerHTML = "";
  for (const a of agg.values()) {
    const tr = document.createElement("tr");
    const cell = (t, cls) => { const td = document.createElement("td"); if (cls) td.className = cls; td.textContent = t; tr.appendChild(td); };
    cell(a.model, "n");
    cell(a.build, "n");
    cell(String(a.clips), "n");
    cell(String(a.words), "n");
    cell(String(a.edits), "n");
    cell((a.edits / a.words).toFixed(4) + (a.clips === 1 ? " (one clip)" : ""), "n");
    at.appendChild(tr);
  }
  $("session").classList.remove("hidden");
}
function addSessionRowFromMeasure(m) {
  addSessionRow({
    audio: { name: state.name, sha256: state.sha, duration_s: Number(state.durationS.toFixed(3)) },
    engine: { model: m.modelId, wasm_build: state.wasmBuild },
    wer: m.wer,
    edits: m.edits,
    refWords: m.refWords,
    stt: { wall_ms: m.decodeMs, rtf: m.decodeMs / 1000 / state.durationS },
  });
}
'''
s = s[:start] + new_block + s[tail_end:]

# 4. measure(): return the denominator with the rate
old_ret = '''  return {
    modelId, hyp, ref, lang, loadMs, decodeMs, firstTokenMs,
    wer: ref ? wer(ref, hyp) : null,'''
new_ret = '''  const refWords = ref ? tokens(ref).length : 0;
  const w = ref ? wer(ref, hyp) : null;
  return {
    modelId, hyp, ref, lang, loadMs, decodeMs, firstTokenMs, refWords,
    edits: w === null ? null : Math.round(w * refWords),
    wer: w,'''
assert s.count(old_ret) == 1, "measure return anchor"
s = s.replace(old_ret, new_ret)

# 5. single-run result row: state the denominator too
old_row = '    row("word error rate", w === null ? "needs a reference" : w.toFixed(4), "Levenshtein over normalised words, against the text you typed");'
new_row = '    row("word error rate", w === null ? "needs a reference" : w.toFixed(4) + " (" + Math.round(w * tokens(ref).length) + " of " + tokens(ref).length + " reference words)", "Levenshtein over normalised words, against the text you typed");'
assert s.count(old_row) == 1, "wer row anchor"
s = s.replace(old_row, new_row)

open(p, "w", encoding="utf-8").write(s)
print("console.html rewritten")
