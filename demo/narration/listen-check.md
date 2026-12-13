# Narration listen-check (2026-12-13)

The final audio track of each video was extracted and transcribed with ElevenLabs Scribe (`eleven_scribe_v1`), then
compared word by word with `script.json` (lower-cased, punctuation removed).

| Video | Duration | Loudness | Script words | Transcript words | Match ratio |
|---|---|---|---|---|---|
| demo/demo-x.mp4 | 139.4 s | -16.2 LUFS, true peak -3.6 dBFS | 337 | 336 | 0.951 |
| demo/demo-v6.mp4 | 257.7 s | -16.3 LUFS, true peak -3.4 dBFS | 640 | 640 | 0.969 |

Every difference is transcription formatting, not a spoken error: "cross-walk" → "crosswalk", "rulebook" → "rule book",
"U.S." → "US", spelled-out numbers written as digits ("six point two" → "6.2"), "one hundred twenty-eight" heard as
"one hundred and twenty-eight", and "Grok" spelled "Groq" by the transcriber. "Powered by SubQ" is heard twice in each
(title and close). No mention of the earlier ~2M-token corpus or any internal project name.

Transcripts: `transcript-x.txt`, `transcript-v6.txt`. Voice: ElevenLabs premade "Brian" (stock; no clone of Rodney's
voice exists in the workspace).
