"""Sintetiza os sons do Guerreiro Tubarão (numpy -> wav -> ogg vorbis via ffmpeg)."""
import sys, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt

OUT = sys.argv[1] if len(sys.argv) > 1 else "out/sounds"
os.makedirs(OUT, exist_ok=True)
SR = 44100
rng = np.random.default_rng(42)


def t_(d):
    return np.linspace(0, d, int(SR * d), endpoint=False)


def noise(d):
    return rng.standard_normal(int(SR * d))


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def env(n, a=0.01, d=0.2, shape=3.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-shape * t / max(d, 1e-3))
    return e


def sweep_noise(d, f0, f1, q=0.35):
    n = noise(d)
    out = np.zeros_like(n)
    blocks = 24
    L = len(n) // blocks
    for i in range(blocks):
        f = f0 * (f1 / f0) ** (i / (blocks - 1))
        seg = bp(n[i * L:(i + 1) * L + 2000], max(40, f * (1 - q)), min(SR / 2 - 100, f * (1 + q)))[:L]
        out[i * L:i * L + len(seg)] = seg
    return out


def growl(d, f0, f1, vib=0.0, rough=60, formants=((500, 1.0), (1100, 0.6), (2400, 0.3)), harm=18):
    t = t_(d)
    f = np.linspace(f0, f1, len(t)) * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    am = 0.55 + 0.45 * np.sin(2 * np.pi * rough * t + 0.5 * np.sin(2 * np.pi * 7 * t))   # aspereza
    src = sum(np.sin(k * ph) / k for k in range(1, harm)) * am
    src += 0.25 * noise(d) * am
    out = np.zeros_like(src)
    for fc, g in formants:
        out += g * bp(src, fc * 0.8, fc * 1.25)
    return out


def underwater(x, f=2800):
    return lp(x, f)


def bubbles(d, count, lo=500, hi=1800, vol=0.4):
    out = np.zeros(int(SR * d))
    for _ in range(count):
        s = rng.uniform(0, d - 0.08)
        L = int(SR * rng.uniform(0.02, 0.06))
        t = np.arange(L) / SR
        f = rng.uniform(lo, hi)
        b = np.sin(2 * np.pi * (f + f * 3 * t / 0.06 * 0.5) * t) * np.exp(-t * 60)
        i = int(s * SR)
        out[i:i + L] += b * rng.uniform(0.3, 1) * vol
    return out


def norm(x, peak=0.85):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak


def fade(x, ms=8):
    n = int(SR * ms / 1000)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def save(name, x):
    x = fade(norm(x))
    wavp = f"{OUT}/{name}.wav"
    with wave.open(wavp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wavp, "-c:a", "libvorbis", "-q:a", "4", f"{OUT}/{name}.ogg"], check=True)
    os.remove(wavp)


def thud(d=0.35, f=70):
    t = t_(d)
    return np.sin(2 * np.pi * (f + 90 * np.exp(-t * 25)) * t) * np.exp(-t * 14)


# ---------------- sons
def make_step():
    d = 0.4
    x = thud(d, 60) * 1.0 + lp(noise(d), 600) * env(int(SR * d), 0.002, 0.08) * 0.8
    x += bubbles(d, 4, 400, 1200, 0.25)
    return underwater(x, 1800)


def make_swim():
    d = 0.7
    n = int(SR * d)
    x = sweep_noise(d, 300, 1400, 0.5) * np.sin(np.pi * np.arange(n) / n) ** 1.5
    x += bubbles(d, 9, 500, 2200, 0.35)
    return x


def make_breath():
    d = 1.8
    n = int(SR * d)
    e = np.sin(np.pi * np.arange(n) / n) ** 2
    x = lp(noise(d), 500) * e * 0.8 + growl(d, 55, 48, 0.02, 30, ((180, 1.0), (360, 0.5)), 10) * e * 0.35
    x += bubbles(d, 8, 400, 1500, 0.3)
    return underwater(x, 1400)


def make_swing():
    d = 0.5
    n = int(SR * d)
    e = np.sin(np.pi * np.arange(n) / n) ** 2.2
    x = sweep_noise(d, 250, 2600, 0.55) * e
    return underwater(x, 3800) + bubbles(d, 5, 600, 2000, 0.25)


def make_hit_axe():
    d = 0.8
    t = t_(d)
    clang = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) * g for f, dcy, g in
                [(412, 7, 1), (913, 9, .7), (1471, 12, .5), (2210, 16, .35), (3330, 20, .2)])
    x = clang * 0.8 + thud(d, 55) * 0.9 + hp(noise(d), 1500) * env(len(t), 0.001, 0.05) * 0.5
    return underwater(x, 5000)


def make_charge_up():
    d = 1.0
    t = t_(d)
    f = 80 * (3.2 ** (t / d))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6 + sweep_noise(d, 200, 1800, 0.5) * 0.5 * (t / d)
    x += 0.3 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR)
    return underwater(x * np.minimum(1, t / 0.1), 3500) + bubbles(d, 14, 500, 2500, 0.3)


def make_slam():
    d = 1.6
    t = t_(d)
    x = thud(d, 38) * 1.4 + lp(noise(d), 500) * env(len(t), 0.001, 0.5) * 1.0
    x += np.sin(2 * np.pi * 28 * t) * np.exp(-t * 3) * 0.8
    x += bubbles(d, 20, 300, 1500, 0.3) * np.exp(-t * 1.5)
    return underwater(x, 1500)


def make_shockwave():
    d = 1.4
    t = t_(d)
    x = sweep_noise(d, 1800, 140, 0.6) * np.exp(-t * 2.2) + thud(d, 45) * 0.9
    x += np.sin(2 * np.pi * np.cumsum(np.linspace(220, 55, len(t))) / SR) * np.exp(-t * 3) * 0.6
    return underwater(x, 3000)


def make_swish():
    d = 0.55
    n = int(SR * d)
    e = np.sin(np.pi * np.arange(n) / n) ** 1.8
    x = sweep_noise(d, 900, 3200, 0.4) * e + bubbles(d, 6, 800, 2600, 0.3)
    return underwater(x, 4500)


def make_whip():
    d = 0.5
    t = t_(d)
    x = hp(noise(d), 2500) * env(len(t), 0.0005, 0.04) * 1.2 + thud(d, 95) * 0.8
    x += sweep_noise(d, 400, 2400, 0.5) * np.exp(-t * 12) * 0.7
    return underwater(x, 5500)


def make_jaw_open():
    d = 0.35
    t = t_(d)
    x = bp(noise(d), 700, 2200) * env(len(t), 0.001, 0.04) * 1.1 + thud(d, 140) * 0.35
    return underwater(x, 3500) + bubbles(d, 3, 700, 1800, 0.25)


def make_bite():
    d = 0.7
    t = t_(d)
    snap = hp(noise(d), 1800) * env(len(t), 0.0005, 0.03) * 1.2
    crunch = bp(noise(d), 300, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * t)) * env(len(t), 0.002, 0.12)
    x = snap + crunch * 0.9 + thud(d, 80) * 0.9
    return underwater(x, 4200) + bubbles(d, 5, 500, 1600, 0.2)


def make_guard():
    d = 0.9
    t = t_(d)
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) * g for f, dcy, g in
            [(520, 5, 1), (1130, 7, .6), (1900, 10, .4), (3050, 14, .2)])
    x += thud(d, 70) * 0.7 + hp(noise(d), 2000) * env(len(t), 0.001, 0.03) * 0.5
    return underwater(x, 5200)


def make_hurt():
    d = 0.7
    x = growl(d, 150, 90, 0.03, 70) * env(int(SR * d), 0.01, 0.45, 2.2)
    x += bubbles(d, 8, 500, 1800, 0.35)
    return underwater(x, 2600)


def make_roar():
    d = 2.2
    n = int(SR * d)
    e = np.minimum(1, np.arange(n) / (SR * 0.25)) * np.minimum(1, (n - np.arange(n)) / (SR * 0.6))
    x = growl(d, 95, 62, 0.04, 55, harm=22) * e
    x += 0.5 * growl(d, 190, 120, 0.05, 80, ((700, 1), (1500, .5)), 14) * e
    x += bubbles(d, 24, 400, 1800, 0.3)
    return underwater(x, 3000)


def make_roar_loud():
    d = 2.6
    n = int(SR * d)
    e = np.minimum(1, np.arange(n) / (SR * 0.15)) * np.exp(-np.arange(n) / SR * 0.8)
    x = growl(d, 130, 55, 0.05, 48, ((420, 1), (900, .9), (1800, .5)), 26) * e
    x += thud(d, 38) * 0.9 + bubbles(d, 34, 300, 2000, 0.35) * np.exp(-np.arange(n) / SR)
    return underwater(x, 3600)


def make_death():
    d = 2.6
    n = int(SR * d)
    e = np.minimum(1, np.arange(n) / (SR * 0.05)) * np.exp(-np.arange(n) / SR * 1.1)
    x = growl(d, 170, 38, 0.03, 40, ((380, 1), (800, .6)), 20) * e
    x += bubbles(d, 40, 250, 1500, 0.4) * np.linspace(1, 0.2, n)
    x += thud(d, 45) * 0.0
    return underwater(x, 2400)


def make_ambient():
    d = 2.4
    n = int(SR * d)
    e = np.sin(np.pi * np.arange(n) / n) ** 2
    x = growl(d, 70, 82, 0.05, 25, ((220, 1), (480, .5)), 14) * e * 0.8
    x += bubbles(d, 12, 350, 1400, 0.35)
    return underwater(x, 1800)


for name, fn in list(globals().items()):
    if name.startswith("make_"):
        save(name[5:], fn())
        print("ok", name[5:])
