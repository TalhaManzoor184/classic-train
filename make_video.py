"""Turn rendered frames into the final Short (1080x1920 mp4) + metadata.json.

  python make_video.py --seed 20261127 --frames frames --out out
"""
import argparse
import json
import os
import re
import subprocess

from ct import config as C
from ct.audio import make_audio

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
]

STYLE_WORDS = {
    "waves": "Bumpy Railway Track",
    "big_dip": "Broken Railway Track",
    "zigzag": "Zigzag Railway Track",
    "rollercoaster": "Rollercoaster Railway Track",
}


def metadata(cfg):
    track = STYLE_WORDS[cfg["style"]]
    kind = C.LOCOS[cfg["loco"]][2]
    loco_word = {"steam": "Steam Engine", "diesel": "Diesel Train", "electric": "Electric Train"}[kind]
    title = f"{loco_word} vs {track} 🚂 {cfg['hook']}"
    title = title[:95]
    tags = ["train", "train video", "railway", "bumpy track", "train simulator", "indian railways",
            "train crossing", "3d train", "train animation", "shorts", loco_word.lower(), track.lower()]
    desc = (f"{loco_word} tries to cross a {track.lower()}! Will it make it? 🚆\n\n"
            "Fully 3D animated train simulation. New video every day — subscribe for more!\n\n"
            "#shorts #train #railway #trainsimulator #bumpytrack #indianrailways")
    return {"title": title + " #shorts", "description": desc, "tags": tags,
            "categoryId": "20", "config": cfg}


def overlay_text(s):
    # drawtext fonts lack emoji; keep plain text and escape ffmpeg specials
    s = re.sub(r"[^\x00-⿿]", "", s).strip()
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--frames", default="frames")
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    cfg = C.make_config(a.seed)
    os.makedirs(a.out, exist_ok=True)
    wav = os.path.join(a.out, "audio.wav")
    make_audio(cfg, wav)
    meta = metadata(cfg)
    with open(os.path.join(a.out, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    font = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
    vf = "scale=1080:1920:flags=lanczos"
    if font:
        hook = overlay_text(cfg["hook"])
        vf += (f",drawtext=fontfile={font}:text='{hook}':fontsize=78:fontcolor=white"
               ":borderw=6:bordercolor=black:x=(w-text_w)/2:y=h*0.13:enable='lt(t,4.5)'")
        vf += (f",drawtext=fontfile={font}:text='Wait for it...':fontsize=64:fontcolor=yellow"
               ":borderw=5:bordercolor=black:x=(w-text_w)/2:y=h*0.13:enable='between(t,12,14.5)'")
    mp4 = os.path.join(a.out, f"classic_train_{a.seed}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(C.FPS),
           "-i", os.path.join(a.frames, "f_%04d.jpg"), "-i", wav,
           "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
           "-movflags", "+faststart", mp4]
    subprocess.run(cmd, check=True)
    print(mp4)
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
