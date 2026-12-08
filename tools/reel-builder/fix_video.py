"""Fix the lighting of a finished reel or product video (and trim an app outro).

Usage: python3 fix_video.py IN.mp4 OUT.mp4 [--end SECONDS] [--width 720] [--strength 1.0]
- iPhone HDR (HLG) video is tonemapped to normal video, so it isn't dim and washed out in browsers.
- White balance: gray-world, clamped to +-6% so colorful plushies and backdrops aren't shifted.
- The same warm "cozy lamp" grade as build_reel.py (curves, contrast, saturation, light sharpen).
- --end cuts the video there (e.g. before a CapCut end screen) with a short audio fade.
"""
import argparse
import io
import subprocess

import numpy as np
from PIL import Image

HLG_TO_SDR = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=203,"
              "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0:peak=4,"
              "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def grade(strength):
    s = strength
    pts = [(0, 0.04), (0.2, 0.29), (0.5, 0.6), (0.85, 0.91), (1, 0.985)]
    curve = " ".join(f"{x}/{x + (y - x) * s:.3f}" for x, y in pts)
    return (f"curves=all='{curve}',eq=contrast={1 + 0.03 * s:.3f}:saturation={1 + 0.12 * s:.3f},"
            f"unsharp=5:5:{0.35 * s:.2f}")


def probe(path, entries, stream="v:0"):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", entries,
                           "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--end", type=float)
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--no-tonemap", action="store_true",
                    help="HLG-tagged but already edited video: keep its colors, just retag as normal video")
    a = ap.parse_args()

    pre = [f"scale={a.width}:-2:flags=bicubic"]
    if probe(a.src, "stream=color_transfer") == "arib-std-b67" and not a.no_tonemap:
        pre.append(HLG_TO_SDR)
    dur = a.end or float(probe(a.src, "format=duration", "v:0") or
                         subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", a.src], capture_output=True, text=True).stdout)
    sums = np.zeros(3)
    for k in range(8):
        png = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur * (k + 0.5) / 8:.2f}", "-i", a.src,
                              "-vf", ",".join(pre), "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"],
                             capture_output=True).stdout
        sums += np.asarray(Image.open(io.BytesIO(png)).convert("RGB"), float).reshape(-1, 3).mean(0)
    r, g, b = (min(max(x, 0.94), 1.06) for x in sums.mean() / sums)
    vf = ",".join(pre + [f"colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}", grade(a.strength)])
    print(f"{a.src}: gains {r:.3f} {g:.3f} {b:.3f}")

    cmd = ["ffmpeg", "-v", "error", "-y", "-i", a.src]  # output is tagged bt709 below
    if a.end:
        cmd += ["-t", f"{a.end}", "-af", f"afade=t=out:st={a.end - 0.4}:d=0.4"]
    cmd += ["-vf", vf, "-c:v", "libx264", "-crf", "23", "-preset", "slow", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.dst]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
