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

def squash(a, thr_db=-30, ratio=3.0):  # a soft compressor: brings up the quiet body of a sound under its peaks
    e = np.maximum(env(a, 15), 1e-6); thr = e.max() * 10 ** (thr_db / 20)
    g = np.where(e > thr, (e / thr) ** (1 / ratio - 1), 1.0); return a * (g[:, None] if a.ndim > 1 else g)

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

# ---------- music: a dark drone under the run, and chase drums that rise as the horde closes in ----------
dr = load(674735, 2); a, ls, le = loop(norm_rms(dr, -24), 6, 30, 3.0)
save(f'{OUT}/drone.mp4', a, '64k'); meta['drone'] = {'loop': [ls, le]}
dm = load(877282, 2); beat = 60 / 140; o0 = onsets(dm.mean(1), -10, 0.1)[0] / SR   # 140 bpm: cut 64 beats on the grid
a, ls, le = loop(norm_rms(dm, -20), o0 + 16 * beat - 0.01, 64 * beat, 0.02)
save(f'{OUT}/drums.mp4', a, '80k'); meta['drums'] = {'loop': [ls, le]}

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
def sat(a, k): return np.tanh(k * norm_peak(a, 0)) / np.tanh(k)   # soft saturation: a 2 ms spike no longer sets the level
S['shot'] = [norm_peak(sat(c + 0.8 * stick[: len(c)] if len(stick) >= len(c) else c, 6), -1) for c in S.pop('crack')]   # the crack, given body   # puck crack on the stick's slap
S['thwack'] = [norm_peak(sat(hit(i, w), 3), -2) for i, w in ((816836, 0), (813416, 1))]
S['windup'] = [norm_peak(fade(trim(load(i)), 0.01, 0.12), -3) for i in (802462, 422512)]
S['hordeSwell'] = [norm_peak(fade(load(764032)[int(9 * SR): int(21 * SR)], 0.5, 2.0), -1)]
S['tramBell'] = [norm_peak(fade(trim(load(497559))[: int(1.6 * SR)], 0.002, 0.4), -2)]

# ---------- step 2: the rest of the game's sounds ----------
def cut(i, t0, t1, fi=0.003, fo=0.08): w = load(i); return fade(w[int(t0 * SR): int(t1 * SR)], fi, fo)
def shots(i, thr, gap, L, n=None, pre=0.006, fo=0.1):
    w = load(i); return [fade(w[max(0, o - int(pre * SR)): o + int(L * SR)], 0.002, fo) for o in onsets(w, thr, gap)][:n]
S['howl'] = [norm_rms(squash(fade(trim(load(i))[: int(3.6 * SR)], 0.05, 0.8), -32, 3), -14) for i in (558720, 558722, 558724, 558719)]   # squashed so it carries over the rain   # far-off yips and howls
S['yelp'] = [norm_rms(squash(fade(trim(load(i))[: int(0.9 * SR)], 0.002, 0.3), -30, 3), -13) for i in (452180, 735365)]
S['bell'] = [norm_peak(fade(trim(load(i))[: int(1.3 * SR)], 0.001, 0.5), -3) for i in (383595, 323129)]
S['brake'] = [norm_peak(fade(trim(load(187343)), 0.002, 0.08), -6)]
S['crash'] = [norm_rms(fade(trim(load(i)), 0.002, 0.25), -16) for i in (534156, 534157, 534158)]
S['horn'] = [norm_peak(x, -3) for x in shots(457425, -14, 0.9, 0.75, 3, 0.01, 0.12)]
S['carPass'] = [norm_peak(fade(trim(load(462862)), 0.3, 0.8), -2)]
S['thunder'] = [norm_peak(cut(744716, 0.5, 8.5, 0.01, 2.5), -1), norm_peak(cut(744720, 4.0, 12.0, 0.3, 2.5), -1), norm_peak(cut(744719, 0.2, 8.0, 0.2, 2.5), -1)]
S['whoosh'] = [norm_rms(x, -20) for x in [fade(trim(load(494796)), 0.002, 0.1)] + shots(495390, -14, 0.6, 0.45, 5, 0.02, 0.15)]
S['grunt'] = [norm_rms(fade(trim(load(i)), 0.002, 0.06), -20) for i in (808213, 808215, 808216, 507730)]
S['skid'] = [norm_rms(fade(trim(load(i))[: int(0.9 * SR)], 0.005, 0.25), -21) for i in (630008, 504379, 504357)]
S['hurt'] = [norm_rms(fade(trim(load(i)), 0.002, 0.06), -17) for i in (547193, 547201, 547207)]
S['hit'] = [norm_peak(fade(trim(load(276600))[: int(0.4 * SR)], 0.001, 0.15), -2)]
S['bite'] = [norm_peak(fade(trim(load(445987)), 0.002, 0.08), -2)]
S['token'] = [norm_rms(fade(trim(load(i))[: int(0.7 * SR)], 0.001, 0.3), -20) for i in (510731, 510732)]
S['puckGet'] = [norm_peak(x, -3) for x in shots(118604, -10, 1.0, 0.25, 4, 0.004, 0.1)]
sip = load(336542); o = onsets(sip, -6, 0.3)[-1]; S['coffee'] = [norm_rms(fade(sip[o - int(0.15 * SR): o + int(0.55 * SR)], 0.02, 0.2), -20)]
S['chime'] = [norm_peak(fade(trim(load(720572)), 0.002, 0.4), -3)]   # the old TTC subway chime
S['stinger'] = [norm_peak(fade(trim(load(725225)), 0.002, 2.0), -2)]   # game over
S['dry'] = [norm_peak(fade(trim(load(881271))[: int(0.35 * SR)], 0.001, 0.08), -4)]
meta['carPass'] = {'peak': round(float(np.argmax(env(S['carPass'][0], 50))) / SR, 2)}

gap = np.zeros(int(0.15 * SR), np.float32); parts, t, m = [], 0.15, {}
parts.append(gap)
for k, takes in S.items():
    m[k] = []
    for x in takes: m[k].append([round(t, 4), round(len(x) / SR, 4)]); parts += [x.astype(np.float32), gap]; t += len(x) / SR + 0.15
save(f'{OUT}/sfx.mp4', np.concatenate(parts), '80k'); meta['sfx'] = m
json.dump(meta, open(f'{OUT}/sfx.json', 'w'), separators=(',', ':')); print('takes', {k: len(v) for k, v in m.items()})
