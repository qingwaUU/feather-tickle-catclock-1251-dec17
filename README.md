# The Feather Did Nothing

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qingwaUU/feather-tickle-catclock-1251-dec17/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qingwaUU/feather-tickle-catclock-1251-dec17/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

A frantic vintage twin-bell alarm clock — bells shaking, sweat flying,
one foot off the ground — leans in on tiptoe and tickles an impossibly
sleepy orange cat under the nose with an oversized white feather.
The cat, belly up with a paw draped over its eyes and sleep bubbles
rising, remains utterly unbothered. Only one ear twitches.

The picture is caption-free: no text, letters or numerals anywhere
(the clock face carries plain tick dots only). Original characters,
drawn entirely in code — ellipses, capsules, arcs and beziers on a
supersampled canvas, downsampled for clean anti-aliased edges.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png` (set the `ENTRY_PNG`
environment variable to override the output path). Pure Python
standard library only — a small scanline rasterizer with 2x
supersampling anti-aliasing and a hand-written PNG encoder.
