"""Render frames for one episode.

  python render.py --seed 20261127 --start 1 --end 432 --out frames/
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402

from ct import config as C  # noqa: E402
from ct import scene  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=C.FRAMES)
    ap.add_argument("--step", type=int, default=1, help="render every Nth frame (previews)")
    ap.add_argument("--out", default="frames")
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--height", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--save-blend", default="")
    a = ap.parse_args()

    cfg = C.make_config(a.seed)
    print(json.dumps(cfg, ensure_ascii=False))
    scene.build(cfg, (a.width, a.height), a.samples)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    os.makedirs(a.out, exist_ok=True)
    sc = bpy.context.scene
    t0 = time.time()
    for f in range(a.start, min(a.end, C.FRAMES) + 1, a.step):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(os.path.abspath(a.out), f"f_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"frame {f} done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
