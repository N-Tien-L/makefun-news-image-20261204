# World News — 4 December 2026

[![make.fun bounty](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![Rank](https://make.fun/badge/news-image-20261204/N-Tien-L/makefun-news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![Reward](https://make.fun/badge/news-image-20261204/N-Tien-L/makefun-news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

Entry for the [make.fun — Sum up 4 December's world news in one image](https://make.fun/bounty/news-image-20261204) bounty.

## Summary
A 1024×1024 broadsheet for **Friday 4 December 2026**: a drawn world map (Natural Earth outlines) with on-map labels, a lead banner (Russia's third straight day of daylight strikes on Kyiv), a 12-story grid colour-coded by continent, and an "also today" ticker. It covers 22 stories across all six continents, with unverified claims attributed to their source.

## Rebuild the image
`tools/build_entry.py` draws the whole image with Pillow. It needs the Natural Earth 110m countries GeoJSON (public domain), which is not committed:
```sh
curl -sSLo ne110.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson
python tools/build_entry.py ne110.geojson entry.png
```

## Run Locally
```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
```
