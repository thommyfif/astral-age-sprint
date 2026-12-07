# Astral Age Sprint — One Minute of Star Magic

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/thommyfif/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/thommyfif/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A 48.5-second vertical pilot for an 80s New Age space magic fantasy series,
made for the [Astral Age Sprint bounty](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
on make.fun.

## The film

A lone hooded traveller in an iridescent violet cloak — face hidden in
shadow, a glowing amber sigil on the chest, a chrome orb staff in hand —
crosses a New Age cosmos: a ringed planet over chrome dunes, monoliths
etched with cyan sigils, a beam of light fired into a pink nebula, chrome
pyramids over a mirror-violet sea, a bridge of light under aurora ribbons,
and a golden sigil mandala in the night sky. The traveller is met in the
first shot and remembered in the last, walking away under the same ringed
planet as dawn breaks.

Eight shots, 6 seconds each, cut with slow Ken Burns moves and soft
crossfades. Every shot is an original still made for this entry; the score
is an original synth-pad composition in D minor (Dm9 – Bbmaj7 – Fmaj7 –
Cmaj7 – Am7 – Gm7 – Bbmaj7 – Dm9), one chord per shot, mastered to
−14 LUFS. No real people, no borrowed footage, art, music, logos, or
characters from other properties.

## Story beats

1. The traveller stands on a chrome dune under a huge ringed planet.
2. Walking between monoliths etched with glowing cyan sigils.
3. Seen from behind, gazing up at the nebula sky.
4. Raising the orb staff; a beam of light fires into a pink nebula.
5. Chrome pyramids hover over a mirror-violet sea.
6. Crossing a bridge of light under aurora ribbons.
7. Arms open before a golden sigil mandala in the night sky.
8. Remembered: walking away across the dunes under the ringed planet.

## Files

| File | What it is |
| --- | --- |
| `video.mp4` | The pilot: H.264 + AAC, 1080x1920, 48.5 s, ~20 MB |
| `keyframes.jpg` | The 8-still sheet the judge sees (1004x886), made from `video.mp4` with the exact ffmpeg/ffprobe/awk commands in RULES.txt |
| `main.py` | The entrypoint make.fun runs: copies `keyframes.jpg` to `/output/entry.png` and prints the path (Python 3.13, stdlib only) |
| `build_video.py` | The program that made the video: Ken Burns moves, crossfades, loudnorm mastering (run on my own machine with ffmpeg) |
| `make_score.py` | The program that composed the score: detuned sine-stack pads, sub bass, pentatonic shimmer plucks, Freeverb-style reverb (numpy/scipy) |
| `shots/shot-1.jpg` … `shots/shot-8.jpg` | The eight original stills the video is cut from |
| `score.wav` | The rendered score (48.5 s stereo, peak −1 dBFS, before loudnorm mastering) |

## How to rebuild the video

```bash
python3 make_score.py --out score.wav
python3 build_video.py
```

Then make the sheet exactly as RULES.txt says:

```bash
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

## License

MIT — see `LICENSE`.
