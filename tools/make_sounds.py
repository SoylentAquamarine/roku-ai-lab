#!/usr/bin/env python3
"""Makes every sound of the games from arithmetic: animal voices, pops, thuds, chimes. No recordings. Needs numpy.

  python3 tools/make_sounds.py hub/web/sounds [<folder for the Doom voices>]

The first folder ("" to skip) gets the games' sounds, the second (hub/doom/build.sh makes it) the barnyard voices for Doom, named after Doom's own sounds
(hub/doom/make_sounds_wad.py takes the rest from Freedoom). All are 44.1 kHz 16-bit stereo WAV, which Roku plays.
"""
import os, sys, wave
import numpy as np

SR = 44100
R = np.random.default_rng(5)


def save(path, x, peak=.8):
    x = np.asarray(x, float)
    x = x / (np.abs(x).max() + 1e-9) * peak
    n = min(len(x), 220)
    x[-n:] *= np.linspace(1, 0, n)                       # no click at the end
    d = (np.repeat(x[:, None], 2, 1) * 32767).astype("<i2").tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d)


def T(s):
    return np.arange(int(SR * s)) / SR


def curve(points, n):                                    # [(where 0..1, value)] -> n values
    a = np.array(points, float)
    return np.interp(np.linspace(0, 1, n), a[:, 0], a[:, 1])


def env(n, a=.01, r=.05):
    e = np.ones(n)
    i, j = max(1, min(n, int(a * SR))), max(1, min(n, int(r * SR)))
    e[:i] = np.linspace(0, 1, i)
    e[-j:] *= np.linspace(1, 0, j)
    return e


def noise(n, lo=0, hi=20000, tilt=0):
    f = np.fft.rfftfreq(n, 1 / SR)
    s = np.fft.rfft(R.normal(0, 1, n))
    s *= 1 / (1 + (f / hi) ** 8) * (1 - 1 / (1 + (f / max(lo, 1)) ** 8))
    s *= (np.maximum(f, 30) / 1000.0) ** tilt
    x = np.fft.irfft(s, n)
    return x / np.abs(x).max()


def voice(dur, pitch, formants, rough=0, breath=.05, shake=(0, 0), loud=None, a=.02, r=.08, width=.16):
    """An animal's voice: a buzz with many overtones, shaped by the throat (formants: [(where, f1, f2, f3)])"""
    n = int(SR * dur)
    t = np.arange(n) / SR
    jit = np.interp(np.arange(n), np.arange(0, n + 700, 700), R.normal(0, 1, n // 700 + 2)[:len(np.arange(0, n + 700, 700))])
    f0 = curve(pitch, n) * (1 + shake[1] * np.sin(2 * np.pi * shake[0] * t)) * (1 + rough * .06 * jit)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    fs = np.array(formants, float)
    F = [np.interp(np.linspace(0, 1, n), fs[:, 0], fs[:, k]) for k in range(1, fs.shape[1])]
    x = np.zeros(n)
    for k in range(1, 60):
        f = k * f0
        if f.min() > 9000:
            break
        g = sum(w * np.exp(-((f - c) / (c * width + 60)) ** 2) for c, w in zip(F, (1, .7, .4))) + .02 / k
        x += g * np.sin(k * ph + k * k * .3) * (f < 11000)
    x = x / np.abs(x).max()
    if rough:
        x *= 1 - rough * .5 * (1 + np.sin(2 * np.pi * (38 + 6 * jit) * t))
    x += breath * noise(n, 500, 5000)
    e = env(n, a, r)
    return x * e * (curve(loud, n) if loud else 1)


def mix(*parts):                                         # (start in seconds, sound, loudness)
    n = max(int(s * SR) + len(x) for s, x, _ in parts)
    out = np.zeros(n)
    for s, x, v in parts:
        i = int(s * SR)
        out[i:i + len(x)] += x / (np.abs(x).max() + 1e-9) * v
    return out


def tone(f, dur, decay=6, over=(1, .4, .15)):            # a plucked / struck note
    t = T(dur)
    return sum(a * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * decay * (1 + k * .6)) for k, a in enumerate(over)) * env(len(t), .003, .02)


def slide(a, b, dur, decay=8):
    t = T(dur)
    f = a * (b / a) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay) * env(len(t), .002, .02)


def thud(f=90, dur=.2, grit=.4):
    t = T(dur)
    return slide(f * 2, f * .6, dur, 14) + grit * noise(len(t), 60, 900) * np.exp(-t * 30)


def boom(dur=.7, deep=60, hi=2500):
    t = T(dur)
    return noise(len(t), 30, hi, -.6) * np.exp(-t * 7) + .8 * slide(deep * 2.4, deep * .6, dur, 6)


def bell(f, dur=.5, decay=7):
    t = T(dur)
    return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * decay * d) for r, a, d in ((1, 1, 1), (2.76, .5, 1.5), (5.4, .25, 2.4), (.5, .3, .8))) * env(len(t), .001, .02)


C = {n: 261.63 * 2 ** (i / 12) for i, n in enumerate("C Cs D Ds E F Fs G Gs A As B".split())}

moo = lambda d=1.1, p=1.0, rough=.1: voice(d, [(0, 120 * p), (.25, 165 * p), (.7, 150 * p), (1, 105 * p)], [(0, 280, 700, 2200), (.35, 480, 950, 2400), (.8, 420, 850, 2300), (1, 300, 650, 2200)], rough, .04, (5, .012), [(0, .5), (.3, 1), (.8, .9), (1, .3)], .07, .25)
oink = lambda p=1.0: mix((0, voice(.16, [(0, 150 * p), (.5, 230 * p), (1, 140 * p)], [(0, 500, 1500, 2600), (1, 800, 1800, 2800)], .9, .5), 1), (.2, voice(.2, [(0, 170 * p), (.4, 270 * p), (1, 130 * p)], [(0, 550, 1600, 2700), (1, 750, 1500, 2700)], .9, .5), .9))
squeal = lambda d=.6, p=1.0: voice(d, [(0, 500 * p), (.2, 1150 * p), (.6, 950 * p), (1, 420 * p)], [(0, 900, 2300, 3600), (.5, 1300, 2900, 4000), (1, 800, 2000, 3400)], .5, .15, (13, .05))
cluck = lambda p=1.0: voice(.11, [(0, 420 * p), (.4, 700 * p), (1, 380 * p)], [(0, 900, 2100, 3300), (1, 1100, 2400, 3500)], .3, .1, a=.004, r=.05)
squawk = lambda d=.34, p=1.0: voice(d, [(0, 520 * p), (.25, 1050 * p), (.7, 900 * p), (1, 480 * p)], [(0, 1000, 2400, 3700), (.4, 1500, 2900, 4100), (1, 1000, 2200, 3500)], .75, .3, a=.005, r=.08)
hens = lambda: mix((0, cluck(.9), .6), (.15, cluck(1), .7), (.3, cluck(.95), .7), (.46, squawk(.4, 1.0), 1))
crow = lambda: mix((0, voice(.16, [(0, 480), (1, 640)], [(0, 900, 2200, 3300), (1, 1100, 2400, 3500)], .3, .1), .7), (.2, voice(.14, [(0, 660), (1, 720)], [(0, 1000, 2300, 3400), (1, 1200, 2500, 3500)], .3, .1), .8),
                    (.38, voice(.85, [(0, 700), (.2, 980), (.6, 930), (1, 520)], [(0, 1000, 2300, 3400), (.3, 1500, 2800, 3900), (1, 900, 2000, 3300)], .35, .12, (24, .02)), 1))
baa = lambda p=1.0: voice(.7, [(0, 290 * p), (.2, 340 * p), (1, 270 * p)], [(0, 600, 1500, 2600), (.3, 800, 1750, 2700), (1, 650, 1500, 2600)], .1, .08, (8.5, .07), [(0, .6), (.2, 1), (1, .5)])
quack = lambda p=1.0: voice(.17, [(0, 260 * p), (.3, 300 * p), (1, 200 * p)], [(0, 900, 1900, 2900), (1, 1100, 2200, 3100)], .55, .15, a=.004, r=.05)
growl = lambda d=.8, p=1.0: voice(d, [(0, 70 * p), (.4, 95 * p), (1, 55 * p)], [(0, 350, 900, 2000), (.5, 600, 1200, 2300), (1, 300, 800, 1900)], .8, .35, loud=[(0, .5), (.3, 1), (1, .4)])
bellow = lambda d=1.3, p=1.0: mix((0, moo(d, .55 * p, .7), 1), (0, growl(d, 1.1 * p), .7))
man = lambda d, pts, vow, rough=.5: voice(d, pts, vow, rough, .15)
hey = lambda p=1.0: man(.42, [(0, 120 * p), (.3, 190 * p), (1, 105 * p)], [(0, 500, 1700, 2500), (.5, 420, 2000, 2700), (1, 320, 2100, 2800)])
argh = lambda d=.6, p=1.0: man(d, [(0, 200 * p), (.2, 230 * p), (1, 80 * p)], [(0, 750, 1200, 2500), (.6, 650, 1100, 2400), (1, 400, 900, 2300)], .7)
rasp = lambda d=.6, p=1.0: voice(d, [(0, 90 * p), (.4, 130 * p), (1, 70 * p)], [(0, 500, 1400, 2700), (.5, 700, 1700, 2900), (1, 400, 1200, 2600)], .9, .9)
rustle = lambda d=.5: noise(int(SR * d), 1200, 9000) * (.3 + .7 * np.abs(np.interp(np.arange(int(SR * d)), np.arange(0, int(SR * d) + 1800, 1800), R.random(int(SR * d) // 1800 + 2)[:len(np.arange(0, int(SR * d) + 1800, 1800))]))) * env(int(SR * d), .02, .2)
shot = lambda d=.3, hi=5000, deep=80: noise(int(SR * d), 60, hi) * np.exp(-T(d) * 18) + .7 * slide(deep * 3, deep, d, 14)


def games():
    n2 = C
    return {
        # buttons and boards
        "tick": tone(1400, .045, 60, (1, .3)), "tap": tone(700, .09, 34, (1, .5, .2)), "flip": noise(int(SR * .09), 1500, 8000) * np.exp(-T(.09) * 42) * env(int(SR * .09), .012, .02),
        "shuffle": mix(*[(k * .045 + R.random() * .01, noise(int(SR * .06), 1500, 8000) * np.exp(-T(.06) * 50), .6 + .4 * R.random()) for k in range(9)]),
        "push": noise(int(SR * .2), 200, 1800) * env(int(SR * .2), .03, .1), "dig": mix((0, noise(int(SR * .12), 400, 3500) * np.exp(-T(.12) * 26), 1), (.02, thud(120, .1), .5)),
        "land": thud(80, .18), "lines": mix(*[(k * .06, bell(n2[x] * 2, .4), .8) for k, x in enumerate("CEG")], (.18, bell(n2["C"] * 4, .6), .8)),
        "merge": mix((0, tone(520, .14, 18), .8), (.05, tone(780, .2, 14), .9)), "right": mix((0, bell(n2["E"] * 2, .3), .8), (.11, bell(n2["A"] * 2, .5), 1)),
        "wrong": mix((0, voice(.3, [(0, 180), (1, 110)], [(0, 500, 1100, 2300), (1, 350, 900, 2200)], .5, .1), 1)),
        "win": mix(*[(k * .1, tone(n2[x] * m, .4, 5, (1, .5, .3, .2)), .8) for k, (x, m) in enumerate((("C", 2), ("E", 2), ("G", 2), ("C", 4)))], (.5, crow(), .7)),
        "lose": mix((0, tone(330, .3, 6, (1, .5, .3)), .6), (.22, tone(277, .3, 6, (1, .5, .3)), .6), (.44, tone(220, .5, 4, (1, .5, .3)), .7), (.5, moo(1.0, .8), .8)),
        # arcade
        "pop": mix((0, slide(900, 300, .09, 30), 1), (0, noise(int(SR * .05), 800, 6000) * np.exp(-T(.05) * 70), .5)), "squawk": squawk(.26), "splat": mix((0, noise(int(SR * .16), 150, 2200) * np.exp(-T(.16) * 24), 1), (.01, slide(420, 120, .12, 20), .5)),
        "crash": mix((0, boom(.6, 60, 3500), 1), (.05, noise(int(SR * .4), 2500, 9000) * np.exp(-T(.4) * 12), .35), (.12, bell(370, .4, 9), .25)),
        "crow": crow(), "harp": mix(*[(k * .07, tone(n2[x] * m, .8, 4, (1, .35, .12)), .7) for k, (x, m) in enumerate((("C", 2), ("E", 2), ("G", 2), ("B", 2), ("C", 4), ("E", 4), ("G", 4)))]),
        "flap": mix((0, noise(int(SR * .11), 200, 1600) * env(int(SR * .11), .03, .06), 1), (0, slide(190, 330, .1, 10), .35)), "pass": mix((0, bell(n2["G"] * 2, .25, 12), .8), (.07, bell(n2["C"] * 4, .3, 10), .9)),
        "bonk": mix((0, thud(130, .25, .5), 1), (.04, squeal(.4, .8), .7)), "bounce": tone(420, .07, 40, (1, .6)), "crack": noise(int(SR * .1), 700, 6000) * np.exp(-T(.1) * 45),
        "spray": noise(int(SR * .5), 2500, 9000) * env(int(SR * .5), .02, .3), "step": thud(70, .09, .9), "hurt": argh(.35, 1.2), "hit": mix((0, thud(110, .2, .8), 1), (0, noise(int(SR * .08), 1000, 6000) * np.exp(-T(.08) * 50), .5)),
        # animals
        "moo": moo(.9), "oink": oink(), "cluck": mix((0, cluck(.95), .8), (.14, cluck(1.05), 1)), "baa": baa(), "quack": mix((0, quack(), 1), (.2, quack(.95), .8)),
    }


def doom():
    d = {}
    for k in (1, 2, 3):                                   # farmers and scarecrows
        d[f"posit{k}"] = hey([.9, 1, .8][k - 1])
        d[f"podth{k}"] = argh([.6, .75, .5][k - 1], [1, .85, 1.1][k - 1])
    d.update(sgtsit=rasp(.5, 1.1), sgtatk=mix((0, squeal(.3, .8), 1), (.1, oink(.8), .7)), posact=man(.7, [(0, 95), (.5, 120), (1, 80)], [(0, 450, 1000, 2300), (1, 380, 800, 2200)], .6), popain=argh(.3, 1.1))
    d.update(bgsit1=hens(), bgsit2=squawk(.5, .85), bgact=mix((0, cluck(.8), .7), (.22, cluck(.9), .8), (.5, cluck(.75), .6)), bgdth1=squawk(.6, .8), bgdth2=mix((0, squawk(.35, 1), 1), (.35, cluck(.7), .5)))
    d.update(sgtdth=squeal(.8, .7), dmact=oink(.6), dmpain=squeal(.3, .9))
    d.update(cacsit=moo(1.1, .8, .5), cacdth=moo(1.3, .6, .7), brssit=bellow(1.3, 1), brsdth=bellow(1.5, .75), cybsit=bellow(1.6, .7), cybdth=mix((0, bellow(1.6, .6), .8), (.4, boom(1.4, 40), 1)))
    d.update(spisit=mix((0, crow(), 1), (.2, growl(1.2, .8), .7)), spidth=mix((0, squawk(1.0, .5), 1), (.3, boom(1.4, 40), .9)))
    d.update(sklatk=mix((0, noise(int(SR * .5), 300, 3000) * env(int(SR * .5), .15, .25), 1), (0, growl(.5, 2), .6)), sklact=growl(.6, 1.4))
    d.update(plpain=moo(.45, 1.25, .3), pldeth=moo(1.6, .9, .4), pdiehi=mix((0, moo(1.5, 1.2, .6), 1), (.4, bell(420, 1.0, 4), .6)), noway=moo(.22, .8), oof=moo(.2, .75))
    d.update(pistol=mix((0, slide(1000, 260, .12, 24), 1), (0, noise(int(SR * .1), 700, 6000) * np.exp(-T(.1) * 40), .8)), itemup=tone(900, .12, 22), wpnup=mix((0, bell(660, .25), .8), (.09, bell(880, .4), 1)),
             getpow=mix((0, bell(520, .4), .7), (.1, bell(780, .4), .8), (.2, bell(1040, .7), 1)), slop=mix((0, noise(int(SR * .4), 1500, 8000) * env(int(SR * .4), .01, .3), .7), (0, thud(90, .3), .8)))
    return d


if __name__ == "__main__":
    for folder, make in zip(sys.argv[1:3], (games, doom)):
        if not folder:
            continue
        sounds = make()
        os.makedirs(folder, exist_ok=True)
        for name, x in sounds.items():
            save(os.path.join(folder, name + ".wav"), x)
        print(len(sounds), "sounds in", folder, sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder)) // 1024, "KB")
