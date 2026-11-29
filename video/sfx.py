"""Synthesize epic cinematic music + SFX bed (30 s) and the voice envelope for the animation.

Usage: python3 sfx.py <voice.mp3> <out_dir>
Writes: <out_dir>/bed.wav, <out_dir>/envelope.json
"""
import json
import subprocess
import sys
import wave

import numpy as np

SR = 48000
DUR = 30.0
VOICE_OFFSET = 1.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR


def fft_lowpass(x, cutoff, slope=4):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** (2 * slope)) ** 0.5
    return np.fft.irfft(X, len(x))


def fft_bandpass(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4) ** 0.5) * (1 / (1 + (f / hi) ** 4) ** 0.5)
    return np.fft.irfft(X, len(x))


def env_exp(n, decay):
    return np.exp(-np.arange(n) / SR / decay)


L = np.zeros(N)
R = np.zeros(N)


def place(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    gl = gain * np.sqrt((1 - pan) / 2) * 1.414
    gr = gain * np.sqrt((1 + pan) / 2) * 1.414
    L[i : i + len(sig)] += sig * gl
    R[i : i + len(sig)] += sig * gr


# ---------- SFX ----------
def boom(length=3.5, f0=70, f1=28, noise=0.5):
    n = int(SR * length)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.25)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * env_exp(n, 0.9)
    click = fft_lowpass(rng.standard_normal(n), 900) * env_exp(n, 0.05) * noise * 3
    rumble = fft_lowpass(rng.standard_normal(n), 120) * env_exp(n, 1.2) * 2.5
    s = body + click + rumble
    return np.tanh(s * 1.6) * 0.9


def hit(length=1.6):
    n = int(SR * length)
    t = np.arange(n) / SR
    f = 55 + 90 * np.exp(-t / 0.06)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.35)
    crack = fft_bandpass(rng.standard_normal(n), 300, 6000) * env_exp(n, 0.08) * 0.9
    return np.tanh((body + crack) * 1.4) * 0.8


def whoosh(length=1.0, peak=0.6, lo=300, hi=5000):
    n = int(SR * length)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # sweep via splitting into chunks with moving band
    out = np.zeros(n)
    chunks = 24
    edges = np.linspace(0, n, chunks + 1).astype(int)
    full_lo = fft_bandpass(noise, lo, lo * 3)
    full_hi = fft_bandpass(noise, hi / 3, hi)
    x = t / length
    mix = np.clip(x / peak, 0, 1)
    out = full_lo * (1 - mix) + full_hi * mix
    shape = np.where(x < peak, (x / peak) ** 2, np.exp(-(x - peak) / (1 - peak) * 4))
    return out * shape * 0.35


def riser(length=1.5):
    n = int(SR * length)
    t = np.arange(n) / SR
    x = t / length
    noise = fft_bandpass(rng.standard_normal(n), 800, 9000) * x ** 2.5 * 0.25
    f = 200 * 2 ** (x * 3)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * x ** 3 * 0.12
    tone += np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * x ** 3 * 0.06
    return noise + tone


def tick(f=2400, length=0.06):
    n = int(SR * length)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env_exp(n, 0.012) * 0.35


def shing(length=2.2):
    n = int(SR * length)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for k, fr in enumerate([2093, 3136, 4186, 5274, 6272]):
        s += np.sin(2 * np.pi * fr * t + k) * env_exp(n, 0.5 / (1 + k * 0.3)) / (1 + k)
    s += fft_bandpass(rng.standard_normal(n), 4000, 14000) * env_exp(n, 0.15) * 0.4
    return s * 0.28


def ping(f=1320, length=1.6):
    n = int(SR * length)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.01 * t)) * env_exp(n, 0.35) * 0.18


def pop(f=600):
    n = int(SR * 0.15)
    t = np.arange(n) / SR
    fr = f * (1 + 1.5 * np.exp(-t / 0.01))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env_exp(n, 0.04) * 0.3


def reverse_swell(length=1.2):
    s = shing(length)[::-1] * 0.8 + whoosh(length, 0.95, 200, 8000)
    return s


# ---------- Music ----------
BPM = 100
beat = 60 / BPM
music_L = np.zeros(N)
music_R = np.zeros(N)


def saw_stack(freq, n, detune=0.004):
    t = np.arange(n) / SR
    s = np.zeros(n)
    for d in (-detune, 0, detune):
        f = freq * (1 + d)
        ph = (f * t + rng.random()) % 1.0
        s += 2 * ph - 1
    return s / 3


def mplace(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    music_L[i : i + len(sig)] += sig * gain * (1 - pan * 0.5)
    music_R[i : i + len(sig)] += sig * gain * (1 + pan * 0.5)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


# chord progression (D minor epic): Dm - Bb - F - C ; each 2 bars (8 beats)
prog = [[38, 50, 53, 57], [34, 46, 50, 53], [41, 48, 53, 57], [36, 48, 52, 55]]


def pad(chord, start, length, gain, cutoff):
    n = int(length * SR)
    s = np.zeros(n)
    for m in chord:
        s += saw_stack(note(m), n)
    s = fft_lowpass(s, cutoff, 2)
    a = np.minimum(np.arange(n) / (0.6 * SR), 1) * np.minimum((n - np.arange(n)) / (0.5 * SR), 1)
    mplace(s * a, start, gain)


# intro drone 0-7.6
drone_n = int(7.8 * SR)
drone = saw_stack(note(26), drone_n) + 0.6 * saw_stack(note(38), drone_n)
drone = fft_lowpass(drone, 160, 2)
drone *= np.minimum(np.arange(drone_n) / (1.0 * SR), 1) * np.minimum((drone_n - np.arange(drone_n)) / (0.3 * SR), 1)
mplace(drone, 0.0, 0.35)
pad(prog[0], 0.5, 3.6, 0.10, 500)
pad(prog[1], 4.1, 3.5, 0.11, 650)

# main body 7.6 - 24.3 ostinato + pads + drums
section_start = 7.6
section_end = 24.3
t0 = section_start
bar = 4 * beat
ci = 0
cur = t0
while cur < section_end - 0.05:
    chord = prog[ci % 4]
    seg = min(2 * bar, section_end - cur)
    prog_x = (cur - t0) / (section_end - t0)
    pad(chord, cur, seg + 0.3, 0.10 + 0.06 * prog_x, 700 + 1600 * prog_x)
    # string ostinato 8ths
    k = 0
    while k * beat / 2 < seg - 0.01:
        at = cur + k * beat / 2
        m = chord[0] + 12 if k % 4 != 3 else chord[0] + 19
        n = int(beat / 2 * 0.9 * SR)
        s = fft_lowpass(saw_stack(note(m), n), 1200 + 1500 * prog_x, 2)
        s *= env_exp(n, 0.12) * np.minimum(np.arange(n) / 200, 1)
        mplace(s, at, 0.16 + 0.08 * prog_x, pan=(-0.6 if k % 2 else 0.6))
        k += 1
    # drums: taiko on beats 1 and 3 (+ 16th pickups later)
    b = 0
    while b * beat < seg - 0.01:
        at = cur + b * beat
        if b % 2 == 0:
            n = int(0.8 * SR)
            tt = np.arange(n) / SR
            f = 50 + 70 * np.exp(-tt / 0.04)
            dr = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.25)
            dr += fft_lowpass(rng.standard_normal(n), 700) * env_exp(n, 0.04) * 0.8
            mplace(np.tanh(dr * 1.5) * 0.5, at, 0.6 + 0.3 * prog_x)
        if prog_x > 0.45 and b % 4 == 3:
            for sub in (0.5, 0.75):
                n = int(0.3 * SR)
                tt = np.arange(n) / SR
                dr = np.sin(2 * np.pi * (90 + 60 * np.exp(-tt / 0.03)) * tt) * env_exp(n, 0.1)
                mplace(dr * 0.35, at + sub * beat, 0.6)
        b += 1
    cur += seg
    ci += 1

# final chord 24.5 - 30
pad([26, 38, 45, 50, 53, 57, 62], 24.5, 5.5, 0.16, 2200)
fn = int(5.5 * SR)
final_drone = fft_lowpass(saw_stack(note(26), fn), 120, 2) * np.minimum((fn - np.arange(fn)) / (2.0 * SR), 1)
mplace(final_drone, 24.5, 0.4)

# ---------- SFX placement (video time) ----------
place(boom(4.0), 0.0, 1.0)
place(whoosh(1.4, 0.7, 150, 3000), 0.25, 0.7, -0.3)
place(hit(), 1.0, 0.55)
place(whoosh(1.0, 0.6, 400, 7000), 2.3, 0.45, 0.4)
place(whoosh(1.1, 0.7), 3.9, 0.55, -0.4)
place(riser(1.2), 5.4, 0.7)
place(boom(3.0, 80, 30), 6.6, 0.85)
place(riser(1.0), 7.0, 0.6)
place(hit(), 8.0, 0.75)
for i in range(18):
    place(tick(1800 + (i % 5) * 300), 8.9 + i * 0.06, 0.6, (i % 2) * 0.6 - 0.3)
place(shing(), 10.0, 0.9)
place(boom(3.0), 10.6, 0.8)
place(whoosh(0.9, 0.5), 10.4, 0.6, 0.4)
place(ping(1320), 11.2, 0.8, -0.5)
place(ping(1320), 12.4, 0.7, 0.5)
place(ping(1760), 13.6, 0.6, 0)
place(whoosh(0.9, 0.6), 14.4, 0.6, -0.3)
place(hit(), 14.8, 0.7)
for i, f in enumerate([520, 620, 740, 880, 1040]):
    place(pop(f), 15.2 + i * 0.18, 0.9, -0.6 + i * 0.3)
place(whoosh(1.2, 0.7, 200, 6000), 16.6, 0.65, 0.3)
place(hit(), 17.0, 0.5)
place(whoosh(0.8, 0.5), 18.7, 0.5, -0.4)
place(hit(), 18.9, 0.55)
place(whoosh(1.2, 0.6, 200, 5000), 20.6, 0.6, 0.4)
for i in range(10):
    place(pop(700 + (i * 137) % 600), 21.6 + i * 0.17, 0.7, ((i * 0.37) % 1.2) - 0.6)
place(riser(1.4), 23.0, 0.9)
place(boom(4.5, 75, 25), 24.5, 1.1)
place(whoosh(1.2, 0.3, 200, 9000), 24.5, 0.6)
place(hit(), 26.6, 0.75)
place(shing(), 26.6, 0.6)
place(reverse_swell(1.2), 27.2, 0.6)
place(boom(4.0, 70, 24), 28.4, 1.0)

# ---------- reverb ----------
def reverb(x, decay=1.8, mix=0.25):
    n = int(decay * 1.5 * SR)
    ir = rng.standard_normal(n) * env_exp(n, decay / 3)
    ir = fft_lowpass(ir, 5000, 1)
    ir /= np.sqrt(np.sum(ir ** 2))
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[: len(x)]
    return x * (1 - mix) + y * mix * 1.5


music_L = reverb(music_L, 2.4, 0.35)
music_R = reverb(music_R, 2.4, 0.35)
L = reverb(L, 1.8, 0.25)
R = reverb(R, 1.8, 0.25)

outL = L * 0.8 + music_L * 0.55
outR = R * 0.8 + music_R * 0.55
# fade out tail
fade = np.ones(N)
fs = int(28.8 * SR)
fade[fs:] = np.linspace(1, 0, N - fs) ** 1.5
outL *= fade
outR *= fade
peak = max(np.abs(outL).max(), np.abs(outR).max())
outL = np.tanh(outL / peak * 1.2) * 0.85
outR = np.tanh(outR / peak * 1.2) * 0.85

out_dir = sys.argv[2]
stereo = np.stack([outL, outR], axis=1)
with wave.open(f"{out_dir}/bed.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((stereo * 32767).astype("<i2").tobytes())

# ---------- voice envelope ----------
raw = subprocess.run(
    ["ffmpeg", "-v", "error", "-i", sys.argv[1], "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
    capture_output=True,
    check=True,
).stdout
v = np.frombuffer(raw, dtype="<f4")
FPS = 30
hop = SR // FPS
frames = int(DUR * FPS)
env = []
for f in range(frames):
    vt = f / FPS - VOICE_OFFSET
    i = int(vt * SR)
    if i < 0 or i >= len(v):
        env.append(0.0)
        continue
    seg = v[i : i + hop]
    env.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
mx = max(env) or 1
env = [round(min(1.0, e / mx * 1.3), 3) for e in env]
with open(f"{out_dir}/envelope.json", "w") as fjs:
    json.dump(env, fjs)
print("ok", len(env))
