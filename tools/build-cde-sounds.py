#!/usr/bin/env python3
"""Prepare a Plasma sound theme from the CDE Help Demo and X bell settings."""

import argparse
from math import sin, tau
from pathlib import Path
from struct import iter_unpack, pack
import wave


DESTINATION = Path(__file__).resolve().parents[1] / "payload/usr/share/sounds/solaris-cde/stereo"
RATE = 11025


def write_wave(name, samples):
    with wave.open(str(DESTINATION / name), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        audio.writeframes(b"".join(pack("<h", sample) for sample in samples))


def demo_sound(source, seconds=None):
    # The CDE checkout stores headerless signed, big-endian, mono PCM.
    samples = [value for (value,) in iter_unpack(">h", source.read_bytes())]
    if seconds is not None:
        samples = samples[:round(seconds * RATE)]
    fade = round(0.012 * RATE)
    return (
        round(sample * 0.45 * min(1, index / fade, (len(samples) - 1 - index) / fade))
        for index, sample in enumerate(samples)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="cdesktopenv/cde checkout")
    args = parser.parse_args()
    source = args.checkout / "cde/programs/dthelp/dthelpdemo/help/sound"
    DESTINATION.mkdir(parents=True, exist_ok=True)
    write_wave("cde-chord.wav", demo_sound(source / "chord.snd"))
    write_wave("cde-clunk.wav", demo_sound(source / "clunk.snd", 0.32))
    length = round(0.1 * RATE)
    fade = round(0.005 * RATE)
    write_wave("bell-window-system.wav", (
        round(8000 * sin(tau * 400 * frame / RATE) * min(1, frame / fade, (length - 1 - frame) / fade))
        for frame in range(length)
    ))
