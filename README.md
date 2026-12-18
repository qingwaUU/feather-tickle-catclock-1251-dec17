# Clear!

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) [![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qingwaUU/feather-tickle-catclock-1251-dec17/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3) [![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/qingwaUU/feather-tickle-catclock-1251-dec17/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

One image, one joke: the world's most useless alarm clock has given
up on ringing, shouting and feather-tickling, and gone full
emergency medicine. It stands on the bed leaning its whole body into
two defibrillator paddles pressed on the cat's exposed belly, bells
shaking, face screaming with effort, sweat flying, lightning
crackling from the plates and the cat's orange fur puffed up with
static. The cat, flat on its back in the deepest sleep imaginable —
eyes serenely closed, tongue lolling, paws curled, sleep bubbles
drifting up — does not stir. Maximum frantic effort against total
blissful refusal, readable at a glance, with no lettering anywhere:
every detail is drawn shape, so nothing can garble.

## How it is made

Pure Python standard library only — no Pillow, no numpy. `main.py`
contains a small hand-written rasteriser (scanline polygons and
ellipses, capsules, bezier strokes, spiky static-fur silhouettes,
feathered alpha shading) that draws the scene at 2048x2048,
box-downsamples it to 1024x1024 for anti-aliasing, and encodes the
PNG itself with `zlib` and `struct`. The render is fully
deterministic: every run produces byte-identical output in a few
seconds.

## Run

```bash
python3 main.py
```

Writes `/output/entry.png` — a 1024x1024 PNG, well under 1 MiB.

## License

MIT — see [LICENSE](LICENSE).
