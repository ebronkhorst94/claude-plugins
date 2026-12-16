# video

Video editing for talking-head footage, in Claude Code.

| Skill | What it does | Status |
| ----- | ------------ | ------ |
| [`/video:transcribe`](skills/transcribe/README.md) | Turns raw footage into a transcript with a time for every word, on your own machine | Available |
| [`/video:cut-silence`](skills/cut-silence/README.md) | Removes pauses, false starts and repeated takes | Planned |
| [`/video:motion-graphics`](skills/motion-graphics/README.md) | Adds titles, callouts and lower thirds | Planned |
| [`/video:sound-effects`](skills/sound-effects/README.md) | Adds sounds to cuts and graphics | Planned |
| [`/video:edit`](skills/edit/README.md) | Runs the whole edit, from raw footage to finished video | Planned |

Each skill has its own README. Planned skills have no command yet.

## Install

```
/plugin marketplace add ebronkhorst94/claude-plugins
/plugin install video@ebronkhorst94
```

Then install the tools listed under [requirements](skills/transcribe/README.md#requirements).

## Layout

```
plugins/video/
├── .claude-plugin/plugin.json
├── skills/<skill>/        one folder per skill, each with a README
└── scripts/
    ├── transcribe.py          the /video:transcribe command: each step, in order
    ├── video_edit/            building blocks shared by every skill
    │   ├── tools.py           checks ffmpeg and Whisper are installed
    │   ├── footage.py         reads footage and extracts its audio
    │   ├── whisper_cli.py     runs Whisper
    │   ├── whisper_gpu.py     lets Whisper use the Mac GPU
    │   ├── silence.py         drops text invented over silence
    │   ├── sentences.py       one sentence per line
    │   ├── transcript.py      words, lines and the saved files
    │   ├── report.py          the summary Claude relays
    │   └── errors.py          problems shown to the user as they are
    └── tests/                 test files named after the modules they cover
```
