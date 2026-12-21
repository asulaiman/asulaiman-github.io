# Hogtown Horde sound: cuts, loops and encodes the game's audio from Freesound CC0 recordings.
#   python3 build.py <raw dir of Freesound previews named <id>.mp3> <out dir>
# Writes AAC in .mp4 (Safari decodes it everywhere, Ogg/Opus it does not; .mp4 rather than .m4a so every host serves it):
#   amb.mp4    stereo loop: rain on a Toronto street (redpanda69) under distant Toronto traffic (kyles)
#   horde.mp4  stereo loop: a crowd of zombies groaning (ShangusBurger), its level follows how close the horde is
#   tram.mp4   a TTC streetcar passing, binaural, recorded in Toronto (TRP), bell included
#   sfx.mp4    mono sprite of one-shots, each with several takes; sfx.json maps name -> [[start, duration], ...]
# Levels: one-shots are matched by loudness under a -1 dBFS peak ceiling; the game sets each layer's gain from measured loudness.
# Loops are written as a periodic extension (pad of the loop's own tail before it and head after it), so any window of the
# loop's length is seamless whatever priming delay the AAC decoder leaves in; the game loops between loopStart and loopEnd.
import sys, os, json, subprocess
import numpy as np

RAW, OUT = sys.argv[1], sys.argv[2]
SR = 44100
os.makedirs(OUT, exist_ok=True)

def load(i, ch=1):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{RAW}/{i}.mp3', '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(p, np.float32).copy()
    return a.reshape(-1, ch) if ch > 1 else a

def save(path, a, br):
    a = np.clip(a, -1, 1).astype(np.float32); ch = 1 if a.ndim == 1 else a.shape[1]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-c:a', 'aac', '-b:a', br, '-movflags', '+faststart', path],
                   input=a.tobytes(), check=True)
    print(os.path.basename(path), round(len(a) / SR, 2), 's', os.path.getsize(path) // 1024, 'KB')

def env(a, ms=4):
    k = max(1, int(SR * ms / 1000)); return np.convolve(np.abs(a if a.ndim == 1 else a.mean(1)), np.ones(k) / k, 'same')

def rms(a): return float(np.sqrt(np.mean(np.square(a))) + 1e-9)
def norm_rms(a, db, ceil=-1.0):  # to a loudness, but never past the peak ceiling (short transients would clip)
    a = a * (10 ** (db / 20) / rms(a)); pk = np.abs(a).max(); c = 10 ** (ceil / 20)
    return a * (c / pk) if pk > c else a
def norm_peak(a, db=-1.0): return a * (10 ** (db / 20) / (np.abs(a).max() + 1e-9))

def fade(a, fi=0.004, fo=0.05):
    a = a.copy(); n = len(a); i, o = min(n, int(fi * SR)), min(n, int(fo * SR))
    if i: a[:i] *= np.linspace(0, 1, i)[:, None] if a.ndim > 1 else np.linspace(0, 1, i)
    if o: a[-o:] *= (np.linspace(1, 0, o) ** 2)[:, None] if a.ndim > 1 else np.linspace(1, 0, o) ** 2
    return a

def onsets(a, thr_db=-30, gap=0.12):
    e = env(a); thr = e.max() * 10 ** (thr_db / 20); out, last = [], -1e9
    for i in np.flatnonzero((e[1:] >= thr) & (e[:-1] < thr)):
        if i - last > gap * SR: out.append(int(i)); last = i
    return out

def trim(a, db=-42):
    e = env(a, 10); idx = np.flatnonzero(e > e.max() * 10 ** (db / 20))
    return a[max(0, idx[0] - int(0.01 * SR)): idx[-1] + int(0.03 * SR)] if len(idx) else a

def loop(a, start, L, X=1.5, pad=0.5):
    """a periodic loop of length L seconds from `start`, the tail crossfaded into the head (equal power), padded on both sides"""
    s, n, x, p = int(start * SR), int(L * SR), int(X * SR), int(pad * SR)
    seg = a[s:s + n + x].astype(np.float64); t = np.linspace(0, np.pi / 2, x)
    w_in, w_out = (np.sin(t), np.cos(t)) if seg.ndim == 1 else (np.sin(t)[:, None], np.cos(t)[:, None])
    body = seg[:n].copy(); body[:x] = seg[:x] * w_in + seg[n:n + x] * w_out
    return np.concatenate([body[-p:], body, body[:p]]), pad, pad + L

def pick(cands, k):
    """k takes of even level: drop the loudest and quietest fifth, then spread over what is left"""
    c = sorted(cands, key=rms); c = c[len(c) // 5: len(c) - len(c) // 5] or c
    return [c[int(i * (len(c) - 1) / max(1, k - 1))] for i in range(k)] if len(c) > k else c

meta = {}
# ---------- loops ----------
rain = load(520953, 2); city = load(451074, 2)
a, ls, le = loop(norm_rms(rain, -24) * 1.0, 20, 28)
b, _, _ = loop(norm_rms(city, -24), 60, 28)
save(f'{OUT}/amb.mp4', norm_peak(a + 0.55 * b, -3), '96k'); meta['amb'] = {'loop': [ls, le]}
hd = load(763805, 2); a, ls, le = loop(norm_rms(hd, -20), 1.6, 11.5, 1.2)
save(f'{OUT}/horde.mp4', norm_peak(a, -2), '80k'); meta['horde'] = {'loop': [ls, le]}
tr = load(616611, 2); save(f'{OUT}/tram.mp4', fade(norm_peak(tr, -1.5), 0.3, 1.2), '80k')
e = env(tr.mean(1), 50); meta['tram'] = {'peak': round(float(np.argmax(e)) / SR, 2), 'dur': round(len(tr) / SR, 2)}   # when it is alongside

# ---------- one-shots ----------
S = {}
run = load(575316); steps = [fade(run[o - int(0.008 * SR): o + int(0.2 * SR)], 0.002, 0.07) for o in onsets(run, -26, 0.18)[2:-2]]
S['step'] = [norm_rms(x, -20) for x in pick(steps, 8)]
spl = []
for i, g in ((861369, 0.22), (531566, 0.25)):
    w = load(i); spl += [fade(w[o - int(0.01 * SR): o + int(0.42 * SR)], 0.003, 0.2) for o in onsets(w, -18, g)]
S['splash'] = [norm_rms(x, -19) for x in pick(spl, 5)] + [norm_rms(fade(trim(load(841834))[: int(0.45 * SR)], 0.002, 0.2), -19)]
groans = []
for i in (196718, 196719, 196720, 196721, 196722, 196723, 445993, 445994, 445995, 217263, 217265, 217268, 217271, 754438, 754439, 754440):
    g = trim(load(i)); groans.append(norm_rms(fade(g[: int(2.6 * SR)], 0.01, 0.3), -18))
S['groan'] = groans
cr = load(450719); S['crack'] = [norm_peak(fade(cr[o - int(0.004 * SR): o + int(0.32 * SR)], 0.001, 0.15), -1) for o in onsets(cr, -12, 1.0)[:4]]
def hit(i, which=0):
    w = load(i); os_ = onsets(w, -10, 0.4); o = os_[min(which, len(os_) - 1)]; return fade(w[o - int(0.004 * SR): o + int(0.3 * SR)], 0.001, 0.14)
stick = norm_peak(hit(813416), -1)
S['shot'] = [norm_peak(c + 0.55 * stick[: len(c)] if len(stick) >= len(c) else c, -1) for c in S.pop('crack')]   # puck crack on the stick's slap
S['thwack'] = [norm_peak(hit(816836), -2), norm_peak(hit(813416, 1), -2)]
S['windup'] = [norm_peak(fade(trim(load(i)), 0.01, 0.12), -3) for i in (802462, 422512)]
S['hordeSwell'] = [norm_peak(fade(load(764032)[int(9 * SR): int(21 * SR)], 0.5, 2.0), -1)]
S['tramBell'] = [norm_peak(fade(trim(load(497559))[: int(1.6 * SR)], 0.002, 0.4), -2)]

gap = np.zeros(int(0.15 * SR), np.float32); parts, t, m = [], 0.15, {}
parts.append(gap)
for k, takes in S.items():
    m[k] = []
    for x in takes: m[k].append([round(t, 4), round(len(x) / SR, 4)]); parts += [x.astype(np.float32), gap]; t += len(x) / SR + 0.15
save(f'{OUT}/sfx.mp4', np.concatenate(parts), '80k'); meta['sfx'] = m
json.dump(meta, open(f'{OUT}/sfx.json', 'w'), separators=(',', ':')); print('takes', {k: len(v) for k, v in m.items()})
