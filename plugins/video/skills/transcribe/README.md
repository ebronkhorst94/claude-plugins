# /video:transcribe

Turns raw footage into a transcript with a time for every word, using [Whisper](https://github.com/openai/whisper) on your own machine.

Part of the [`video` plugin](../../README.md).

## Requirements

```bash
brew install ffmpeg openai-whisper                  # macOS
apt install ffmpeg && pipx install openai-whisper   # Debian/Ubuntu
```

The first transcription downloads Whisper's `turbo` model (1.5 GB) to `~/.cache/whisper`.

## Use

```
/video:transcribe raw.mov
```

Any format ffmpeg can read works, including audio files. Mention names and jargon in your request ("I'm Emile and I talk about HyperFrames") to get them spelled correctly.

## What you get

A folder beside the footage. The footage itself is never changed.

```
raw-edit/
├── transcript.txt    one sentence per line, with its start time
└── transcript.json   the same lines, with start, end and probability for every word
```

Times in the JSON are seconds in the original footage.

## Speed

Measured on an M5 Pro:

| Footage | Model | Runs on | Time |
| ------- | ----- | ------- | ---- |
| 8:20 YouTube video | `turbo` (default) | GPU | 73s |
| 3:40 synthetic speech | `turbo` (default) | GPU | 20–28s |
| 3:40 synthetic speech | `small` | CPU | 74s |
| 3:40 synthetic speech | `turbo` | CPU | 196s |

Whisper's word timing normally crashes on a Mac GPU. The plugin moves that one step to the CPU, and falls back to the CPU entirely if the GPU run fails.

## Good to know

- Whisper invents text over silence. Lines where the footage is silent are removed and listed under `dropped` in `transcript.json`.
- Whisper often starts a word early, inside the pause before it. Use the audio itself to place exact cuts.
- Whisper often leaves out "um" and "uh".
- Speakers are not told apart.

## Privacy

Footage, audio and transcripts stay on your machine. The only network request is the model download. Claude reads the transcript text to report on it.
