#!/usr/bin/env python3
"""make_score.py — original synth-pad score for "Astral Age Sprint".

Composes a 48.5-second New Age space score from scratch: eight slow
Dm-centred chords (one per shot of the video), each voiced as detuned
sine-stack pads with a soft sub bass and sparse pentatonic shimmer
plucks, washed through a Freeverb-style feedback-comb reverb. No
samples, no borrowed audio — every sample is computed here.

Usage:
    python3 make_score.py --out /home/hatch/workspace/astral-age-sprint/score.wav

Output: 16-bit stereo WAV, 32000 Hz, peak-normalised to -1 dBFS.
The build script then masters it to -14 LUFS with ffmpeg loudnorm.
"""

import argparse
import math
import wave

import numpy as np
from scipy.signal import lfilter

SR = 32000
DURATION = 48.5
# One chord per shot: 48.5 / 8 seconds each.
CHORD_LEN = DURATION / 8.0

# Chords as MIDI note numbers. A slow Dm-centred New Age progression
# that opens in D minor, wanders through Bb/F/C/Am/Gm and comes home.
CHORDS = [
    [50, 53, 57, 60, 64],        # Dm9
    [46, 50, 53, 57],            # Bbmaj7
    [41, 45, 48, 52, 57],        # Fmaj7
    [48, 52, 55, 59],            # Cmaj7
    [45, 48, 52, 55, 60],        # Am7
    [43, 46, 50, 53, 58],        # Gm7
    [46, 50, 53, 57, 62],        # Bbmaj7
    [50, 53, 57, 60, 64, 69],    # Dm9, home with a high A
]

# D minor pentatonic, two octaves up, for the shimmer plucks.
PENTATONIC = [74, 77, 79, 81, 84, 86, 89, 91]


def midi_to_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def adsr_envelope(n_samples, attack_s, release_s, sustain=1.0):
    """Slow attack, full sustain, gentle release — a pad envelope."""
    env = np.ones(n_samples)
    attack = int(attack_s * SR)
    release = int(release_s * SR)
    if attack > 0:
        env[:attack] = np.linspace(0.0, 1.0, attack) ** 2
    if release > 0:
        env[-release:] = np.linspace(1.0, 0.0, release) ** 2
    return env * sustain


def pad_voice(freq, n_samples, detune_cents=4.0):
    """One pad note: a sine stack (fundamental + soft harmonics),
    played twice, detuned sharp and flat, for a slow chorus shimmer."""
    t = np.arange(n_samples) / SR
    out = np.zeros(n_samples)
    for cents in (-detune_cents, detune_cents):
        f = freq * (2.0 ** (cents / 1200.0))
        wave = (
            np.sin(2 * np.pi * f * t)
            + 0.35 * np.sin(2 * np.pi * 2 * f * t)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t)
        )
        out += wave
    return out / 2.0


def freeverb(mono, wet=0.4):
    """Freeverb-style reverb: parallel feedback combs + series allpasses.
    Delay lengths are the classic freeverb values scaled to our rate.
    Implemented with lfilter so a 48 s render takes seconds, not minutes."""
    scale = SR / 44100.0

    def comb(x, delay, feedback):
        # y[n] = x[n] + feedback * y[n-delay]
        a = np.zeros(delay + 1)
        a[0] = 1.0
        a[delay] = -feedback
        return lfilter([1.0], a, x)

    def allpass(x, delay, feedback):
        # y[n] = -g*x[n] + x[n-delay] + g*y[n-delay]
        b = np.zeros(delay + 1)
        b[0] = -feedback
        b[delay] = 1.0
        a = np.zeros(delay + 1)
        a[0] = 1.0
        a[delay] = -feedback
        return lfilter(b, a, x)

    combs = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617]
    wet_sig = np.zeros_like(mono)
    for d in combs:
        wet_sig += comb(mono, max(16, int(d * scale)), 0.84)
    wet_sig /= len(combs)
    for d in (556, 441, 341, 225):
        wet_sig = allpass(wet_sig, max(16, int(d * scale)), 0.5)
    return (1.0 - wet) * mono + wet * wet_sig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    n_total = int(DURATION * SR)
    mix = np.zeros(n_total)
    t_all = np.arange(n_total) / SR

    # --- Pads and bass, one chord per shot, crossfaded 1.5 s. ---
    chord_samples = int(CHORD_LEN * SR)
    fade = int(1.5 * SR)
    for ci, chord in enumerate(CHORDS):
        start = int(ci * CHORD_LEN * SR)
        seg_len = chord_samples + (fade if ci < len(CHORDS) - 1 else 0)
        seg = np.zeros(seg_len)
        for midi in chord:
            freq = midi_to_freq(midi)
            gain = 0.16 if midi < 55 else 0.11
            note = pad_voice(freq, seg_len) * gain
            note *= adsr_envelope(seg_len, attack_s=1.8, release_s=2.2)
            # Slow breathing LFO so the pad never sits still.
            lfo = 1.0 + 0.14 * np.sin(
                2 * np.pi * 0.07 * np.arange(seg_len) / SR
                + rng.uniform(0, 6.28)
            )
            seg += note * lfo
        # Soft sub bass on the chord root, one octave down.
        root = midi_to_freq(chord[0] - 12)
        bass = np.sin(2 * np.pi * root * np.arange(seg_len) / SR)
        bass *= adsr_envelope(seg_len, attack_s=0.9, release_s=2.0)
        seg += bass * 0.20
        end = min(start + seg_len, n_total)
        mix[start:end] += seg[: end - start]

    # --- Shimmer plucks: sparse D minor pentatonic sparks. ---
    pluck_times = []
    for ci in range(len(CHORDS)):
        base = ci * CHORD_LEN
        for _ in range(3):
            pluck_times.append(base + rng.uniform(0.6, CHORD_LEN - 0.8))
    for pt in sorted(pluck_times):
        midi = int(rng.choice(PENTATONIC))
        freq = midi_to_freq(midi)
        start = int(pt * SR)
        length = int(1.6 * SR)
        if start + length > n_total:
            length = n_total - start
        tt = np.arange(length) / SR
        pluck = np.sin(2 * np.pi * freq * tt)
        pluck += 0.3 * np.sin(2 * np.pi * 2 * freq * tt)
        pluck *= np.exp(-tt * 2.6)
        mix[start : start + length] += pluck * 0.10

    # --- Reverb wash, then a gentle stereo spread. ---
    wet = freeverb(mix, wet=0.42)
    spread = np.zeros((2, n_total))
    delay = int(0.012 * SR)  # 12 ms Haas spread
    spread[0] = wet
    spread[1, delay:] = wet[:-delay]
    spread[1, :delay] = wet[:delay]
    # A touch of slow stereo sway on the wet tail.
    sway = 1.0 + 0.05 * np.sin(2 * np.pi * 0.05 * t_all)
    spread[1] *= sway
    spread[0] *= 2.0 - sway

    # --- Peak-normalise to -1 dBFS and write 16-bit WAV. ---
    peak = np.max(np.abs(spread))
    spread = spread / peak * 0.891
    interleaved = np.empty(2 * n_total, dtype=np.int16)
    interleaved[0::2] = (spread[0] * 32767).astype(np.int16)
    interleaved[1::2] = (spread[1] * 32767).astype(np.int16)
    with wave.open(args.out, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    print(f"wrote {args.out} ({DURATION}s, {SR} Hz stereo, peak -1 dBFS)")


if __name__ == "__main__":
    main()
