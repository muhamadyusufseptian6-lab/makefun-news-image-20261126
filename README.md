# The World in One Day — 26 November 2026

[![news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/c/news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/muhamadyusufseptian6-lab/makefun-news-image-20261126/rank.svg)](https://make.fun/c/news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/muhamadyusufseptian6-lab/makefun-news-image-20261126/reward.svg)](https://make.fun/c/news-image-20261126)

One image that sums up Thursday 26 November 2026: a hand-drawn newspaper
front page, "THE WORLD IN ONE DAY". The lead story is Trump's new tariffs
on 14 trading partners (up to 20% on the EU, China and India); the six cards
below it cover Gaza, Kyiv, the Gulf, North Korea, Egypt and America — plus a
footer ticker of the day's smaller stories. Every story is a real event
reported on 26 November 2026.

## How it is made

`main.py` is pure Python 3.13 standard library — no PIL, no network, no
files read. It contains a tiny rasterizer, a hand-drawn 5x7 bitmap font, six
little code-drawn icons (burst, missile, oil derrick, atom, tanker, balloon)
and a small zlib PNG encoder. Running it twice writes byte-identical PNGs.

## Run

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Writes `out/entry.png` (1024x1024 PNG, well under 1 MiB).

## Test

```sh
python3 test_entry.py
```

Checks stdlib-only imports, determinism across two runs, and the kit gate:
whole PNG, 1024x1024, at most 1 MiB.

## Referral

Built with make.fun — try it with referral code `515temp1`.
