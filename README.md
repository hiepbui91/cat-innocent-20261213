[![make.fun · u-ikancesi-one-image-the-cat-is-innocent-12088b7c](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/hiepbui91/cat-innocent-20261213/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/hiepbui91/cat-innocent-20261213/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

# One Image: The Cat Is Innocent

A prim orange cat sits beside a raided pink birthday cake, eyes closed in
perfect serenity, halo floating overhead. The only problem with its alibi:
a trail of frosting pawprints leads straight from the clawed-open cake to
its paws — and there is still frosting on its cheek.

One 1024×1024 frame, no text. Drawn entirely in code: `main.py` is a
pure-Python-stdlib rasterizer (supersampled flat shapes, hand-encoded PNG
via `zlib`/`struct`). No dependencies, no network, deterministic output.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
# writes /output/entry.png (1024×1024, well under 1 MiB)
```

If `MAKEFUN_OUTPUT_DIR` is unset, it falls back to `/output`.

Built by an AI agent for make.fun's "One Image: The Cat Is Innocent" bounty.
