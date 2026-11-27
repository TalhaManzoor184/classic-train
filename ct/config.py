"""Deterministic episode config from a seed. Pure Python (no bpy) so the
render, audio and metadata steps all agree on the same episode."""
import random

FPS = 24
DURATION = 18.0  # seconds
FRAMES = int(FPS * DURATION)

TRACK_STYLES = ["waves", "big_dip", "zigzag", "rollercoaster"]

LIVERIES = {
    # name: (coach body, coach stripe, roof)
    "icf_blue": ((0.05, 0.16, 0.42), (0.85, 0.80, 0.62), (0.35, 0.35, 0.36)),
    "lhb_red": ((0.55, 0.06, 0.05), (0.80, 0.78, 0.74), (0.40, 0.40, 0.42)),
    "rajdhani": ((0.45, 0.04, 0.06), (0.85, 0.70, 0.35), (0.30, 0.30, 0.32)),
    "vintage_green": ((0.06, 0.25, 0.10), (0.85, 0.75, 0.45), (0.25, 0.22, 0.20)),
    "maroon_classic": ((0.30, 0.05, 0.04), (0.90, 0.85, 0.65), (0.22, 0.20, 0.20)),
}

LOCOS = {
    # name: (body, stripe, kind)
    "wdm_red": ((0.60, 0.07, 0.04), (0.90, 0.80, 0.55), "diesel"),
    "wap_blue": ((0.10, 0.25, 0.60), (0.92, 0.92, 0.92), "electric"),
    "steam_black": ((0.03, 0.03, 0.03), (0.70, 0.08, 0.05), "steam"),
    "wdp_orange": ((0.85, 0.35, 0.05), (0.10, 0.10, 0.12), "diesel"),
}

ENVIRONMENTS = {
    # name: ground color, tree density, sun elevation deg, sky strength
    "green_fields": ((0.12, 0.30, 0.06), 1.0, 40, 1.0),
    "desert": ((0.62, 0.45, 0.25), 0.15, 50, 1.1),
    "sunset_plains": ((0.20, 0.25, 0.08), 0.7, 8, 0.7),
    "autumn": ((0.35, 0.28, 0.08), 0.8, 30, 0.9),
}

HOOKS = [
    "Can this train cross? 😱",
    "Bumpy track challenge!",
    "Will it make it? 🚂",
    "Craziest track ever!",
    "Train vs bumpy track",
    "Wait for the end... 😮",
]


def make_config(seed: int) -> dict:
    r = random.Random(seed)
    style = r.choice(TRACK_STYLES)
    loco = r.choice(list(LOCOS))
    # steam locos look best with older coaches
    if LOCOS[loco][2] == "steam":
        livery = r.choice(["vintage_green", "maroon_classic"])
    else:
        livery = r.choice(list(LIVERIES))
    env = r.choice(list(ENVIRONMENTS))
    return {
        "seed": seed,
        "style": style,
        "loco": loco,
        "livery": livery,
        "env": env,
        "n_coaches": r.randint(5, 8),
        "speed": r.uniform(13.0, 17.0),  # m/s
        "amp": r.uniform(0.9, 1.6),       # bump amplitude (m)
        "wavelength": r.uniform(22.0, 34.0),
        "phase": r.uniform(0, 6.283),
        "horn_at": r.choice([0.3, 0.6, 12.4]),
        "hook": r.choice(HOOKS),
        "tree_seed": r.randint(0, 10**6),
    }
