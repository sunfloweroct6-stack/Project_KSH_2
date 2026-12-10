import os; os.makedirs('assets', exist_ok=True); os.makedirs('build', exist_ok=True)  # run from the repo root
import numpy as np, wave, subprocess, shutil, os, time

t_start = time.time()
sr = 44100
BPM = 172.8                       # 108 bars * 4 beats -> exactly 150.0 s
step = 60 / BPM / 4               # 16th note
bar = step * 16
SECTIONS = [('intro', 8), ('build', 8), ('dropA', 16), ('break', 8), ('build', 8),
            ('dropB', 16), ('bridge', 8), ('build', 8), ('dropC', 16), ('outro', 12)]
TOTAL = sum(n for _, n in SECTIONS)
DUR = TOTAL * bar
N = int((DUR + 4) * sr)
rng = np.random.default_rng(7)

def z(): return np.zeros(N, dtype=np.float32)
drumL, drumR, bassM = z(), z(), z()
arpL, arpR, leadL, leadR, padL, padR, fxL, fxR = z(), z(), z(), z(), z(), z(), z(), z()
kicks = []

def mix_in(buf, t0, sig, gain=1.0):
    i = int(round(t0 * sr))
    if i < 0 or i >= len(buf): return
    j = min(len(buf), i + len(sig))
    buf[i:j] += (sig[:j - i] * gain).astype(np.float32)

def mix_st(L, R, t0, sig, gain=1.0, pan=0.5):
    a = np.cos(pan * np.pi / 2) * 1.414
    b = np.sin(pan * np.pi / 2) * 1.414
    mix_in(L, t0, sig, gain * a); mix_in(R, t0, sig, gain * b)

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(d * sr)) / sr
def T(g, s): return (g * 16 + s) * step

# ---------- synth primitives ----------
def saw(f, t, maxf=7000.0):
    nh = int(max(1, min(40, maxf // f)))
    out = np.zeros_like(t); ph = 2 * np.pi * f * t
    for k in range(1, nh + 1): out += np.sin(k * ph) / k
    return out * (2 / np.pi)

def square(f, t, maxf=7000.0):
    nh = int(max(1, min(40, maxf // f)))
    out = np.zeros_like(t); ph = 2 * np.pi * f * t
    for k in range(1, nh + 1, 2): out += np.sin(k * ph) / k
    return out * (4 / np.pi)

def adsr(t, length, a=0.003, dec=0.1, sus=0.6, rel=0.05):
    e = np.minimum(1.0, t / a) * (sus + (1 - sus) * np.exp(-t / dec))
    return e * np.where(t > length, np.exp(-(t - length) / rel), 1.0)

# ---------- drums ----------
def make_kick():
    t = tt(0.4)
    f = 48 + 130 * np.exp(-t / 0.028)
    ph = 2 * np.pi * np.cumsum(f) / sr
    body = np.sin(ph) * np.exp(-t / 0.16)
    click = rng.standard_normal(len(t)) * np.exp(-t / 0.003) * 0.35
    return np.tanh(1.6 * (body + click))

def hp_noise(n, order=2):
    return np.diff(rng.standard_normal(n + order), n=order) / (1.4 if order == 1 else 2.4)

def make_snare():
    t = tt(0.3)
    noise = hp_noise(len(t), 1) * np.exp(-t / 0.07) * 0.6
    tone = (np.sin(2 * np.pi * 185 * t) + 0.5 * np.sin(2 * np.pi * 330 * t)) * np.exp(-t / 0.045) * 0.6
    return np.tanh(1.3 * (noise + tone))

def make_hat(d, tau):
    t = tt(d); return hp_noise(len(t)) * np.exp(-t / tau)

def make_clap():
    t = tt(0.25); env = np.zeros_like(t)
    for off in (0, 0.011, 0.022): env += np.where(t >= off, np.exp(-(t - off) / 0.006), 0)
    env += np.where(t >= 0.033, np.exp(-(t - 0.033) / 0.05), 0)
    return hp_noise(len(t), 1) * env * 0.5

def make_tick():
    t = tt(0.06)
    return (np.sin(2 * np.pi * 1900 * t) + 0.6 * np.sin(2 * np.pi * 2850 * t)) * np.exp(-t / 0.008) * 0.5

def make_crash():
    t = tt(2.5)
    return hp_noise(len(t)) * np.exp(-t / 0.7) * 0.6 * np.minimum(1, t / 0.002)

KICK, SNARE = make_kick(), make_snare()
HAT, OHAT = make_hat(0.08, 0.012), make_hat(0.3, 0.09)
CLAP, TICK, CRASH = make_clap(), make_tick(), make_crash()
HV = [0.9, 0.35, 0.6, 0.35]

def do_kick(g, steps, v=1.0):
    for s in steps:
        mix_st(drumL, drumR, T(g, s), KICK, v); kicks.append((T(g, s), v))

def do_snare(g, steps, v=0.8):
    for s in steps: mix_st(drumL, drumR, T(g, s), SNARE, v)

def do_hats(g, mode='16', vol=1.0, open_steps=()):
    for s in range(16):
        if mode == '16': v = HV[s % 4]
        else:
            if s % 2: continue
            v = 1.0 if s % 4 == 2 else 0.5
        sig = OHAT if s in open_steps else HAT
        mix_st(drumL, drumR, T(g, s), sig, 0.22 * v * vol, 0.62 if (s // 2) % 2 else 0.38)

def do_misc(g, sig, steps, v):
    for s in steps: mix_st(drumL, drumR, T(g, s), sig, v)

def snare_roll(g, lb):
    if lb < 4: steps = [4, 12]
    elif lb < 6: steps = list(range(0, 16, 2))
    elif lb == 6: steps = list(range(16))
    else: steps = [i * 0.5 for i in range(32)]
    for s in steps:
        vel = 0.45 + 0.5 * ((lb * 16 + s) / 128)
        mix_st(drumL, drumR, T(g, s), SNARE, vel)

def riser(t0, dur):
    t = tt(dur); x = t / dur
    f = 250 * (16 ** x)
    ph = 2 * np.pi * np.cumsum(f) / sr
    tone = np.sin(ph) * 0.5 + np.sin(ph * 2) * 0.2
    nz = np.diff(rng.standard_normal(len(t) + 1)) * 0.35
    sig = (tone + nz * x) * (x ** 2.2) * 0.6
    mix_st(fxL, fxR, t0, sig, 1.0, 0.5)

# ---------- harmony ----------
ROOTS = [33, 29, 36, 31]                       # A1 F1 C2 G1
OFFS = [(0, 3, 7), (0, 4, 7), (0, 4, 7), (0, 4, 7)]
def chord_of(g): return (g // 2) % 4

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def arp_note(m):
    def f():
        t = tt(0.22); fr = mtof(m)
        sig = 0.7 * square(fr, t, 5000) + 0.3 * saw(fr * 1.003, t, 5000)
        return sig * adsr(t, step * 0.9, a=0.002, dec=0.06, sus=0.15, rel=0.03)
    return cached(('arp', m), f)

def lead_note(m, l):
    def f():
        ln = l * step; t = tt(ln + 0.25); fr = mtof(m)
        sig = 0.6 * saw(fr, t, 6000) + 0.4 * square(fr * 1.004, t, 6000)
        return sig * adsr(t, ln, a=0.004, dec=0.15, sus=0.55, rel=0.06)
    return cached(('lead', m, l), f)

def bass_note(m, l):
    def f():
        ln = l * step; t = tt(ln + 0.1); fr = mtof(m)
        sig = 0.55 * saw(fr, t, 1400) + 0.9 * np.sin(2 * np.pi * (fr / 2) * t)
        sig = np.tanh(1.5 * sig)
        return sig * adsr(t, ln, a=0.004, dec=0.2, sus=0.85, rel=0.03)
    return cached(('bass', m, l), f)

def pad_chord(t0, midis, length, vol):
    for m in midis:
        fr = mtof(m); t = tt(length + 0.6)
        sl = saw(fr * 0.997, t, 1800); sr_ = saw(fr * 1.003, t, 1800)
        e = adsr(t, length, a=0.35, dec=1.0, sus=0.8, rel=0.5)
        mix_in(padL, t0, (0.7 * sl + 0.3 * sr_) * e, vol)
        mix_in(padR, t0, (0.3 * sl + 0.7 * sr_) * e, vol)

ACC = {0, 3, 6, 8, 11, 14}
PAT_A = [0, 2, 1, 2, 3, 2, 1, 2, 0, 2, 1, 2, 3, 2, 3, 1]
PAT_B = [0, 1, 2, 3, 2, 1, 3, 2, 0, 1, 2, 3, 2, 3, 2, 1]

def do_arp(g, pat, vol, octave=0):
    c = chord_of(g); root = ROOTS[c] + 24 + octave
    o0, o1, o2 = OFFS[c]; tones = [o0, o1, o2, o0 + 12]
    for s in range(16):
        a = 1.0 if s in ACC else 0.5
        mix_st(arpL, arpR, T(g, s), arp_note(root + tones[pat[s]]), vol * a, 0.5 + (0.2 if s % 2 == 0 else -0.2))

BASS_A = [(0, 0, 3), (3, 12, 1), (6, 0, 2), (8, 0, 2), (10, 7, 2), (12, 0, 2), (14, 12, 2)]
BASS_B = [(0, 0, 2), (2, 12, 1), (3, 0, 1), (5, 7, 1), (6, 0, 2), (8, 0, 2), (10, 12, 1), (11, 7, 1), (12, 0, 2), (14, 7, 1), (15, 12, 1)]
BASS_SUS = [(0, 0, 8), (8, 0, 8)]
BASS_8TH = [(s, 0, 2) for s in range(0, 16, 2)]

def do_bass(g, pat, vol):
    root = ROOTS[chord_of(g)] + 12
    for s, off, l in pat: mix_in(bassM, T(g, s), bass_note(root + off, l), vol)

MOTIF = [(0, 76, 2), (3, 76, 1), (4, 79, 2), (6, 76, 2), (8, 74, 2), (11, 72, 1), (12, 74, 2), (14, 76, 2),
         (16, 81, 2), (19, 79, 1), (20, 76, 2), (22, 74, 2), (24, 72, 3), (27, 74, 1), (28, 76, 4)]

def do_lead(g, vol, octv=0.0):
    c = chord_of(g)
    for pos, m, l in MOTIF:
        if c == 1 and m == 76: m = 77
        t0 = T(g, 0) + pos * step
        mix_st(leadL, leadR, t0, lead_note(m, l), vol, 0.5)
        if octv > 0: mix_st(leadL, leadR, t0, lead_note(m + 12, l), vol * octv, 0.5)

# ---------- arrangement ----------
def section_of(g):
    acc = 0; bc = 0
    for name, n in SECTIONS:
        if name == 'build': bcount = bc
        if g < acc + n: return name, g - acc, n, (bc if name == 'build' else 0)
        acc += n
        if name == 'build': bc += 1

secs = []
for g in range(TOTAL):
    name, lb, n, bidx = section_of(g)
    secs.append(name)
    fill = (lb == n - 1)
    pair_start = (g % 2 == 0)

    if name == 'intro':
        do_arp(g, PAT_A, 0.35 + 0.65 * lb / 7)
        if pair_start: pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]] + [ROOTS[chord_of(g)] + 36], 2 * bar, 0.7)
        if lb >= 4:
            do_hats(g, '8', 0.6); do_kick(g, [0, 4, 8, 12], 0.7)
        if lb == 7: do_snare(g, [8, 10, 12, 13, 14, 15], 0.7)

    elif name == 'build':
        do_arp(g, PAT_A if bidx == 0 else PAT_B, 1.0)
        if pair_start: pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]], 2 * bar, 0.5)
        if lb < 7: do_kick(g, [0, 4, 8, 12], 0.85)
        snare_roll(g, lb)
        if lb >= 6: do_hats(g, '16', 0.8)
        elif lb >= 4: do_hats(g, '8', 0.7)
        if lb >= 4: do_bass(g, BASS_8TH, 0.6)
        if lb == 0: riser(T(g, 0), 8 * bar)

    elif name in ('dropA', 'dropB', 'dropC'):
        if lb == 0: mix_st(drumL, drumR, T(g, 0), CRASH, 0.5)
        if name == 'dropA':
            do_kick(g, [0, 10]); do_snare(g, [4, 12]); do_hats(g, '16')
            if lb % 2: do_snare(g, [7], 0.22)
            do_bass(g, BASS_A, 1.0); do_arp(g, PAT_A, 0.7); do_lead(g, 0.8)
            padv = 0.3
        elif name == 'dropB':
            do_kick(g, [0, 6, 10]); do_snare(g, [4, 12]); do_snare(g, [7, 15], 0.22)
            do_hats(g, '16', 1.0, (6, 14)); do_misc(g, TICK, [3, 11], 0.3)
            do_bass(g, BASS_B, 1.0); do_arp(g, PAT_B, 0.7)
            do_lead(g, 0.85, 0.5 if lb >= 8 else 0)
            padv = 0.25
        else:
            do_kick(g, [0, 6, 10] + ([14] if lb % 2 else [])); do_snare(g, [4, 12]); do_misc(g, CLAP, [4, 12], 0.5)
            do_hats(g, '16', 1.0, (6, 14)); do_misc(g, TICK, [2, 5, 9, 13], 0.35)
            do_bass(g, BASS_B, 1.05); do_arp(g, PAT_B, 0.8, 0); do_lead(g, 1.0, 0.4)
            padv = 0.35
        if fill: do_snare(g, [13, 14, 15], 0.8)
        if pair_start: pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]], 2 * bar, padv)

    elif name == 'break':
        if lb == 0: mix_st(drumL, drumR, T(g, 0), CRASH, 0.3)
        do_kick(g, [0], 0.7); do_snare(g, [8], 0.6); do_hats(g, '8', 0.6)
        do_bass(g, BASS_SUS, 0.6); do_lead(g, 0.5)
        if lb >= 4: do_arp(g, PAT_B, 0.5)
        if pair_start: pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]] + [ROOTS[chord_of(g)] + 36], 2 * bar, 1.0)

    elif name == 'bridge':
        if lb == 0: mix_st(drumL, drumR, T(g, 0), CRASH, 0.3)
        if lb < 4:
            do_kick(g, [0], 0.8); do_snare(g, [8], 0.7); do_hats(g, '8', 0.7)
            do_bass(g, BASS_SUS, 0.6); do_arp(g, PAT_A, 0.5, 12)
            padv = 1.0
        else:
            do_kick(g, [0, 10]); do_snare(g, [4, 12]); do_hats(g, '16', 0.9)
            do_bass(g, BASS_A, 0.8); do_arp(g, PAT_B, 0.6)
            padv = 0.5
        if pair_start: pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]] + [ROOTS[chord_of(g)] + 36], 2 * bar, padv)

    elif name == 'outro':
        if lb <= 3:
            do_kick(g, [0, 10]); do_snare(g, [4, 12]); do_hats(g, '16')
            do_bass(g, BASS_A, 0.9); do_arp(g, PAT_A, 0.7); padv = 0.3
        elif lb <= 7:
            do_kick(g, [0, 10]); do_snare(g, [4, 12]); do_hats(g, '16', 0.8)
            do_arp(g, PAT_A, 0.7); padv = 0.4
        elif lb <= 9:
            do_kick(g, [0, 8], 0.6); do_hats(g, '8', 0.5); do_arp(g, PAT_A, 0.5); padv = 0.6
        elif lb == 10:
            do_arp(g, PAT_A, 0.35); padv = 0.8
        if lb <= 10 and pair_start:
            ln = bar if g == 106 else 2 * bar
            pad_chord(T(g, 0), [ROOTS[chord_of(g)] + 24 + o for o in OFFS[chord_of(g)]], ln, padv)
        if lb == 10 and not pair_start: pass
        if lb == 11:   # final hit: A minor
            t0 = T(g, 0)
            do_kick(g, [0], 1.0); mix_st(drumL, drumR, t0, CRASH, 0.7)
            pad_chord(t0, [57, 60, 64, 69], 1.0 * bar, 1.0)
            mix_st(leadL, leadR, t0, lead_note(81, 12), 0.8, 0.5)
            mix_in(bassM, t0, bass_note(45, 12), 1.0)

# ---------- sidechain, echo, master ----------
def duck_curve(depth, tau):
    d = np.ones(N, dtype=np.float32)
    n = int(0.35 * sr); t = np.arange(n) / sr
    for tk, v in kicks:
        i = int(round(tk * sr)); j = min(N, i + n)
        seg = 1 - depth * min(1, v) * np.exp(-t[:j - i] / tau)
        d[i:j] = np.minimum(d[i:j], seg.astype(np.float32))
    return d

def delay(x, d):
    y = np.zeros_like(x); y[d:] = x[:-d]; return y

def pingpong(L, R, d, g, taps):
    oL, oR = L.copy(), R.copy(); cL, cR = L, R
    for _ in range(taps):
        cL, cR = g * delay(cR, d), g * delay(cL, d)
        oL += cL; oR += cR
    return oL, oR

dP, dB, dA, dL = duck_curve(0.65, 0.12), duck_curve(0.45, 0.07), duck_curve(0.35, 0.08), duck_curve(0.2, 0.08)
padL *= dP; padR *= dP; bassM *= dB; arpL *= dA; arpR *= dA; leadL *= dL; leadR *= dL
d3 = int(3 * step * sr)
arpL, arpR = pingpong(arpL, arpR, d3, 0.3, 2)
leadL, leadR = pingpong(leadL, leadR, d3, 0.45, 3)

L = drumL * 0.9 + bassM * 0.55 + arpL * 0.28 + leadL * 0.30 + padL * 0.14 + fxL * 0.5
R = drumR * 0.9 + bassM * 0.55 + arpR * 0.28 + leadR * 0.30 + padR * 0.14 + fxR * 0.5

n_out = int(DUR * sr)
L, R = L[:n_out].astype(np.float64), R[:n_out].astype(np.float64)
ref = np.percentile(np.abs(np.concatenate([L, R])), 99.9)
L, R = np.tanh(L / ref * 0.95), np.tanh(R / ref * 0.95)
pk = max(np.abs(L).max(), np.abs(R).max()); L, R = L / pk * 0.93, R / pk * 0.93
fade = int(0.3 * sr); ramp = np.linspace(1, 0, fade)
L[-fade:] *= ramp; R[-fade:] *= ramp

# per-section loudness report
acc = 0
for name, n in SECTIONS:
    a, b = int(acc * bar * sr), int((acc + n) * bar * sr)
    print(f"{name:7s} bars {acc:3d}-{acc+n-1:3d}  RMS {np.sqrt(np.mean(L[a:b]**2)):.3f}")
    acc += n

pass
wav_path = 'build/rhythm_rush.wav'
pcm = (np.stack([L, R], axis=1) * 32767).astype(np.int16)
with wave.open(wav_path, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
print("duration:", len(pcm) / sr, "sec; render time", round(time.time() - t_start, 1), "s")

out = 'assets/rhythm_rush.wav'
if shutil.which('ffmpeg'):
    out = 'assets/rhythm_rush.mp3'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav_path, '-b:a', '192k', out], check=True)
else:
    shutil.copy(wav_path, out)
print("saved:", out, os.path.getsize(out) // 1024, "KB")
