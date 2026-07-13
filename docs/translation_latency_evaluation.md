# Translation Latency Evaluation

## Measurements

The file pipeline records:

- `asr_seconds`
- `translation_seconds`
- `tts_seconds`
- `total_seconds`

Use the same input WAV for every provider comparison. Run at least five warm
trials after a separate cold-start trial, because the first real call may include
model initialization or network setup. Report median and maximum latency as well
as output duration.

## Suggested Table

| ASR | Translation | TTS | ASR s | Translation s | TTS s | Total s |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| mock | mock | mock | | | | |
| faster-whisper | OpenAI-compatible | system | | | | |

Do not record API keys or full participant utterances in benchmark logs. Use a
fixed, consent-free synthetic test sentence and store only timing values and a
random run identifier by default.
