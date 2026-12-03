"""Writes two demo loops (a dembow drum loop and an A-minor bass line) for the loops screenshots."""
import math, random, struct, sys, wave
SR = 22050
def write(path, bpm, bars, fn):
    n = int(SR * 60 / bpm * 4 * bars); beat = SR * 60 / bpm
    data = [0.0] * n
    fn(data, beat)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 30000)) for s in data))
def hit(d, at, kind, beat):
    random.seed(at)
    for i in range(int(SR * 0.18)):
        j = int(at) + i
        if j >= len(d): break
        t = i / SR
        if kind == "k": d[j] += 0.9 * math.sin(2 * math.pi * (50 + 90 * math.exp(-t * 30)) * t) * math.exp(-t * 14)
        elif kind == "s": d[j] += 0.5 * (random.random() * 2 - 1) * math.exp(-t * 25)
        else: d[j] += 0.2 * (random.random() * 2 - 1) * math.exp(-t * 60)
def drums(d, beat):
    pos = 0
    while pos < len(d):
        for off, k in [(0, "k"), (0.5, "h"), (0.75, "s"), (1, "k"), (1.5, "h"), (1.75, "s"), (2, "k"), (2.5, "h"), (2.75, "s"), (3, "k"), (3.5, "h"), (3.75, "s")]:
            hit(d, pos + off * beat, k, beat)
        pos += 4 * beat
def bass(d, beat):
    notes = [55, 55, 65.4, 73.4]
    for i in range(0, int(len(d) / beat)):
        f = notes[(i // 2) % 4] if i % 4 < 3 else 49
        for k in range(int(beat * 0.9)):
            j = int(i * beat) + k
            if j < len(d): d[j] += 0.5 * math.sin(2 * math.pi * f * k / SR) * math.exp(-k / SR * 3)
out = sys.argv[1]
write(f"{out}/dembow_95bpm.wav", 95, 4, drums)
write(f"{out}/bajo_Am_110bpm.wav", 110, 4, bass)
