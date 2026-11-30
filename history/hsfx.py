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
DUR = 50.0
VOICE_OFFSET = 0.6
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



# ---------- calm news music ----------
music_L = np.zeros(N); music_R = np.zeros(N)
def note(m): return 440 * 2 ** ((m - 69) / 12)
def saw_stack(freq, n, detune=0.004):
    t = np.arange(n) / SR; s = np.zeros(n)
    for d in (-detune, 0, detune):
        ph = (freq * (1 + d) * t + rng.random()) % 1.0; s += 2 * ph - 1
    return s / 3
def mplace(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[: N - i]
    music_L[i:i+len(sig)] += sig * gain * (1 - pan*.5); music_R[i:i+len(sig)] += sig * gain * (1 + pan*.5)
def pad(chord, start, length, gain, cutoff):
    n = int(length * SR); s = np.zeros(n)
    for m in chord: s += saw_stack(note(m), n)
    s = fft_lowpass(s, cutoff, 2)
    a = np.minimum(np.arange(n)/(0.8*SR),1)*np.minimum((n-np.arange(n))/(0.8*SR),1)
    mplace(s*a, start, gain)
BPM = 92; beat = 60/BPM; bar = 4*beat
prog = [[45,57,60,64],[41,53,57,60],[48,55,60,64],[43,55,59,62]]  # Am F C G
cur = 0.0; ci = 0
while cur < DUR - 1:
    ch = prog[ci % 4]; L2 = min(2*bar, DUR - cur)
    pad(ch, cur, L2 + .6, 0.09, 900)
    k = 0
    while k*beat/2 < L2 - .01:
        at = cur + k*beat/2
        m = ch[[1,2,3,2][k % 4]] + 12
        n = int(beat*.45*SR); tt = np.arange(n)/SR
        s = (np.sin(2*np.pi*note(m)*tt) + .3*np.sin(4*np.pi*note(m)*tt)) * env_exp(n, .18)
        mplace(s, at, 0.05, pan=(-.5 if k % 2 else .5))
        k += 1
    # soft kick on 1 and 3
    b = 0
    while b*beat < L2 - .01:
        if b % 2 == 0:
            n = int(.4*SR); tt = np.arange(n)/SR
            kk = np.sin(2*np.pi*np.cumsum(45+60*np.exp(-tt/.03))/SR)*env_exp(n,.15)
            mplace(kk, cur + b*beat, 0.22)
        b += 1
    cur += L2; ci += 1

# wind / rain ambience
amb = fft_bandpass(rng.standard_normal(N), 300, 3000)
lfo = 0.5 + 0.5*np.sin(2*np.pi*t_all*0.13)
amb_env = np.zeros(N)
L += amb*lfo*amb_env*0.035; R += amb*(1-lfo)*amb_env*0.035

place(boom(3.0, 70, 30), 0.0, 0.5)
place(whoosh(0.7, 0.7), 0.33, 0.5, -0.3)
place(hit(), 1.08, 0.7)
place(whoosh(0.7, 0.7), 9.51, 0.5, -0.3)
place(hit(), 10.26, 0.7)
place(whoosh(0.7, 0.7), 15.29, 0.5, -0.3)
place(hit(), 16.04, 0.7)
place(whoosh(0.7, 0.7), 19.97, 0.5, -0.3)
place(hit(), 20.72, 0.7)
place(whoosh(0.7, 0.7), 24.81, 0.5, -0.3)
place(hit(), 25.56, 0.7)
place(whoosh(0.7, 0.7), 29.79, 0.5, -0.3)
place(hit(), 30.54, 0.7)
place(whoosh(0.7, 0.7), 32.93, 0.5, -0.3)
place(hit(), 33.68, 0.7)
place(whoosh(0.7, 0.7), 36.93, 0.5, -0.3)
place(hit(), 37.68, 0.7)
place(riser(1.2), 38.6, 0.5)
place(whoosh(1.2,0.6,200,6000), 41.2, 0.5, 0.4)
place(boom(3.5, 75, 28), 44.72, 0.8)
place(shing(), 46.9, 0.5)
place(boom(3.0, 70, 26), 47.3, 0.5)
def reverb(x, decay=1.8, mix=0.25):
    n = int(decay*1.5*SR); ir = rng.standard_normal(n)*env_exp(n, decay/3)
    ir = fft_lowpass(ir, 5000, 1); ir /= np.sqrt(np.sum(ir**2)); m = len(x)+n
    y = np.fft.irfft(np.fft.rfft(x, m)*np.fft.rfft(ir, m), m)[:len(x)]
    return x*(1-mix) + y*mix*1.5
music_L = reverb(music_L, 2.4, .35); music_R = reverb(music_R, 2.4, .35)
L = reverb(L, 1.5, .2); R = reverb(R, 1.5, .2)
outL = L*.8 + music_L*.6; outR = R*.8 + music_R*.6
fade = np.ones(N); fs = int(48.8*SR); fade[fs:] = np.linspace(1,0,N-fs)**1.5
fade[:int(.3*SR)] = np.linspace(0,1,int(.3*SR))
outL *= fade; outR *= fade
peak = max(np.abs(outL).max(), np.abs(outR).max())
outL = np.tanh(outL/peak*1.1)*.8; outR = np.tanh(outR/peak*1.1)*.8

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
