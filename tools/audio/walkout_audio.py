"""Sound for the walk out: PA announcer clips and an original, fully synthesized music bed timed to walkout.js (ICE 2.45, STOP 6.55, NAME 7.9).
Voice: Kokoro v1.0 (open model, Apache 2.0), stock voice am_michael, not a real person. Needs: pip install kokoro-onnx, ffmpeg, and
kokoro-v1.0.fp16.onnx + voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx releases) in $KOKORO.   python3 tools/audio/walkout_audio.py [bed|voice]"""
import numpy as np, os, sys, subprocess
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../audio'); what = sys.argv[1] if len(sys.argv) > 1 else 'all'; rng = np.random.default_rng(4)
def save(name, x, kb):
    x = np.clip(x, -1, 1); p = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kb}k', os.path.join(OUT, name + '.mp3')], input=x.astype(np.float32).tobytes(), check=True)
def filt(x, lo=None, hi=None, n=2):  # smooth band pass in the frequency domain
    N = len(x) + SR//4; X = np.fft.rfft(x, N, axis=0); f = np.fft.rfftfreq(N, 1/SR) + 1e-9; H = np.ones(len(f))
    if lo: H *= 1/np.sqrt(1 + (lo/f)**(2*n))
    if hi: H *= 1/np.sqrt(1 + (f/hi)**(2*n))
    return np.fft.irfft(X*(H if x.ndim == 1 else H[:, None]), N, axis=0)[:len(x)]
def room(x, T=1.7, wet=.3, hi=4200, pre=.03):  # arena: a few slaps off the far end, then a long tail, different left and right
    n = int(SR*(T + .3)); t = np.arange(n)/SR; out = np.zeros((len(x) + n, 2))
    for c in (0, 1):
        ir = filt(rng.standard_normal(n)*np.exp(-6.9*t/T), 160, hi); ir[:int(SR*pre)] = 0; ir /= np.sqrt((ir**2).sum())
        for d, g in ((.093 + .011*c, .5), (.171 - .009*c, .34), (.262 + .013*c, .2)): ir[int(d*SR)] += g
        N = len(x) + n; w = np.fft.irfft(np.fft.rfft(x, N)*np.fft.rfft(ir, N), N); out[:, c] = w*wet; out[:len(x), c] += x
    return out

def kokoro():
    from kokoro_onnx import Kokoro; M = os.environ.get('KOKORO', '/tmp/tts'); return Kokoro(M + '/kokoro-v1.0.fp16.onnx', M + '/voices-v1.0.bin')
def shout(T, text, voice, speed, hold=0, semi=0, lift=0, wide=1.25, where=.45):
    """one phrase, delivered harder than the model does it: pitch moves more, sits `semi` semitones off stock, and the last big vowel is held `hold` seconds while the pitch climbs `lift` semitones"""
    import pyworld as pw; a, sr = T.create(text, voice=voice, speed=speed, lang='en-us'); k = np.flatnonzero(np.abs(a) > .012); a = a[max(0, k[0] - 500):k[-1] + 900].astype(np.float64)
    f, t = pw.harvest(a, sr, f0_floor=60, f0_ceil=420, frame_period=5); sp = pw.cheaptrick(a, f, t, sr); ap = pw.d4c(a, f, t, sr); v = f > 0; md = np.median(f[v]); f[v] = md*(f[v]/md)**wide*2**(semi/12); n = len(f); idx = np.arange(n, dtype=float); g = np.zeros(n)
    if hold:
        ap_ = np.concatenate([a, np.zeros(960)]); e = np.array([np.sqrt((ap_[int(i*.005*sr):int(i*.005*sr) + 480]**2).mean() + 1e-12) for i in range(n)]); ok = v & (e > .4*e[v].max()); r = np.flatnonzero(ok); end = r[-1]; st = end
        while st > 0 and ok[st - 1]: st -= 1
        m0, m1 = st + (end - st)*where, st + (end - st)*(where + .26); h = int(hold/.005); mid = np.linspace(m0, m1, h + int(m1 - m0)); idx = np.concatenate([np.arange(0, m0), mid, np.arange(m1, n)]); L = len(np.arange(0, m0)); u = np.clip((np.arange(len(idx)) - (L - 14))/(h*.4 + 14), 0, 1); u = u*u*(3 - 2*u); tail = np.clip((np.arange(len(idx)) - (L + len(mid)*.8))/(len(mid)*.35 + 8), 0, 1)
        g = lift*u - 2.5*tail**1.5 + .22*u*np.sin(2*np.pi*5.4*.005*np.arange(len(idx)))
    q = np.clip(np.round(idx).astype(int), 0, n - 1); lo = np.floor(idx).astype(int).clip(0, n - 1); hi = (lo + 1).clip(0, n - 1); w = (idx - lo)[:, None]; F = np.where(f[q] > 0, f[q]*2**(g/12), 0); y = pw.synthesize(F, np.exp((1 - w)*np.log(sp[lo] + 1e-16) + w*np.log(sp[hi] + 1e-16)), ap[q].copy(order='C'), sr, 5)
    return np.interp(np.arange(0, len(y), sr/SR), np.arange(len(y)), y)
def squash(a, lo, hi, drive=1.6):  # even it out, then push it
    a = filt(a, lo, hi); e = np.sqrt(filt(a*a, None, 12).clip(1e-7)); e = np.maximum(e, .12*e.max()); a = a/e*.2; return np.tanh(a*drive)*.7
# ---- recorded reads (openai.fm, OpenAI's voice demo; the reads are in tools/audio/src). They replace the Kokoro clips of the same name.  python3 walkout_audio.py reads <voice> [outdir]
CUTS = {  # where each line sits in each file, in seconds
    'ash': dict([('intro', (0, 2.68)), ('pos-center', (3.14, 4.62)), ('pos-leftWing', (4.96, 6.28)), ('pos-rightWing', (6.72, 8.28)), ('pos-defenseMen', (8.68, 9.96)), ('pos-goalie', (10.22, 11.34)), ('42+80', (11.94, 14.36)), ('name-moose', (14.8, 16.98)), ('name-flappy', (17.34, 19.42)), ('name-gordy', (19.78, 22.36)), ('name-gumbo', (22.66, 25.42))]),
    'ballad': dict([('tv-roar', (0, 1.8)), ('tv-moose', (2.05, 4.65)), ('tv-flappy', (4.8, 7.15)), ('tv-gordy', (7.42, 9.8)), ('tv-gumbo', (10.2, 12.6))]),  # the play-by-play guy: Walt "Thunder" Callahan, an original character. Lines by ChatGPT
    'cedar': dict([('intro', (0, 2.42)), ('pos-center', (2.88, 3.88)), ('pos-leftWing', (4.22, 5.34)), ('pos-rightWing', (5.76, 7.08)), ('pos-defenseMen', (7.52, 8.76)), ('pos-goalie', (8.98, 10.1)), ('42+80', (10.38, 12.26)), ('name-moose', (12.68, 14.26)), ('name-flappy', (14.56, 15.9)), ('name-gordy', (16.34, 18.3)), ('name-gumbo', (18.68, 20.6))]),
    'verse': dict([('intro', (0, 2.42)), ('pos-center', (2.76, 3.82)), ('pos-leftWing', (4.12, 5.4)), ('pos-rightWing', (5.74, 6.94)), ('pos-defenseMen', (7.28, 8.64)), ('pos-goalie', (8.98, 10.08)), ('no-42', (10.68, 11.86)), ('no-80', (12.12, 12.92)), ('name-moose', (13.36, 15.52)), ('name-flappy', (16.04, 17.94)), ('name-gordy', (18.38, 20.58)), ('name-gumbo', (20.88, 22.88))]),
}
if what == 'reads':
    who = sys.argv[2]; OUT = sys.argv[3] if len(sys.argv) > 3 else OUT; f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src', who + '.flac'); a = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); booth = any(k.startswith('tv') for k in CUTS[who]); cut = dict(CUTS[who])
    if '42+80' in cut:  # the two numbers run together: split them at the quietest moment in the middle
        s0, s1 = cut.pop('42+80'); m = np.arange(s0 + (s1 - s0)*.4, s0 + (s1 - s0)*.72, .005); q = m[np.argmin([np.sqrt((a[int(t*SR) - 500:int(t*SR) + 500]**2).mean()) for t in m])]; cut['no-42'] = (s0, q); cut['no-80'] = (q, s1)
    for k, (s0, s1) in cut.items():
        x = a[int(s0*SR):int(s1*SR)].copy(); e = np.abs(x); on = np.flatnonzero(filt(e, None, 40) > .02*np.quantile(e, .995)); x = x[max(0, on[0] - 600):on[-1] + 900]; r = min(400, len(x)//4); x[:r] *= np.linspace(0, 1, r); x[-r:] *= np.linspace(1, 0, r)
        x = squash(x, *((160, 7500, 1.35) if booth else (95, 8000, 1.45))); x = x + (.25*filt(x, 2200, 5500) if booth else .35*filt(x, 1500, 4500))
        if booth: y = room(x*.6, .5, .05); y = np.concatenate([y, np.zeros((max(0, len(x) + int(1.8*SR) - len(y)), 2))])
        else: y = room(x*.6, 1.5, .24)
        save(k, y*.85/np.abs(y).max(), 64); print(k, round(len(x)/SR, 2))
if what in ('all', 'voice'):
    T = kokoro(); PA, TV = 'am_michael', 'am_fenrir'; D = {}
    def pa(name, parts, gap=.05):  # arena speakers
        a = np.concatenate([np.concatenate([shout(T, *(p[0], PA, p[1]), hold=p[2] if len(p) > 2 else 0, semi=-.6, lift=p[3] if len(p) > 3 else 0, where=p[4] if len(p) > 4 else .45, wide=p[5] if len(p) > 5 else 1.25), np.zeros(int(SR*gap))]) for p in parts]); a = squash(a, 105, 7000, 1.7); a = a + .45*filt(a, 1500, 4500); D[name] = round(len(a)/SR, 2); y = room(a*.6, 1.5, .24); save(name, y*.85/np.abs(y).max(), 64)
    def tv(name, text, speed=1.0):  # the broadcast booth: close headset mic, hardly any room
        a = squash(shout(T, text, TV, speed, semi=1.2, wide=1.5), 170, 6500, 1.5); a = a + .3*filt(a, 2200, 5000); D[name] = round(len(a)/SR, 2); y = room(a*.6, .5, .05); y = np.concatenate([y, np.zeros((len(a) + int(1.8*SR) - len(y), 2))]); save(name, y*.8/np.abs(y).max(), 64)
    pa('intro', [('Here come your Astroneers!', .92, .45, 2)])
    for k, t in dict(center='Starting at center!', leftWing='Starting at left wing!', rightWing='Starting at right wing!', defenseMen='Starting on defense!', goalie='Starting in goal!').items(): pa('pos-' + k, [(t, .95)])
    # each name in one breath (cut into words it stops sounding like a name). No "the Second" for Moose, Connor's call
    pa('name-moose', [('Moose McBroom!', .9, .3, 2, .45, 1.15)]); pa('name-flappy', [('Flappy Beef!', .8, .95, 3)]); pa('name-gordy', [('Gordy Mapple-toes!', .84, .7, 3), ('Junior!', .9, .12, 1)]); pa('name-gumbo', [('Gumbo Slice!', .82, .8, 3), ('Junior!', .9, .12, 1)])
    tv('tv-roar', 'Oh, listen to this building!')
    for k, t in dict(moose='The Moose is loose, and this place is going crazy!', flappy="Flappy's on the ice, and the roof is coming off!", gordy='Gordy is here, and everybody is on their feet!', gumbo="Gumbo's ready! Hang on to your seats!").items(): tv('tv-' + k, t)
    ones = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); tens = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split()
    for i in map(int, os.environ.get('NOS', ' '.join(map(str, range(1, 100)))).split()): pa('no-%d' % i, [(('Number, ' if i in (70, 80, 88, 90) else 'Number ') + (ones[i] if i < 20 else tens[i//10] + ('-' + ones[i % 10] if i % 10 else '')) + '!', .9 if i in (70, 80, 88, 90) else .96)])
    print(D)

if what in ('all', 'crowd'):  # crowd.mp3: a full building made of real-sounding voices. Hundreds of separate yells, near and far, over a roar; its own file so it plays with any song and keeps going until the walk out is closed
    T_ = kokoro(); L_ = 29.; n = int(SR*L_); tm = np.arange(n)/SR; lv = np.interp(tm, [0, .8, 2.3, 2.55, 3.6, 4.9, 6.3, 6.65, 7.6, 7.95, 8.5, 11, 14, 20, 27, 29], [.3, .42, .62, 1.25, 1.05, .72, .72, 1.1, .8, 1.6, 1.5, 1.2, .95, .7, .55, 0]); clips = []
    vs = T_.get_voices(); vs = [vs[i] for i in rng.permutation(len(vs))[:34]]
    for v in vs:
        for w_ in ('Wooo!', 'Yeaaah!', "Let's go!", 'Woo hoo!', 'Ahhhh!', 'Come on boys!'):
            if rng.random() < .3: continue
            try: x = shout(T_, w_, v, rng.uniform(.75, 1.05), hold=rng.uniform(.1, .7), semi=rng.uniform(2, 6), lift=rng.uniform(0, 4))
            except Exception: continue
            if len(x) > 4000: x = np.tanh(2.6*x/np.abs(x).max()); k = min(1500, len(x)//4); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); clips.append(filt(x, 260, 5200))
    print(len(clips), 'yells'); far = [filt(x, 300, 1900) for x in clips]; o = np.zeros((n + SR*3, 2)); w = np.zeros(n + SR*3); cdf = np.cumsum(lv**1.6); cdf /= cdf[-1]
    for i in range(2600):
        near = i < 230; x = (clips if near else far)[rng.integers(len(clips))]; q = rng.uniform(.84, 1.22); x = np.interp(np.arange(0, len(x) - 1, q), np.arange(len(x)), x); at = int(np.searchsorted(cdf, rng.random())); at = max(0, at - int(rng.uniform(0, .25)*SR)); x = x[:n - at]; g = (rng.uniform(.05, .13) if near else rng.uniform(.03, .075))*(.5 + .5*lv[min(n - 1, at)]); p = rng.uniform(.08, .92); o[at:at + len(x), 0] += x*g*(1 - p); o[at:at + len(x), 1] += x*g*p; w[at:at + len(x)] += x*g*(.35 if near else .9)
    o = o[:n]; o += .5*room(w[:n], 2.1, 1, 4600)[:n] - .5*w[:n, None]
    for c in (0, 1): z = rng.standard_normal(n); sl = np.clip(1 + .5*filt(rng.standard_normal(n), None, 4)*100, .6, 1.5); o[:, c] += (filt(z, 350, 1200) + .55*filt(z, 1200, 3000) + .16*filt(z, 3000, 7000))*lv*sl*.1
    for at in np.arange(NAME_ := 8.4, 26, 1.02): t = np.arange(int(SR*.12))/SR; [o.__setitem__((slice(i0 := int((at + rng.normal(0, .035))*SR), i0 + len(t)), slice(None)), o[i0:i0 + len(t)] + (filt(rng.standard_normal(len(t))*np.exp(-t*45), 700, 5000)*.05)[:, None]*[1 - p, p]) for p in rng.uniform(.1, .9, 34)]  # clapping along
    o *= .5/np.quantile(np.abs(o), .999); save('crowd', np.tanh(o*1.25)*.8, 96); print('crowd', os.path.getsize(os.path.join(OUT, 'crowd.mp3'))//1024, 'KB')

if what in ('all', 'bed'):
    ICE, STOP, NAME, END = 2.45, 6.55, 7.9, 15.0; N = int(SR*END); mix = np.zeros((N, 2)); wet = np.zeros(N); B = (STOP - ICE)/10  # 146 beats a minute
    def put(x, t, g=1, pan=0, send=.0):
        i = int(t*SR); x = x[:N - i]; mix[i:i + len(x), 0] += x*g*min(1, 1 - pan); mix[i:i + len(x), 1] += x*g*min(1, 1 + pan); wet[i:i + len(x)] += x*g*send
    tt = lambda d: np.arange(int(SR*d))/SR
    def kick(d=.5): t = tt(d); return np.tanh(2.4*np.sin(2*np.pi*(46*t + 9*(1 - np.exp(-t*26))))*np.exp(-t*8.5)) + .25*filt(rng.standard_normal(len(t))*np.exp(-t*260), 1500)
    def snare(d=.45): t = tt(d); return .8*np.sin(2*np.pi*(188*t + 2*(1 - np.exp(-t*40))))*np.exp(-t*22) + 1.0*filt(rng.standard_normal(len(t))*np.exp(-t*13), 900, 9500)
    def hat(d=.09): t = tt(d); return filt(rng.standard_normal(len(t))*np.exp(-t*60), 7000)
    def crash(d=3): t = tt(d); return filt(rng.standard_normal(len(t))*(np.exp(-t*1.7) + .8*np.exp(-t*14)), 2600, 13000)
    def boom(d=2.6): t = tt(d); return np.tanh(1.8*np.sin(2*np.pi*(33*t + 11*(1 - np.exp(-t*7))))*np.exp(-t*1.9))
    def tom(f, d=.6): t = tt(d); return np.sin(2*np.pi*(f*t + 5*(1 - np.exp(-t*18))))*np.exp(-t*7) + .2*filt(rng.standard_normal(len(t))*np.exp(-t*40), 300, 3000)
    def saw(f, t): return sum(np.sin(2*np.pi*f*k*t + k)/k for k in range(1, int(min(26, 9000/f))))
    def chord(root, d, mute=False):  # power chord, two amps panned apart
        t = tt(d); out = []
        for det in (-.0021, .0024):
            x = sum(g*saw(f*(1 + det*s), t) for f, g, s in ((root, 1, 1), (root*1.4983, .8, -1), (root*2, .55, 1.6))); env = np.exp(-t*(16 if mute else .75))*np.minimum(1, t*600)*np.clip((d - t)*70, 0, 1)
            x = np.tanh(3.2*filt(x, 90, 5000)*env); out.append(filt(np.tanh(1.7*x), 85, 3900, 3) + .25*filt(x, 1500, 3200))
        return out
    def gtr(root, at, d, g=.17, mute=False):
        for x, p in zip(chord(root, d, mute), (-.75, .75)): put(x, at, g, p, .16)
        t = tt(d); put(np.tanh(1.5*saw(root/2, t)*np.exp(-t*(9 if mute else .6))*np.clip((d - t)*70, 0, 1))*.5, at, .3)
    E, G_, A, D_, C_ = 82.41, 98.0, 110.0, 73.42, 65.41
    # the crowd's own voice: a few dozen people yelling "Hey!" together, each a bit early, late, high or low
    T_ = kokoro(); men = [v for v in T_.get_voices() if v[:2] in ('am', 'bm', 'af', 'bf')][:22]
    def gang(text, d):
        o = np.zeros((int(SR*(d + .8)), 2))
        for i, v in enumerate(men):
            x = shout(T_, text, v, 1.0, semi=rng.uniform(1, 4)); x = filt(np.tanh(2.2*x/np.abs(x).max()), 250, 4800)
            for _ in range(3): r = rng.uniform(.94, 1.06); y = np.interp(np.arange(0, len(x), r), np.arange(len(x)), x)[:int(SR*d)]; k = int(SR*rng.uniform(0, .055)); p = rng.uniform(.15, .85); o[k:k + len(y)] += y[:, None]*[1 - p, p]
        return o/np.abs(o).max()
    HEY = gang('Hey!', .5); GO = gang("Let's go boys!", 1.3)
    def yell(x, at, g): i = int(at*SR); x = x[:N - i]; mix[i:i + len(x)] += x*g; wet[i:i + len(x)] += x.mean(1)*g*.55
    def horn(at, d, g):  # goal horn: three big air horns, slightly out of tune with each other
        t = tt(d + .35); env = np.minimum(1, t/.05)*np.clip((d + .3 - t)/.3, 0, 1)
        for f, p in ((155.6, 0), (233.1, -.45), (277.2, .45), (311.1, 0)):
            for q in (.996, 1.004): x = np.tanh(2.6*saw(f*q*1, t)*env); put(filt(x, 120, 3400)*env, at, g*.5, p, .5)
    def chug(root, at, n, step, g=.15):
        for k in range(n): gtr(root, at + k*step, step*.92, g*(1 if k % 2 == 0 else .82), True)
    def lead(notes, t0, g=.075):  # a doubled lead line on top, the part you hum
        for at, f, ln in notes:
            t = tt(ln*B*.97); vb = 1 + .006*np.sin(2*np.pi*5.8*t)*np.clip(t*5 - .6, 0, 1)
            for det, p in ((.997, -.35), (1.004, .35)): ph = np.cumsum(f*det*vb)/SR; x = sum(np.sin(2*np.pi*k*ph)/k for k in range(1, 12)); put(filt(np.tanh(3*x), 250, 5200)*np.minimum(1, t*90)*np.clip((ln*B*.97 - t)*40, 0, 1), t0 + at*B, g, p, .4)
    if os.environ.get('STYLE') == 'rock':  # the earlier guitar version
      # tunnel: lights down. low drone, a heartbeat that keeps speeding up, a riser, then a gap of nothing right before the drop
      GAP = .13; t = tt(ICE - GAP); r = t/t[-1]; put(filt(saw(41.2, t)*.5 + saw(41.35, t)*.5, None, 170)*(.4 + .6*r)*np.minimum(1, t*4)*np.clip((t[-1] - t)*60, 0, 1), 0, .5, 0, .2)
      at, st = .05, .42
      while at < ICE - GAP - .04: u = at/ICE; put(kick(.32), at, .5 + .35*u, 0, .3); st = max(.1025, .44*(1 - u)**.8); (put(snare(.2), at, .5*(u - .45), 0, .4) if u > .5 else None); at += st
      ph = np.cumsum(165*2**(r*2.2))/SR; put((np.sin(2*np.pi*ph) + .5*np.sin(4*np.pi*ph) + .3*np.sin(6*np.pi*ph))*r**2.2, 0, .13, 0, .5); put(filt(rng.standard_normal(len(t)), 500, 8000)*r**3, 0, .26, 0, .3)
      def drums(t0, beats, big=True):
          for b_ in range(beats):
              put(kick(.35), t0 + b_*B, .78, 0, .05)
              if b_ % 2: put(snare(), t0 + b_*B, .62, 0, .35)
              if b_ % 4 == 3: put(kick(.3), t0 + (b_ + .5)*B, .62)
              for h in (0, .5): put(hat(), t0 + (b_ + h)*B, .26 if h else .18, .3 if h else -.3)
              if b_ % 4 == 0 and b_: put(crash(1.4), t0 + b_*B, .16, -.3, .1)
      E4, G4, A4, B4, D5, E5 = 329.6, 392., 440., 493.9, 587.3, 659.3
      # the drop: he hits the ice
      put(boom(), ICE, .85, 0, .25); put(crash(), ICE, .42, -.2, .2); put(crash(), ICE, .32, .3, .2); horn(ICE, 1.25, .16)
      drums(ICE, 10); gtr(E, ICE, .95*B*2, .19); chug(E, ICE + 2*B, 4, B/2); gtr(G_, ICE + 4*B, B*.95, .18); gtr(A, ICE + 5*B, B*.95, .18); chug(E, ICE + 6*B, 4, B/2); gtr(D_*2, ICE + 8*B, B*.95, .18); gtr(C_*2, ICE + 9*B, B*.95, .18)
      for b_ in (3, 5, 7, 9): yell(HEY, ICE + b_*B - .03, .3)
      for i_, f_ in enumerate((190, 170, 150, 125)): put(tom(f_), ICE + (9 + i_*.25)*B, .5, .45 - .3*i_, .2)
      # skates: a cut per stride, then the hockey stop
      for i, at in enumerate((2.62, 3.3, 3.88, 4.42, 4.94, 5.45)): t = tt(.34); put(filt(rng.standard_normal(len(t)), 1800, 8000)*np.sin(np.pi*np.minimum(1, t/.34))**1.5*(1 + .5*np.sin(2*np.pi*31*t)), at, .17, (-1)**i*.3, .15)
      t = tt(1.0); put(filt(rng.standard_normal(len(t)), 900, 9000)*np.minimum(1, t*9)*np.exp(-np.maximum(0, t - .2)*5.2), STOP - .22, .5, 0, .25)
      put(boom(1.8), STOP, .8, 0, .3); gtr(E, STOP, 1.1, .15); put(crash(2), STOP, .26, .3, .2)
      # stop-time: drum roll and a second riser up to his name, with another breath before it lands
      at = STOP + .3
      while at < NAME - .12: u = (at - STOP - .3)/(NAME - STOP - .3); put(snare(.2), at, .14 + .34*u*u, 0, .3); put(kick(.2), at, .2 + .3*u); at += B/4 if u < .6 else B/6
      t = tt(1.05); r = t/t[-1]; put(filt(rng.standard_normal(len(t)), 700, 9000)*r**2.6, NAME - 1.15, .3, 0, .3); ph = np.cumsum(220*2**(r*2))/SR; put(np.tanh(2*np.sin(2*np.pi*ph))*r**2.4, NAME - 1.15, .09, 0, .5)
      # his name: horn, full band, the tune, and the whole building on every "Hey!"
      put(boom(3), NAME, 1.0, 0, .3); put(crash(), NAME, .46, .2, .25); put(crash(), NAME + .01, .38, -.4, .25); horn(NAME, 2.3, .15); drums(NAME, 14)
      for b0, root in ((0, E), (4, G_), (6, A), (8, C_*2), (12, D_*2)): L_ = {0: 4, 4: 2, 6: 2, 8: 4, 12: 2}[b0]; gtr(root, NAME + b0*B, B*1.9, .185); (chug(root, NAME + (b0 + 2)*B, 4, B/2, .15) if L_ == 4 else None)
      lead([(0, E4, 1.5), (1.5, G4, .5), (2, B4, 2), (4, D5, 1), (5, B4, 1), (6, A4, 1), (7, B4, 1), (8, E5, 2), (10, D5, 1), (11, B4, 1), (12, A4, .5), (12.5, B4, .5), (13, D5, 1), (14, E5, 4)], NAME)
      for b_ in range(1, 14, 2): yell(HEY, NAME + b_*B - .03, .26)
      z = NAME + 14*B; put(boom(3), z, .95, 0, .3); put(crash(), z, .5, 0, .3); put(kick(), z, .8); gtr(E, z, 2.4, .2); yell(HEY, z - .02, .4)
    elif os.environ.get('STYLE') == 'crowd':  # bed-fx.mp3: hits, horn, skates, no music, for when someone plays his own song
      put(boom(), ICE, .5, 0, .25); put(crash(), ICE, .2, -.2, .2); horn(ICE, 1.0, .07); put(boom(3), NAME, .6, 0, .3); put(crash(), NAME, .24, .2, .25); horn(NAME, 2.0, .09)
      for i, at in enumerate((2.62, 3.3, 3.88, 4.42, 4.94, 5.45)): t = tt(.34); put(filt(rng.standard_normal(len(t)), 1800, 8000)*np.sin(np.pi*np.minimum(1, t/.34))**1.5*(1 + .5*np.sin(2*np.pi*31*t)), at, .1, (-1)**i*.3, .15)
      t = tt(1.0); put(filt(rng.standard_normal(len(t)), 900, 9000)*np.minimum(1, t*9)*np.exp(-np.maximum(0, t - .2)*5.2), STOP - .22, .4, 0, .25)
    else:
      # ---- "Launch Sequence": ChatGPT's original arena trance track (138 beats a minute, D minor; chat "Create Trance Soundtrack and Announcer Lines"), with our crowd, chants, skates and extra hits on top
      B = 60/138; f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src', 'launch_sequence.flac'); tr = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)[:N]; mix[:len(tr)] += tr*1.0
      for b_ in (3, 5, 7): yell(HEY, ICE + b_*B - .03, .2)
      for b_ in range(1, 12, 2): yell(HEY, NAME + b_*B - .03, .2)
      put(boom(), ICE, .4, 0, .25); put(crash(), ICE, .16, -.2, .2); put(boom(3), NAME, .5, 0, .3); put(crash(), NAME, .2, .2, .25); yell(HEY, NAME + 12*B - .02, .3)
      for i, at in enumerate((2.62, 3.3, 3.88, 4.42, 4.94, 5.45)): t = tt(.34); put(filt(rng.standard_normal(len(t)), 1800, 8000)*np.sin(np.pi*np.minimum(1, t/.34))**1.5*(1 + .5*np.sin(2*np.pi*31*t)), at, .1, (-1)**i*.3, .15)
      t = tt(1.0); put(filt(rng.standard_normal(len(t)), 900, 9000)*np.minimum(1, t*9)*np.exp(-np.maximum(0, t - .2)*5.2), STOP - .22, .4, 0, .25)
    # the building: thousands of voices are mostly shaped noise, plus a layer of wobbling "ohh" tones and a few whistles
    T = np.arange(N)/SR; lv = np.interp(T, [0, .8, 2.3, 2.6, 4.5, 6.3, 6.7, 7.8, 8.05, 10, 12.4, 13.4, 15], [.25, .4, .62, 1.15, .85, .75, 1.05, .85, 1.5, 1.25, 1.1, .8, 0])
    for c in (0, 1):
        w = rng.standard_normal(N); cr = 1.0*filt(w, 380, 1100) + .6*filt(w, 1100, 2700) + .22*filt(w, 2700, 6000); slow = 1 + .5*filt(rng.standard_normal(N), None, 5)*90
        v = np.zeros(N)
        for _ in range(46): f = rng.uniform(210, 560); wob = np.cumsum(f*(1 + .035*np.sin(2*np.pi*rng.uniform(.3, 1.4)*T + rng.uniform(0, 6))))/SR; am = np.clip(np.sin(2*np.pi*rng.uniform(.12, .5)*T + rng.uniform(0, 6)), 0, 1); v += am*(np.sin(2*np.pi*wob) + .5*np.sin(4*np.pi*wob) + .3*np.sin(6*np.pi*wob))
        if os.environ.get('STYLE') == 'rock': mix[:, c] += (cr*.34*np.clip(slow, .5, 1.6) + filt(v, 300, 2600)*.0095)*lv*(.62 if os.environ.get('STYLE') == 'rock' else .42)
    for at, f0, p in ((3.0, 2300, .6), (6.9, 2600, -.5), (8.5, 2450, .3), (9.6, 2700, -.7), (11.2, 2350, .5)): t = tt(.55); q = np.cumsum(f0*(1 + .22*np.sin(np.pi*np.minimum(1, t/.5))))/SR; put(np.sin(2*np.pi*q)*np.sin(np.pi*t/.55)**.6, at, .022, p, .8)
    R = room(wet, 1.9, 1, 5000); R[:len(wet)] -= wet[:, None]; mix += .34*R[:N]; fade = np.clip((END - .1 - T)/2.2, 0, 1)**1.4; mix *= fade[:, None]
    if os.environ.get('STYLE') == 'crowd': save('bed-fx', np.tanh(mix*.62), 112); sys.exit()
    mix = np.tanh(mix*1.05/np.quantile(np.abs(mix), .9995)*(1.45 if os.environ.get('STYLE') == 'rock' else 1.05))*.9; save('bed', mix, 160); print('bed', os.path.getsize(os.path.join(OUT, 'bed.mp3'))//1024, 'KB')
