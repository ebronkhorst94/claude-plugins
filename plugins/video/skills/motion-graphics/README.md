# /video:motion-graphics

> [!NOTE]
> Planned. There is no command yet.

Will add titles, callouts and lower thirds where they help the viewer follow along.

Part of the [`video` plugin](../../README.md).

## Planned behaviour

- Uses the [transcript](../transcribe/README.md) to choose the moments, and adds a graphic only where it tells the viewer something
- Keeps graphics off the speaker's face
- Times graphics against the original footage, so changing a cut doesn't shift them

## Needs

A transcript from `/video:transcribe`, and the cuts from `/video:cut-silence` if there are any.
