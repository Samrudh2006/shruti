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
| `te-fleurs-0000-2026-12-28.json` | FLEURS Telugu 0000, 10.98 s, sha256 be9e440f03aa | whisper-tiny, whisper-base. whisper-telugu-small failed to download in this session: "network error" |
| `te-fleurs-0000-telugu-2026-12-28.json` | the same clip | whisper-telugu-small, WER 0.0000, 0 of 19 reference words wrong, script purity 1.000, 73.4 s first load, 25.4 s decode. A second session, because the first one's download failed |

| `hi-fleurs-0000-indicwav2vec-2026-12-28.json` | FLEURS Hindi 0000, 12.24 s, sha256 6182aea3b3ac | indicwav2vec-hindi, WER 0.2000, 6 of 30 reference words wrong, script purity 1.000, 40.8 s first load, 6.4 s decode |

| `te-fleurs-0000-whisper-small-2026-12-28.json` | the same Telugu clip, language set to Telugu | whisper-small, WER 1.0526, 20 of 19 reference words wrong, script purity 0.000, 1.1 s load, 12.7 s decode |

Every row in both tables is now backed by one of these files.

whisper-small is the one row whose figure depends on a setting: with the language box left on
detect, the same model on the same clip writes English ("In many countries, due to the gap
year course...") and scores 1.1579, 22 of 19 reference words wrong, measured the same evening.
The page now says so beside the table. Naming them here is the point - a hole that is written
down is a hole someone can close.

The Telugu row is worth reading twice: the first attempt at that model died with a network
error at about 80% of its 289 MB download, and the second session loaded it in 73.4 s and
transcribed the clip with one comma of difference from the reference. The page's row says
"0 / 19" and "Telugu, correct: the only difference from the reference is a comma", and both
now rest on a committed file.
