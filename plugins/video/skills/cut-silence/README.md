# /video:cut-silence

> [!NOTE]
> Planned. There is no command yet.

Will remove pauses, false starts and repeated takes, so the footage feels tight without sounding rushed.

Part of the [`video` plugin](../../README.md).

## Planned behaviour

- Shortens long pauses and leaves the ones that are there for effect
- Uses the [transcript](../transcribe/README.md) to find false starts and repeated takes, keeping the last good take
- Places cuts using the audio, because Whisper's word times can start early
- Never clips a word or changes the original footage

## Needs

A transcript from `/video:transcribe`.
