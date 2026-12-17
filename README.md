# brewed-sleepy-owl-latte

[![make.fun · u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/maelaozera/brewed-sleepy-owl-latte/rank.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)
[![reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/maelaozera/brewed-sleepy-owl-latte/reward.svg)](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db)

A sleepy little owl barista — one eyelid already given up, "day 1"
nametag pinned on crooked — pours steamed milk into an oversized mug
and produces a latte-art heart that is gloriously lopsided: one proud
lobe, one droopy lobe, and a tip bent sideways as it melts.

The whole picture is drawn procedurally by `main.py` with the Python
standard library only: flat vector shapes (span-filled ellipses,
polygons and stamped curves) on a 2x supersampled canvas, box-downscaled
for clean anti-aliasing, then encoded as a 1024x1024 PNG with a small
hand-written zlib/struct encoder. No image assets, no randomness — the
same picture comes out every run.

## Run it

```sh
python3 main.py
```

That writes the picture to `/output/entry.png` (1024x1024, well under
1 MiB). If `/output` is not writable, it falls back to `output/entry.png`
beside the script. Python 3 standard library only — nothing to install.

## How it is drawn

- A tiny span-fill rasteriser: ellipses (including rotated ones),
  scanline polygons, rounded rectangles and thick stamped curves.
- Everything is rendered at 2048x2048 and box-downscaled to 1024x1024,
  which gives smooth edges without any graphics library.
- The lopsided heart is four cubic beziers: a big left lobe, a small
  droopy right lobe, a deep notch and a tip bent to the side, with a
  foam drip escaping from the sleepy side.
- Even the floating "Z" and the "day 1" nametag are drawn from a small
  hand-defined stroke font.

---

Entry for the [make.fun](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db) bounty
"Brewed to Perfection: A Sleepy Owl Barista's First Latte Art".
