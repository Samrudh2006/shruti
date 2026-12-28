# Browser measurements behind the console's tables

The console measures models in the visitor's own tab. Until 2026-12-28 those numbers lived
only in the page's hand-written tables and in prose: the CLI's runs are committed under
`runs/`, and the browser's were not. A cell could be mistyped and nothing would notice.

Each file here is the console's own export, unedited, taken from
<https://samrudh2006.github.io/shruti/console.html> by pressing "Copy the comparison as
JSON". It carries the audio's sha256, the reference text the rows were scored against, the
runtime string, and every row as measured, so any rate in it can be re-derived.

`scripts/check_console_claims.py` holds the page's table to these files: a row whose model
appears in an export must agree with it on word error rate, wrong words, and script purity.
Decode times are not compared across sessions - they belong to the machine and the moment,
which is what the page says about them.

| file | clip | models covered |
| --- | --- | --- |
| `te-fleurs-0000-2026-12-28.json` | FLEURS Telugu 0000, 10.98 s, sha256 be9e440f03aa | whisper-tiny, whisper-base (whisper-telugu-small failed to download: "network error") |

Rows on the page with no export behind them yet: whisper-small on the Telugu clip,
whisper-telugu-small on the Telugu clip, and indicwav2vec-hindi on the Hindi clip. Naming
them here is the point - a hole that is written down is a hole someone can close.
