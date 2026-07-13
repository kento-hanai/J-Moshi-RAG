# MoshiRAG Audio Input Investigation

## Confirmed Interfaces

| Path | Input | Output | Intended use |
| --- | --- | --- | --- |
| `moshi.run_inference` | Directory of WAV files | WAV responses and JSON traces | Reproducible offline experiment |
| `/api/chat` | Binary WebSocket, `0x01` + Opus | `0x01` + Opus audio, `0x07` text, `0x09` reference text | Interactive streaming |
| Browser UI | Browser microphone through the WebSocket client | Browser audio playback and text | Manual conversation |

MoshiRAG's Mimi loader is configured for mono 24 kHz audio. Offline inference
uses `sphn.read(..., sample_rate=target_sr)` and averages channels, so it can
resample common WAV inputs. This project still writes mono 24 kHz 16-bit PCM to
make the boundary explicit and easy to inspect.

## Automated Input Decision

Automated input is possible in two ways:

1. Use upstream `python -m moshi.run_inference` for a directory of WAV files.
   This is the preferred evaluation route.
2. Use this project's experimental `RealMoshiRAGAudioClient`, which follows the
   confirmed live WebSocket framing and streams Opus in real time.

The live sender depends on `aiohttp`, `numpy`, and `sphn`. It captures model text
but does not yet save returned Opus audio to WAV. The offline upstream route does
save model audio and is therefore the better first end-to-end experiment.

## Manual Fallback

If the server protocol changes, play `artifacts/moshirag_input_en.wav` into the
browser UI using a user-configured virtual microphone. This repository does not
install drivers or modify operating-system audio settings.
