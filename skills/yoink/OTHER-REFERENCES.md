# References that are not web pages

The loop, the board, and the rules stay the same. Only the capture changes.

**Native apps, images, and rendered documents.** Make one PNG per state yourself, named
after the state in lower case with hyphens (`menu-open.png`), at the same size on both
sides. Pass the folder: `yoink ref .yoink/<name> --images <folder>`, then
`yoink lap .yoink/<name> <n> --images <folder>`. The recipe needs only `states`, with
`"scale": 1` unless the images are at a higher density. Noise is taken as zero, so
capture the reference twice and check with `yoink compare a.png b.png`; if they differ,
write the score per state into `noise.json`.

**Motion and video.** Extract frames from both sides at the same timestamps with
ffmpeg, name them `open-000ms.png`, `open-100ms.png`, and pass them as images, one state
per frame. Take duration, delay, and easing from the source when it is reachable.
Otherwise plot position or opacity per frame and fit the curve to it.

**Code and API behaviour.** Record the reference's outputs for a fixed set of inputs,
taken from real use and covering the edge cases, and hold some out. The score is the
share of outputs that differ. Replay the inputs three times for the noise.

**Writing.** Match structure, length, tone, and formatting; diff the text where it is
meant to be identical. Hold out a second sample from the same source to check that the
voice carries over to new content.

For the last two, keep the board's `pieces` and `laps` yourself in the format
`BOARD.md` gives, with `before` and `after` in your own unit, such as "12 of 40 differ".
