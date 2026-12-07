#!/usr/bin/env python3
"""main.py — the entrypoint make.fun runs for "Astral Age Sprint".

Copies this repository's keyframes.jpg (the sheet of 8 stills from
video.mp4, made with the exact ffmpeg/ffprobe/awk commands in RULES.txt)
to /output/entry.png and prints that path. Standard library only.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    src = os.path.join(HERE, "keyframes.jpg")
    size = os.path.getsize(src)
    # The gate refuses a sheet over 1 MiB; ours is far under it.
    if size > 1048576:
        raise SystemExit(f"keyframes.jpg is {size} bytes, over the 1 MiB gate")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
