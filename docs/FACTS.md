# The figures this repository publishes

Every number below is computed from a run file in `runs/`, by
`python3 scripts/render_facts.py --write`. Nothing here is typed by hand:
`--check` re-derives this file from the runs and fails when the two disagree, so a
figure and the run behind it cannot drift apart.

A rate is one number in two forms. The fraction is what the harness computes and
what the run stores; the percentage is that fraction times 100, rounded to one
decimal for reading. Both appear on the same row, so a citation cannot quote a
form this file does not support.

Latency is two figures, and they measure different things. **Turn latency** is
what a person waits: the median time to finalise the transcript plus the median
time to the first synthesised audio. The **latency budget** is the constant the
composite divides by. One is measured on the machine named in the run; the other
is a weight in a formula.


## faster-whisper:tiny on cm-bn-en, 12 clips

- run file: `runs/cm-tiny.json`, id `faster-whisper:tiny__+mms:bn__cm-bn-en`, created 2026-12-24T07:30:16Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite cm-bn-en --n 12 --out data
  shruti run --suite cm-bn-en --stt faster-whisper:tiny --tts mms:bn --data data --out runs/cm-tiny.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 100.0% | 1.0000 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 101.7% | 1.0167 | the mean over the same 12 clips; 95% CI 94.7%-109.5%, percentile bootstrap over the clips |
| mean character error rate | 90.3% | 0.9034 | the same clips at character level |
| turn latency | 8,391 ms | 8391.1 ms | what a person waits (median STT finalise 3,356 ms plus median TTS synthesis to first audio 5,035 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:base on fleurs-en, 12 clips

- run file: `runs/en-base.json`, id `faster-whisper:base__+mms:en__fleurs-en`, created 2026-12-24T07:28:18Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-en --n 12 --out data
  shruti run --suite fleurs-en --stt faster-whisper:base --tts mms:en --data data --out runs/en-base.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 1.8% | 0.0179 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 10.4% | 0.1042 | the mean over the same 12 clips; 95% CI 1.9%-24.3%, percentile bootstrap over the clips |
| mean character error rate | 5.4% | 0.0538 | the same clips at character level |
| turn latency | 2,161 ms | 2161.4 ms | what a person waits (median STT finalise 763 ms plus median TTS synthesis to first audio 1,398 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 21.9 | 21.93 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:tiny on fleurs-en, 12 clips

- run file: `runs/en-tiny.json`, id `faster-whisper:tiny__+mms:en__fleurs-en`, created 2026-12-24T07:27:46Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-en --n 12 --out data
  shruti run --suite fleurs-en --stt faster-whisper:tiny --tts mms:en --data data --out runs/en-tiny.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 6.9% | 0.0690 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 16.0% | 0.1602 | the mean over the same 12 clips; 95% CI 5.3%-31.9%, percentile bootstrap over the clips |
| mean character error rate | 6.5% | 0.0649 | the same clips at character level |
| turn latency | 1,782 ms | 1782.1 ms | what a person waits (median STT finalise 435 ms plus median TTS synthesis to first audio 1,347 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 24.0 | 24.03 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:base on fleurs-hi, 12 clips

- run file: `runs/hi-base.json`, id `faster-whisper:base__+mms:hi__fleurs-hi`, created 2026-12-24T07:27:20Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-hi --n 12 --out data
  shruti run --suite fleurs-hi --stt faster-whisper:base --tts mms:hi --data data --out runs/hi-base.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 102.2% | 1.0217 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 106.8% | 1.0677 | the mean over the same 12 clips; 95% CI 102.5%-111.9%, percentile bootstrap over the clips |
| mean character error rate | 107.3% | 1.0731 | the same clips at character level |
| turn latency | 4,048 ms | 4048.2 ms | what a person waits (median STT finalise 956 ms plus median TTS synthesis to first audio 3,092 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:tiny on fleurs-hi, 12 clips

- run file: `runs/hi-tiny.json`, id `faster-whisper:tiny__+mms:hi__fleurs-hi`, created 2026-12-24T07:25:42Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-hi --n 12 --out data
  shruti run --suite fleurs-hi --stt faster-whisper:tiny --tts mms:hi --data data --out runs/hi-tiny.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 100.0% | 1.0000 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 102.7% | 1.0265 | the mean over the same 12 clips; 95% CI 99.3%-107.8%, percentile bootstrap over the clips |
| mean character error rate | 111.5% | 1.1151 | the same clips at character level |
| turn latency | 7,025 ms | 7024.6 ms | what a person waits (median STT finalise 3,871 ms plus median TTS synthesis to first audio 3,154 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:base on fleurs-te, 5 clips

- run file: `runs/te-base-reps5.json`, id `faster-whisper:base__+mms:te__fleurs-te`, created 2026-12-24T07:35:54Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-te --n 5 --out data
  shruti run --suite fleurs-te --stt faster-whisper:base --tts mms:te --data data --out runs/te-base-reps5.json --limit 5 --reps 5 --warmup 1 --probe 0 --tts-clips 3 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 100.0% | 1.0000 | the median over the 5 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 118.2% | 1.1825 | the mean over the same 5 clips; 95% CI 100.0%-141.4%, percentile bootstrap over the clips |
| mean character error rate | 100.4% | 1.0040 | the same clips at character level |
| turn latency | 11,863 ms | 11862.8 ms | what a person waits (median STT finalise 9,107 ms plus median TTS synthesis to first audio 2,756 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:base on fleurs-te, 12 clips

- run file: `runs/te-base.json`, id `faster-whisper:base__+mms:te__fleurs-te`, created 2026-12-24T07:24:04Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-te --n 12 --out data
  shruti run --suite fleurs-te --stt faster-whisper:base --tts mms:te --data data --out runs/te-base.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 134.5% | 1.3452 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 136.9% | 1.3688 | the mean over the same 12 clips; 95% CI 118.4%-157.9%, percentile bootstrap over the clips |
| mean character error rate | 100.6% | 1.0059 | the same clips at character level |
| turn latency | 8,006 ms | 8005.9 ms | what a person waits (median STT finalise 5,372 ms plus median TTS synthesis to first audio 2,634 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |

## faster-whisper:tiny on fleurs-te, 12 clips

- run file: `runs/te-tiny.json`, id `faster-whisper:tiny__+mms:te__fleurs-te`, created 2026-12-24T07:21:28Z
- machine: AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB, no GPU, fingerprint `sha256:aa41bddc04dec5c1`
- reproduce:

  ```
  shruti fetch --suite fleurs-te --n 12 --out data
  shruti run --suite fleurs-te --stt faster-whisper:tiny --tts mms:te --data data --out runs/te-tiny.json --limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6 --budget 800 --beam 1
  ```

| figure | value | stored in the run | what it measures |
| --- | ---: | ---: | --- |
| median word error rate | 100.0% | 1.0000 | the median over the 12 clips of that clip's own word error rate, wrong words divided by reference words |
| mean word error rate | 127.0% | 1.2701 | the mean over the same 12 clips; 95% CI 105.3%-159.5%, percentile bootstrap over the clips |
| mean character error rate | 101.6% | 1.0157 | the same clips at character level |
| turn latency | 8,187 ms | 8186.8 ms | what a person waits (median STT finalise 5,446 ms plus median TTS synthesis to first audio 2,741 ms); not first text, not full decode |
| latency budget | 800 ms | 800.0 ms | the constant in VTS = 100 x quality x 800/(800 + turn_ms); a weight in a formula, not a measurement |
| VTS | 0.0 | 0.00 | the composite: 100 x quality x 800/(800 + turn_ms), quality the geometric mean of STT quality and round-trip quality |
