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

if what in ('all', 'voice'):
    from kokoro_onnx import Kokoro; M = os.environ.get('KOKORO', '/tmp/tts'); T = Kokoro(M + '/kokoro-v1.0.fp16.onnx', M + '/voices-v1.0.bin')
    def line(name, text, speed=.86, low=.9):
        a, sr = T.create(text, voice='am_michael', speed=speed/low, lang='en-us'); k = np.flatnonzero(np.abs(a) > .012); a = a[max(0, k[0] - 700):k[-1] + 1500]
        a = np.interp(np.arange(0, len(a), sr*low/SR), np.arange(len(a)), a)  # a little deeper than the stock voice
        a = filt(a, 110, 6500); e = np.sqrt(filt(a*a, None, 12).clip(1e-7)); a = a/(e + .035)*.16; a = np.tanh(a*1.5)*.62  # PA compression and a bit of horn
        a = a + .35*filt(a, 1500, 4200); dry = len(a)/SR; y = room(a*.62, 1.5, .22); y *= .82/np.abs(y).max(); save(name, y, 64); return round(dry, 2)
    ones = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); tens = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split()
    D = {'intro': line('intro', 'Here come your Astro-neers!', .84)}
    for k, t in dict(center='Starting at center!', leftWing='Starting at left wing!', rightWing='Starting at right wing!', defenseMen='Starting on defense!', goalie='Starting in goal!').items(): D['pos-' + k] = line('pos-' + k, t)
    for k, t in dict(moose='Moose Mick Broom, the Second!', flappy='Flappy Beef!', gordy='Gordy Mapple-toes, Junior!', gumbo='Gumbo Slice, Junior!').items(): D['name-' + k] = line('name-' + k, t, .76)
    for i in map(int, os.environ.get('NOS', ' '.join(map(str, range(1, 100)))).split()): D['no-%d' % i] = line('no-%d' % i, ('Number, ' if i in (70, 80, 88, 90) else 'Number ') + (ones[i] if i < 20 else tens[i//10] + ('-' + ones[i % 10] if i % 10 else '')) + '!', .8 if i in (70, 80, 88, 90) else .86)
    print(D)

if what in ('all', 'bed'):
    ICE, STOP, NAME, END = 2.45, 6.55, 7.9, 15.0; N = int(SR*END); mix = np.zeros((N, 2)); wet = np.zeros(N); B = (STOP - ICE)/8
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
    # tunnel: low drone, a heartbeat, a rising tension note
    t = tt(ICE + .02); r = t/ICE; put(filt(saw(41.2, t)*.5 + saw(41.35, t)*.5, None, 150 + 0)*(.35 + .5*r)*np.minimum(1, t*3), 0, .42, 0, .2)
    for k, at in enumerate((.12, .4, 1.0, 1.28, 1.76, 2.0)): put(kick(.45), at, .5 + .06*k, 0, .3)
    ph = np.cumsum(220*2**(r*1.6))/SR; put((np.sin(2*np.pi*ph) + .5*np.sin(4*np.pi*ph))*r**2.4, 0, .09, 0, .5); put(filt(rng.standard_normal(len(t)), 500, 7000)*r**3.2, 0, .16, 0, .3)
    # he hits the ice: full band for eight beats
    def groove(t0, seq, beats):
        for b in range(beats):
            put(kick(), t0 + b*B, .74, 0, .06) if b % 2 == 0 else put(snare(), t0 + b*B, .5, 0, .3)
            if b % 4 == 2: put(kick(), t0 + (b + .5)*B, .6)
            for h in (0, .5): put(hat(), t0 + (b + h)*B, .15 if h else .22, .3)
        for at, root, ln, mu in seq: gtr(root, t0 + at*B, ln*B, .17, mu)
    put(boom(), ICE, .72, 0, .25); put(crash(), ICE, .34, -.2, .2)
    groove(ICE, [(0, E, 1, 0), (1, E, .5, 1), (1.5, E, .5, 1), (2, G_, 1, 0), (3, A, .95, 0), (4, E, 1, 0), (5, E, .5, 1), (5.5, E, .5, 1), (6, D_*2, .75, 0), (6.75, C_*2, .75, 0), (7.5, D_*2, .5, 0)], 8)
    for i, f in enumerate((190, 160, 130, 105)): put(tom(f), ICE + (7 + i*.25)*B, .42, .4 - .25*i, .2)
    # skates: a cut per stride, then the hockey stop
    for i, at in enumerate((2.62, 3.3, 3.88, 4.42, 4.94, 5.45)): t = tt(.34); put(filt(rng.standard_normal(len(t)), 1800, 8000)*np.sin(np.pi*np.minimum(1, t/.34))**1.5*(1 + .5*np.sin(2*np.pi*31*t)), at, .15, (-1)**i*.3, .15)
    t = tt(1.0); put(filt(rng.standard_normal(len(t)), 900, 9000)*np.minimum(1, t*9)*np.exp(-np.maximum(0, t - .2)*5.2), STOP - .22, .42, 0, .25)
    put(boom(1.8), STOP, .6, 0, .3); gtr(E, STOP, 1.25, .12); put(crash(2), STOP, .2, .3, .2)
    # snare roll up to his name
    k = 0; at = STOP + .45
    while at < NAME - .03: u = (at - STOP - .45)/(NAME - STOP - .45); put(snare(.2), at, .1 + .22*u*u, 0, .3); at += .085 - .02*u
    t = tt(.9); put(filt(rng.standard_normal(len(t)), 700, 8000)*(t/.9)**3, NAME - .9, .2, 0, .3)
    # the name
    put(boom(3), NAME, .85, 0, .3); put(crash(), NAME, .4, .2, .25); put(crash(), NAME + .01, .3, -.4, .25)
    groove(NAME, [(0, E, 1.5, 0), (1.5, E, .5, 1), (2, G_, 1, 0), (3, A, 1, 0), (4, C_*2, 1.5, 0), (5.5, C_*2, .5, 1), (6, D_*2, 2, 0)], 8); z = NAME + 8*B; put(boom(3), z, .7, 0, .3); put(crash(), z, .38, 0, .3); put(kick(), z, .7); gtr(E, z, 2.6, .19)
    # the building: thousands of voices are mostly shaped noise, plus a layer of wobbling "ohh" tones and a few whistles
    T = np.arange(N)/SR; lv = np.interp(T, [0, .8, 2.3, 2.6, 4.5, 6.3, 6.7, 7.8, 8.05, 10, 12.4, 13.4, 15], [.16, .24, .4, .85, .6, .5, .8, .62, 1.15, .95, .8, .5, 0])
    for c in (0, 1):
        w = rng.standard_normal(N); cr = 1.0*filt(w, 380, 1100) + .6*filt(w, 1100, 2700) + .22*filt(w, 2700, 6000); slow = 1 + .5*filt(rng.standard_normal(N), None, 5)*90
        v = np.zeros(N)
        for _ in range(46): f = rng.uniform(210, 560); wob = np.cumsum(f*(1 + .035*np.sin(2*np.pi*rng.uniform(.3, 1.4)*T + rng.uniform(0, 6))))/SR; am = np.clip(np.sin(2*np.pi*rng.uniform(.12, .5)*T + rng.uniform(0, 6)), 0, 1); v += am*(np.sin(2*np.pi*wob) + .5*np.sin(4*np.pi*wob) + .3*np.sin(6*np.pi*wob))
        mix[:, c] += (cr*.34*np.clip(slow, .5, 1.6) + filt(v, 300, 2600)*.0095)*lv*.62
    for at, f0, p in ((3.0, 2300, .6), (6.9, 2600, -.5), (8.5, 2450, .3), (9.6, 2700, -.7), (11.2, 2350, .5)): t = tt(.55); q = np.cumsum(f0*(1 + .22*np.sin(np.pi*np.minimum(1, t/.5))))/SR; put(np.sin(2*np.pi*q)*np.sin(np.pi*t/.55)**.6, at, .022, p, .8)
    R = room(wet, 1.9, 1, 5000); R[:len(wet)] -= wet[:, None]; mix += .34*R[:N]; fade = np.clip((END - .1 - T)/2.2, 0, 1)**1.4; mix *= fade[:, None]
    mix = np.tanh(mix*1.05/np.quantile(np.abs(mix), .9995)*1.15)*.86; save('bed', mix, 128); print('bed', os.path.getsize(os.path.join(OUT, 'bed.mp3'))//1024, 'KB')
