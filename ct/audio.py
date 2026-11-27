"""Procedural train soundtrack: rumble + rail clacks + two-tone horn.
Pure numpy, no external samples (no copyright issues)."""
import wave

import numpy as np

from . import config as C

SR = 44100


def _lowpass(x, a):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):  # simple one-pole; fine for 18 s
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def _onepole(x, a):
    # vectorised-ish one-pole via scipy-free recursion in chunks
    try:
        from scipy.signal import lfilter
        return lfilter([a], [1, a - 1], x)
    except ImportError:
        return _lowpass(x, a)


def _shot_gain(t):
    """Loudness follows the camera: close in shot 1, distant in shot 2,
    building up to a loud pass-by in shot 3."""
    g = np.where(t < 6, 0.8, np.where(t < 12, 0.45, 0.35 + 0.65 * np.clip((t - 12) / 4.0, 0, 1)))
    return g


def make_audio(cfg, path):
    rng = np.random.default_rng(cfg["seed"])
    n = int(SR * C.DURATION)
    t = np.arange(n) / SR
    out = np.zeros(n)

    # engine / wheel rumble
    noise = rng.standard_normal(n)
    rumble = _onepole(noise, 0.02)
    rumble /= np.abs(rumble).max() + 1e-9
    hum = 0.25 * np.sin(2 * np.pi * 48 * t) + 0.12 * np.sin(2 * np.pi * 96 * t)
    out += (0.55 * rumble + hum) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * t))

    # rail joint clacks: "ta-tak ... ta-tak"
    period = 13.0 / cfg["speed"]
    click_len = int(0.06 * SR)
    env = np.exp(-np.linspace(0, 9, click_len))
    burst = _onepole(rng.standard_normal(click_len), 0.25) * env
    burst /= np.abs(burst).max()
    tt = 0.1
    while tt < C.DURATION - 0.2:
        for dt in (0.0, 0.11, period * 0.45, period * 0.45 + 0.11):
            i = int((tt + dt) * SR)
            if i + click_len < n:
                out[i:i + click_len] += 0.9 * burst * rng.uniform(0.7, 1.0)
        tt += period

    out *= _shot_gain(t)

    # horn(s)
    def horn(start, dur):
        i0, i1 = int(start * SR), min(n, int((start + dur) * SR))
        th = t[i0:i1] - start
        e = np.clip(th / 0.08, 0, 1) * np.clip((dur - th) / 0.25, 0, 1)
        sig = np.zeros_like(th)
        for f in (311.0, 370.0, 466.0):
            ph = 2 * np.pi * f * th + 0.3 * np.sin(2 * np.pi * 5 * th)
            sig += np.sign(np.sin(ph)) * 0.25 + np.sin(ph) * 0.4
        out[i0:i1] += 0.55 * sig * e

    horn(cfg["horn_at"], 1.8)
    horn(14.6, 2.2)

    out /= np.abs(out).max() + 1e-9
    pcm = (out * 0.89 * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(stereo.tobytes())
