# One Image: A Friendly Robot Trying to Bake Bread

[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/Meledak666/robot-bread/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/Meledak666/robot-bread/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

One original square picture (1024×1024) for the make.fun bounty above:
a tiny, earnest kitchen robot dusted in flour — oversized chef hat,
coral oven mitts, flour handprint on his apron — proudly presenting a
hilariously lopsided sourdough loaf on a tray, one side ballooned into
a dome with a tiny victory flag, the other sagging and drooping over
the tray edge, while he throws a thumbs-up with his free mitt.

`main.py` draws the whole scene procedurally with the pure Python
standard library (signed-distance shapes, anti-aliased edges, soft
shading, hand-rolled PNG writer). No assets, no network, deterministic.

Run it:

```
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=out python3 main.py
```
