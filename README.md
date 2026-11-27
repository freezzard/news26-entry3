# The World in One Day — Thursday 26 November 2026

[![make.fun](https://make.fun/badge.svg)](https://make.fun/c/news-image-20261126)

Entry 3 for the make.fun competition
[news-image-20261126](https://make.fun/c/news-image-20261126):
one image summing up the world's news of Thursday 26 November 2026.

## The image

A dense one-day digest in the winning style: a large dated masthead,
a day-in-numbers strip, three hero stories, twelve pictured cards, a
pinned world map with region and field tallies, and twenty-one numbered
briefs — 36 stories in all, every one from Thursday 26 November 2026.

Each scene is drawn from code with layered detail: gradient skies, lit
windows, figures, weather, smoke and flame, so the picture carries far
more visual information than a flat layout. The file is a 1024x1024 PNG
under 1 MiB.

## How it is built

`paint.py` (Python 3 + Pillow, build time only) draws `entry.png`
deterministically — same bytes on every run, no network, no clock.

`main.ts` (Node 22, standard library only) is the submitted program: it
validates `entry.png` (PNG signature, 1024x1024 IHDR, 8-bit truecolour,
every chunk CRC, IDAT payload present, IEND last, at most 1 MiB),
copies it to `/output/entry.png`, and prints its SHA-256.

## Run

```sh
python3 paint.py            # redraw entry.png (deterministic)
MAKEFUN_OUTPUT_DIR=out node main.ts   # validate + write out/entry.png
```
