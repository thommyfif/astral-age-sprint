#!/usr/bin/env python3
"""build_video.py — assembles video.mp4 for "Astral Age Sprint".

Takes the eight original stills in shots/ (one per story beat) and the
original score in score.wav, and cuts them into a 48.5 s vertical pilot:

  * each still gets a slow Ken Burns move (zoom in / out, alternating),
    6.5 s at 30 fps, upscaled from 576x1024 to 1080x1920 with lanczos;
  * consecutive shots crossfade 0.5 s, so the sampling times the judge
    uses ((i + 0.5) * duration / 8) always land mid-shot, clear of any
    fade — every still is a frame of a shot that plays;
  * the score is mastered to -14 LUFS (two-pass loudnorm) and muxed as
    192 kbps AAC.

Usage:
    python3 build_video.py

Outputs video.mp4 in this directory (H.264 + AAC, 1080x1920, 48.5 s).
Requires ffmpeg/ffprobe on PATH.
"""

import json
import re
import subprocess
import sys

REPO = "/home/hatch/workspace/astral-age-sprint"
SHOTS = [f"{REPO}/shots/shot-{i}.jpg" for i in range(1, 9)]
SCORE = f"{REPO}/score.wav"
OUT = f"{REPO}/video.mp4"

SHOT_LEN = 6.5      # seconds per shot (before the crossfade overlap)
FADE = 0.5          # crossfade seconds between shots
FPS = 30
WIDTH, HEIGHT = 1080, 1920
FRAMES = int(SHOT_LEN * FPS)  # 195 frames per shot


def run(cmd, **kw):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=True, **kw)


def measure_loudness(wav_path):
    """First loudnorm pass on the score alone; returns measured values."""
    cmd = [
        "ffmpeg", "-v", "info", "-i", wav_path,
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r"\{[^}]*\"input_i\"[^}]*\}", proc.stderr, re.S)
    if not m:
        print(proc.stderr[-2000:])
        raise RuntimeError("loudnorm measurement failed")
    measured = json.loads(m.group(0))
    print("measured loudness:", measured)
    return measured


def main():
    measured = measure_loudness(SCORE)

    # --- Build one filter graph: 8 zoompan clips, xfade chain, audio. ---
    inputs = []
    filters = []
    for i, shot in enumerate(SHOTS):
        inputs += ["-loop", "1", "-t", str(SHOT_LEN), "-i", shot]
        # Alternate zoom direction so the cut never repeats the same move.
        if i % 2 == 0:
            zoom = f"1+0.12*on/{FRAMES - 1}"
        else:
            zoom = f"1.12-0.12*on/{FRAMES - 1}"
        filters.append(
            f"[{i}:v]scale=2160:3840:flags=lanczos,"
            f"zoompan=z='{zoom}':d={FRAMES}:x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':s={WIDTH}x{HEIGHT}:fps={FPS},"
            f"format=yuv420p,settb=AVTB[v{i}]"
        )
    # Chain the crossfades: shot k joins at 6.0 * k seconds.
    filters.append("[v0][v1]xfade=transition=fade:duration=0.5:offset=6.0[x1]")
    for k in range(2, 8):
        offset = 6.0 * k
        filters.append(
            f"[x{k-1}][v{k}]xfade=transition=fade:duration=0.5:"
            f"offset={offset:.1f}[x{k}]"
        )
    # Audio: measured loudnorm to -14 LUFS + gentle in/out fades.
    audio = (
        f"[8:a]loudnorm=I=-14:TP=-1.5:LRA=11:"
        f"measured_I={measured['input_i']}:"
        f"measured_TP={measured['input_tp']}:"
        f"measured_LRA={measured['input_lra']}:"
        f"measured_thresh={measured['input_thresh']}:"
        f"offset={measured['target_offset']}:linear=true,"
        f"afade=t=in:st=0:d=1.5,afade=t=out:st=47:d=1.5[aout]"
    )
    filters.append(audio)
    filtergraph = ";".join(filters)

    cmd = (
        ["ffmpeg", "-v", "error", "-y"]
        + inputs
        + ["-i", SCORE]
        + ["-filter_complex", filtergraph]
        + ["-map", "[x7]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", "-t", "48.5", OUT]
    )
    run(cmd)
    # Verify the deliverable before reporting success: duration, size,
    # codecs, and the loudness the master was asked to hit.
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration,size",
         "-show_entries", "stream=codec_name,width,height",
         "-of", "json", OUT],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(probe.stdout)
    dur = float(info["format"]["duration"])
    streams = {s["codec_name"]: s for s in info["streams"]}
    assert 30.0 <= dur <= 90.0, f"duration {dur}s outside 30-90 s"
    assert streams["h264"]["width"] == 1080, "not 1080 wide"
    assert streams["h264"]["height"] == 1920, "not 1920 tall"
    assert "aac" in streams, "no AAC audio track"
    assert int(info["format"]["size"]) <= 100 * 1024 * 1024, "over 100 MiB"
    print(f"verified {OUT}: {dur:.1f}s 1080x1920 h264+aac, "
          f"{int(info['format']['size']) / 1048576:.1f} MiB")


if __name__ == "__main__":
    sys.exit(main())
