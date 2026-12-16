# /video:edit

> [!NOTE]
> Planned. There is no command yet.

Will run the whole edit, from raw footage to finished video.

Part of the [`video` plugin](../../README.md).

## Planned behaviour

1. [Transcribe](../transcribe/README.md) the footage
2. [Cut silences](../cut-silence/README.md) and bad takes
3. Add [motion graphics](../motion-graphics/README.md)
4. Add [sound effects](../sound-effects/README.md)
5. Render once and check the result

Every step writes to one edit plan, so changing one thing doesn't mean starting again. The original footage is never changed.
