---
name: transcribe
description: "Transcribe video or audio files (MP4, MOV, MKV, WAV, MP3 and so on) on the user's own machine with OpenAI's open-source Whisper model, giving readable text plus a start and end time for every word. Use it whenever the user wants a transcript, wants to know what is said in their footage or when, or is about to edit a recording by its speech (cutting pauses or bad takes, picking clips, adding captions) and has no transcript yet, even if they never say 'transcribe'. Not for online videos that only have a URL."
argument-hint: "[path to footage]"
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/scripts/transcribe.py" *)
---

# Transcribe footage

Footage passed with the command (blank if none was given): $ARGUMENTS

If no file was given, look for video files in the current folder. Use the only one, or ask which one.

## Run it

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/transcribe.py" "<footage>"
```

Run it in the background for footage over about five minutes. On an Apple GPU it takes roughly a seventh of the footage's length; on a CPU it can take as long as the footage itself, or longer.

The first run downloads the model (1.5 GB). The script says so at the start and does it by itself, so there is no need to check beforehand; pass it on to the user so the wait makes sense. After that nothing needs the internet, and the footage never leaves the machine. The script also checks the footage, its audio tracks and the installed tools, so go straight to running it.

| Option | When |
| --- | --- |
| `--names "Emile, HyperFrames"` | The user mentioned names, brands or jargon. Whisper guesses the spelling otherwise |
| `--language en` | You know the language. It is detected from the first 30 seconds otherwise, which goes wrong on a quiet opening |
| `--audio-track 2` | The output says there are several tracks and the user's microphone is on another one |
| `--model small` | There is no GPU and the user prefers speed to accuracy |
| `--force` | Replaces an existing transcript. The user may have corrected it by hand, so ask first unless they requested a rerun |

If ffmpeg or Whisper is missing, the script prints the install command. Ask before running it, since it installs software on the user's machine.

## What it writes

A folder beside the footage, named after it. The footage itself is never changed.

```
raw.mov
raw-edit/
├── transcript.txt    [0:16.3] There are three things you should know…
└── transcript.json   the same lines, with start, end and probability for every word
```

Each line is one sentence, also split at pauses of a second or more. Where Whisper gave no punctuation, a long stretch keeps Whisper's own line breaks, so a line there may stop mid-sentence.

Times in `transcript.json` are seconds in the original footage. Later editing steps rely on that, so never shift or round them.

Read `transcript.txt` to learn what is said. The JSON is about twenty times longer, so query it for the part you need instead of reading it whole.

## Report back

Read `transcript.txt`, then tell the user in a few lines:

- where the transcript is, and one sentence on what the footage covers
- words that look wrong, judging by the sense of the text as well as the `Unsure of` list. Whisper is often confident about a misspelled name. If names are wrong, offer a rerun with `--names`
- any lines left out because Whisper made them up over silence. They are listed under `dropped` in the JSON, in case one was real but very quiet speech

Don't paste the whole transcript unless the user asked to see it.

Whisper tends to skip "um" and "uh", so don't promise that the transcript has every filler word.
