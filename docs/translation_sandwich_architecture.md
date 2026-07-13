# Translation Sandwich Architecture

## Architecture

```text
Japanese speech
  -> Japanese ASR
  -> Japanese-to-English translation
  -> English TTS
  -> English MoshiRAG
  -> English ASR
  -> English-to-Japanese translation
  -> Japanese TTS
```

ASR converts speech to text, translation crosses the language boundary, and TTS
returns text to the audio interface expected by the next component. Each role is
an adapter so models and APIs can be changed independently.

## Why Start With Files

A WAV boundary makes every intermediate result repeatable. It allows ASR errors,
translation changes, TTS format, and MoshiRAG behavior to be measured separately
before network timing and simultaneous speech are introduced. The first MVP ends
at an English 24 kHz mono PCM WAV.

## Real-Time Extension

Real-time operation requires streaming ASR hypotheses, incremental translation,
streaming TTS, buffering, interruption handling, and one persistent MoshiRAG
WebSocket. A scheduler must decide when a partial translation is stable enough
to speak. This is substantially different from merely processing shorter WAVs.

## Research Risks

- An ASR error can be preserved or amplified by translation and TTS.
- Turn-based translation removes MoshiRAG's original full-duplex character and
  increases response delay.
- Translation can weaken emotional intensity, politeness, hesitation, and other
  cues important in psychological support dialogue.
- External ASR or translation APIs may receive sensitive speech or transcripts.
  Consent, retention policy, regional processing, and masking must be reviewed
  before participant experiments.
- The translated English voice is not the original speaker's voice. Voice
  identity preservation is outside this MVP.

## Future Direction

A Hibiki-style simultaneous speech translation model could eventually replace
the ASR/translation/TTS chain and reduce delay. It would still need evaluation
for Japanese quality, emotional preservation, interruption behavior, and GPU
cost before replacing the file-based baseline.
