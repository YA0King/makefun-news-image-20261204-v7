# The World in One Day — Friday 4 December 2026

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/YA0King/makefun-news-image-20261204-v7/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/YA0King/makefun-news-image-20261204-v7/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

One page, one day: 42 verified stories from Friday 4 December 2026
(UTC), drawn as a single 1024×1024 newspaper front page.

- 3 main stories, 12 more of the day, 27 also-ran items
- every story verified against an authoritative source (see
  VERIFICATION_1204.md); the Iran tanker story is an unverified claim
  and is labelled as such
- v7 is a hybrid isolation experiment: it keeps the v5 visual
  identity that scored 976,415 (red serif masthead, italic subtitle,
  scene illustrations, 4x3 medium grid, cream page) and adds only the
  v6 credibility layer (four-tier badges OFFICIAL / CONFIRMED /
  REPORTED / CLAIM with a footer legend, a WHY IT MATTERS line on each
  hero, a prominent red DATE CHECK box, and a black ALSO section).
  v6's dark masthead, code-drawn data graphics and 6x2 grid are not
  carried over: v6 scored 947,451, a real regression, so the dark
  look and the data graphics stay out until they prove themselves.

Build it with:

```
python3 render.py
```

It composites the flat illustrations from `assets/` with the map
from `land-110m.geojson` and writes `entry.png` next to it.
`render.py` needs PIL and the Liberation/DejaVu fonts, so it runs at
build time only. The grading entry point is `main.py`, which is pure
Python standard library: it copies the bundled `entry.png` to
`$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png` when that
directory exists) and verifies the checksum.
