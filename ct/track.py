"""Track geometry: centerline x(y), z(y) as functions of distance y."""
import math
import random

import numpy as np

Y_MIN, Y_MAX, STEP = -220.0, 560.0, 0.5
BUMP_START, BUMP_END = 18.0, 330.0
GAUGE = 1.676 / 2  # Indian broad gauge, half
RAIL_TOP = 0.15     # rail top above sleeper top


def _smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


class Track:
    def __init__(self, cfg):
        self.cfg = cfg
        r = random.Random(cfg["seed"] * 7 + 3)
        y = np.arange(Y_MIN, Y_MAX + STEP, STEP)
        env = _smooth(BUMP_START, BUMP_START + 25, y) * (1 - _smooth(BUMP_END - 25, BUMP_END, y))
        A, L, ph = cfg["amp"], cfg["wavelength"], cfg["phase"]
        style = cfg["style"]
        z = np.zeros_like(y)
        x = np.zeros_like(y)
        if style == "waves":
            z = A * np.sin(2 * math.pi * y / L + ph) + 0.35 * A * np.sin(2 * math.pi * y / (L * 0.43) + 1.3 * ph)
        elif style == "rollercoaster":
            z = 1.6 * A * np.sin(2 * math.pi * y / (L * 1.6) + ph) + 0.4 * A * np.sin(2 * math.pi * y / (L * 0.5))
        elif style == "zigzag":
            z = 0.7 * A * np.sin(2 * math.pi * y / L + ph)
            x = 1.4 * np.sin(2 * math.pi * y / (L * 1.3) + ph * 0.7)
        elif style == "big_dip":
            z = 0.45 * A * np.sin(2 * math.pi * y / (L * 0.6) + ph)
            for c in (r.uniform(90, 130), r.uniform(200, 260)):
                z -= 2.2 * A * np.exp(-((y - c) / 14.0) ** 2)
        z = z * env
        # small random jitter for "broken track" feel
        jit = np.convolve(np.array([r.gauss(0, 1) for _ in y]), np.ones(9) / 9, mode="same")
        z = z + 0.12 * jit * env
        z = z + 1.0  # embankment height above ground
        self.y, self.z, self.x = y, z, x * env
        self.ground = float(min(0.0, self.z.min() - 0.6))

    def zx(self, yy):
        return float(np.interp(yy, self.y, self.z)), float(np.interp(yy, self.y, self.x))
