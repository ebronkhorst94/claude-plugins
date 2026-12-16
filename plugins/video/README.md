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
└── scripts/               shared by every skill
    ├── transcribe.py      footage to transcript
    ├── whisper_gpu.py     runs Whisper on the Mac GPU
    └── tests/
```
