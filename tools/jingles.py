#!/usr/bin/env python3
"""Erzeugt die Weihnachtsjingles als Rock-, Punk- und Dance-Pop-Versionen (OGG).

Gemeinfreie Melodien, eigene Arrangements.
Braucht: pip install mido numpy scipy, fluidsynth, ffmpeg, FluidR3_GM.sf2 (MIT-Lizenz).
Aufruf:  python3 tools/jingles.py
"""
import os, subprocess, tempfile
import mido
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve

SR = 44100
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
ZIEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../app/src/main/assets/jingles")
STUFE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
KICK, SNARE, CLAP, HH, OH, CRASH, RIDE, TOM1, TOM2, TOM3 = 36, 40, 39, 42, 46, 49, 51, 48, 45, 41
SCHELLE = 54


def ton(n):  # "F#5" -> MIDI
    return 12 * (int(n[-1]) + 1) + STUFE[n[0]] + n.count("#") - n[1:].count("b")


# name: (Stil, Tempo, Takt der Vorlage, Auftakt, Melodie, Akkorde)
# Stücke im 3/4-Takt werden auf 4/4 gestreckt, damit sie rocken (siehe strecke).
STUECKE = {
    "jingle_bells": ("punk", 205, 4, 0,
        "E5:1 E5:1 E5:2 E5:1 E5:1 E5:2 E5:1 G5:1 C5:1.5 D5:.5 E5:4 "
        "F5:1 F5:1 F5:1 F5:1 F5:1 E5:1 E5:2 G5:1 G5:1 F5:1 D5:1 C5:4",
        "C:4 C:4 C:4 C:4 F:4 C:4 G:4 C:4"),
    "stille_nacht": ("rock", 182, 3, 0,
        "G5:1.5 A5:.5 G5:1 E5:3 G5:1.5 A5:.5 G5:1 E5:3 D6:2 D6:1 B5:3 C6:2 C6:1 G5:3",
        "C:3 C:3 C:3 C:3 G:3 G:3 C:3 C:3"),
    "o_tannenbaum": ("rock", 138, 3, .5,
        "C5:.5 F5:.75 F5:.25 F5:1.5 G5:.5 A5:.75 A5:.25 A5:1.5 A5:.5 "
        "G5:.5 A5:.5 Bb5:1 E5:1 G5:1 F5:2",
        "F:3 F:3 C:3 C:1 F:2"),
    "we_wish_you": ("punk", 212, 3, 1,
        "D5:1 G5:1 G5:.5 A5:.5 G5:.5 F#5:.5 E5:1 E5:1 E5:1 A5:1 A5:.5 B5:.5 A5:.5 G5:.5 "
        "F#5:1 D5:1 D5:1 B5:1 B5:.5 C6:.5 B5:.5 A5:.5 G5:1 E5:1 D5:.5 D5:.5 "
        "E5:1 A5:1 F#5:1 G5:3",
        "G:3 C:3 A:3 D:3 B:3 Em:3 C:1 D:2 G:3"),
    "joy_to_the_world": ("dance", 128, 4, 0,
        "D6:1 C#6:.75 B5:.25 A5:1.5 G5:.5 F#5:1 E5:1 D5:1.5 A5:.5 "
        "B5:1.5 B5:.5 C#6:1.5 C#6:.5 D6:4",
        "D:4 D:1 A:1 D:2 G:2 A:2 D:4"),
    "deck_the_halls": ("dance", 138, 4, 0,
        "C6:1.5 Bb5:.5 A5:1 G5:1 F5:1 G5:1 A5:1 F5:1 "
        "G5:.5 A5:.5 Bb5:.5 G5:.5 A5:1.5 G5:.5 F5:1 E5:1 F5:2",
        "F:4 Dm:4 C:2 F:2 C:2 F:2"),
    "ihr_kinderlein_kommet": ("dance", 126, 4, .5,
        "G5:.5 G5:1 E5:.5 G5:.5 G5:1 E5:.5 G5:.5 F5:1 D5:.5 F5:.5 E5:1.5 "
        "G5:.5 G5:1 E5:.5 G5:.5 G5:1 E5:.5 G5:.5 F5:1 D5:.5 F5:.5 E5:2",
        "C:4 G:2 C:2 Am:4 G:2 C:2"),
    "morgen_kommt_der_weihnachtsmann": ("rock", 160, 4, 0,
        "C5:1 C5:1 G5:1 G5:1 A5:1 A5:1 G5:2 F5:1 F5:1 E5:1 E5:1 D5:1 D5:1 C5:2",
        "C:4 F:2 C:2 G:2 C:2 G:2 C:2"),
}


def paare(text):
    return [(a, float(b)) for a, b in (x.split(":") for x in text.split())]


def strecke(liste, versatz):
    """3/4 -> 4/4: Der erste Schlag jedes Takts wird doppelt so lang."""
    def w(t):
        if t <= 0:
            return t
        takt, rest = divmod(t, 3)
        return takt * 4 + (2 * rest if rest < 1 else rest + 1)
    t, aus = versatz, []
    for n, d in liste:
        aus.append((n, w(t + d) - w(t)))
        t += d
    return aus


# ---------- Klang ----------
def filt(x, art, f, ordnung=2):
    return sosfilt(butter(ordnung, f, art, fs=SR, output="sos"), x, axis=0)


def synth(noten, prog, laenge, bpm, schlagzeug=False):
    """Noten (Start, Dauer, MIDI, Anschlag) mit dem Soundfont rendern, trocken, mono bzw. stereo."""
    ev = []
    k = 9 if schlagzeug else 0
    for s, d, n, v in noten:
        ev.append((s, 1, mido.Message("note_on", channel=k, note=n, velocity=int(min(127, v)))))
        ev.append((s + d, 0, mido.Message("note_off", channel=k, note=n)))
    mid = mido.MidiFile(ticks_per_beat=960)
    spur = mido.MidiTrack(); mid.tracks.append(spur)
    spur.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    spur.append(mido.Message("program_change", channel=k, program=prog))
    jetzt = 0
    for zeit, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = max(jetzt, round(zeit * 960)); spur.append(m.copy(time=tick - jetzt)); jetzt = tick
    with tempfile.TemporaryDirectory() as tmp:
        mid.save(f"{tmp}/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", "0.5", "-r", str(SR),
                        "-F", f"{tmp}/a.wav", SF2, f"{tmp}/a.mid"], check=True)
        _, x = wavfile.read(f"{tmp}/a.wav")
    x = x.astype(float) / 32768
    y = np.zeros((laenge, 2)); m = min(laenge, len(x)); y[:m] = x[:m]
    return y


def norm(x, pegel=1.0):
    """Auf gleichen Effektivwert der lauten Stellen bringen."""
    b = x[: len(x) // 1024 * 1024].reshape(-1, 1024 * (x.shape[1] if x.ndim > 1 else 1))
    r = np.sqrt((b ** 2).mean(1))
    return x * pegel / (np.percentile(r, 85) + 1e-9)


def verstaerker(x, gain, hell=4800):
    """Röhrenverzerrer mit Lautsprecherbox."""
    x = filt(x, "highpass", 110)
    x = x / (np.abs(x).max() + 1e-9)
    h = resample_poly(x, 4, 1)
    h = np.tanh(gain * h + .15) - np.tanh(.15)
    x = resample_poly(h, 1, 4)[: len(x)]
    x = filt(filt(x, "highpass", 85), "lowpass", hell, 4)
    return x + .5 * filt(x, "bandpass", (1600, 3400), 1)


def saege(midi, n, verstimmung=(-.11, -.06, 0, .06, .11)):
    t = np.arange(n) / SR
    rng = np.random.default_rng(midi)
    y = np.zeros((n, 2))
    for i, c in enumerate(verstimmung):
        f = 440 * 2 ** ((midi - 69 + c) / 12)
        ph = rng.random()
        s = np.zeros(n)
        for k in range(1, int(min(30, 15000 / f)) + 1):
            s += np.sin(2 * np.pi * k * (f * t + ph)) / k
        p = i / max(1, len(verstimmung) - 1)
        y[:, 0] += s * np.sqrt(1 - .8 * p); y[:, 1] += s * np.sqrt(.2 + .8 * p)
    return y / len(verstimmung)


def saegespur(noten, laenge, bpm, an=.004, aus=.06, abfall=0.0):
    y = np.zeros((laenge, 2)); q = 60 / bpm
    for s, d, m, v in noten:
        a = int(s * q * SR); n = int((d * q + aus) * SR)
        n = min(n, laenge - a)
        if n <= 0: continue
        t = np.arange(n) / SR
        h = np.minimum(1, t / an) * np.clip((n / SR - t) / aus, 0, 1) * np.exp(-abfall * t)
        y[a:a + n] += saege(m, n) * h[:, None] * v / 100
    return y


def echo(x, zeit, anteil, n=3):
    y = x.copy(); d = int(zeit * SR)
    for i in range(1, n + 1):
        k = i * d
        if k < len(x):
            e = x[:-k] * anteil ** i
            y[k:] += e[:, ::-1] if i % 2 else e
    return y


def raum(x, laenge=.9, anteil=.15):
    n = int(laenge * SR); rng = np.random.default_rng(7)
    ir = rng.standard_normal((n, 2)) * np.exp(-6 * np.arange(n) / n)[:, None]
    ir = filt(filt(ir, "highpass", 300), "lowpass", 6500); ir /= np.sqrt((ir ** 2).sum(0))
    nass = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], 1)
    return x + anteil * nass


# ---------- Arrangement ----------
def baue(name, stil, bpm, takt, auftakt, melodie, akkorde):
    mel, akk = paare(melodie), paare(akkorde)
    if takt == 3:
        mel, akk = strecke(mel, -auftakt), strecke(akk, 0)
    schlaege = sum(d for _, d in akk)
    assert abs(sum(d for _, d in mel) - auftakt - schlaege) < 1e-6, name
    eins = 1.0  # ein Schlag Einzähler, darin liegt auch der Auftakt
    q = 60 / bpm
    schluss = eins + schlaege - akk[-1][1]  # Schlussakkord klingt aus
    dauer = schluss * q + max(1.7, min(akk[-1][1] * q, 1.2) + .6)
    L = int(dauer * SR)
    rng = np.random.default_rng(3)

    melo, t = [], eins - auftakt
    for i, (n, d) in enumerate(mel):
        letzter = i == len(mel) - 1
        melo.append((t, (dauer / q - t - .3) if letzter else d * .93, ton(n), 112))
        t += d

    akkz, t = [], eins
    for a, d in akk:
        w = a.rstrip("m"); akkz.append((t, d, STUFE[w[0]] + w.count("#"), 3 if a.endswith("m") else 4)); t += d

    def akkord_bei(zeit):
        return [x for x in akkz if x[0] <= zeit + 1e-6][-1]

    dr = []
    def hau(zeit, n, v): dr.append((max(0, zeit), .2, n, v + rng.integers(-5, 6)))
    # Einzähler als kurzer Wirbel
    for k, n in enumerate((SNARE, SNARE, TOM1, TOM3)):
        hau(k * .25, n, 88 + 9 * k)
    schlag = 0.0
    while eins + schlag < schluss - 1e-6:
        z, b = eins + schlag, int(schlag) % 4
        wirbel = schluss - z <= 1 + 1e-6
        if int(schlag) % 16 == 0: hau(z, CRASH, 112)
        if stil == "punk":
            hau(z, KICK if b % 2 == 0 else SNARE, 118)
            hau(z + .5, KICK, 100) if b % 2 == 0 else None
            hau(z, OH, 92); hau(z + .5, OH, 74)
        elif stil == "rock":
            if b in (0, 2): hau(z, KICK, 120)
            if b == 2: hau(z + .5, KICK, 106)
            if b in (1, 3): hau(z, SNARE, 120)
            hau(z, HH, 100); hau(z + .5, HH, 78)
        else:
            hau(z, KICK, 124)
            if b in (1, 3): hau(z, CLAP, 118); hau(z, SNARE, 84)
            hau(z + .5, OH, 92)
            for k in (.25, .75): hau(z + k, HH, 62)
        hau(z, SCHELLE, 58); hau(z + .5, SCHELLE, 44)
        if wirbel:
            for k, n in enumerate((SNARE, TOM1, TOM2, TOM3)): hau(z + k * .25, n, 108 + 4 * k)
        schlag += 1
    hau(schluss, CRASH, 124); hau(schluss, KICK, 126); hau(schluss, SNARE, 112)
    trommeln = synth(dr, 16 if stil != "dance" else 24, L, bpm, True)
    trommeln = np.tanh(norm(trommeln, .28) * 1.5)

    achtel = np.arange(eins, schluss - 1e-6, .5)
    rest = dauer / q - schluss

    if stil in ("punk", "rock"):
        def gitarre(saat, prog):
            r = np.random.default_rng(saat); nn = []
            for z in achtel:
                _, _, w, _ = akkord_bei(z)
                g = 40 + (w - 4) % 12            # tiefster Grundton ab E2
                betont = abs(z - round(z)) < 1e-6
                kurz = .46 if stil == "punk" or betont else .3
                for p in (0, 7, 12):
                    nn.append((z + r.uniform(0, .025), kurz, g + p, (112 if betont else 92) + r.integers(-6, 7)))
            g = 40 + (akkz[-1][2] - 4) % 12
            nn += [(schluss, rest, g + p, 118) for p in (0, 7, 12)]
            return verstaerker(synth(nn, prog, L, bpm).mean(1), 14 if stil == "rock" else 18)
        li, re = norm(gitarre(1, 27), .13), norm(gitarre(2, 26), .13)
        wand = np.stack([li + .15 * re, re + .15 * li], 1)
        bn = [(z, .45, 28 + (akkord_bei(z)[2] - 4) % 12, 108) for z in achtel]
        bn.append((schluss, rest, 28 + (akkz[-1][2] - 4) % 12, 116))
        bass = synth(bn, 34, L, bpm).mean(1)
        bass = norm(filt(np.tanh(3 * bass / np.abs(bass).max()), "lowpass", 2200), .17)[:, None]
        orgel = norm(synth([(z, d * .97 if z < schluss else rest, 60 + (w + i) % 12, 80)
                            for z, d, w, t3 in akkz for i in (0, t3, 7)], 18, L, bpm), .05)
        solo = synth(melo, 27, L, bpm).mean(1)
        oktave = synth([(s, d, n - 12, v) for s, d, n, v in melo], 27, L, bpm).mean(1)
        solo = verstaerker(solo, 45, 5500) + .55 * verstaerker(oktave, 30)
        saegen = norm(saegespur(melo, L, bpm).mean(1), .05)
        solo = norm(solo, .17) + saegen
        solo = raum(echo(np.stack([solo, solo], 1), q * .75, .22), 1.0, .18)
        mix = trommeln * .7 + 1.3 * wand + bass + orgel + 1.15 * solo
    else:
        # Sidechain: Alles ausser den Trommeln weicht der Bassdrum aus
        t = np.arange(L) / SR
        phase = np.clip((t / q - eins) % 1.0, 0, 1)
        pumpe = np.where((t >= eins * q) & (t < (schluss + 1) * q), .25 + .75 * np.minimum(1, phase / .55) ** 1.3, 1)[:, None]
        flaeche, bn = [], []
        for z in achtel:
            _, _, w, t3 = akkord_bei(z)
            neben = abs(z - round(z)) > 1e-6
            for i in (0, t3, 7, 12):
                flaeche.append((z, .42, 60 + w % 12 + i - (12 if w > 6 else 0), 100 if neben else 74))
            bn.append((z, .42, 36 + (w if w < 6 else w - 12), 112 if neben else 84))
        for i in (0, akkz[-1][3], 7, 12):
            w = akkz[-1][2]; flaeche.append((schluss, rest, 60 + w + i - (12 if w > 6 else 0), 100))
        w = akkz[-1][2]; bn.append((schluss, rest, 36 + (w if w < 6 else w - 12), 110))
        wand = norm(filt(saegespur(flaeche, L, bpm, abfall=1.2), "highpass", 220), .12)
        wand = filt(wand, "lowpass", 7500) * pumpe
        bass = norm(filt(saegespur(bn, L, bpm).mean(1), "lowpass", 900) +
                    synth(bn, 38, L, bpm).mean(1) * 2, .18)[:, None] * pumpe
        solo = saegespur(melo, L, bpm, abfall=.5) + .5 * saegespur([(s, d, n - 12, v) for s, d, n, v in melo], L, bpm)
        glocke = norm(synth(melo, 9, L, bpm), .05)
        solo = norm(filt(solo, "highpass", 250), .17) + glocke
        solo = raum(echo(solo, q * .75, .28), 1.2, .22) * (.35 + .65 * pumpe)
        mix = trommeln * .8 + 1.25 * raum(wand, 1.2, .15) + bass + 1.15 * solo

    mix = filt(mix, "highpass", 32)
    mix = np.tanh(1.25 * mix / np.percentile(np.abs(mix), 99.5))  # Summenkompression
    mix = raum(mix, .5, .05)
    aus = int(.7 * SR); mix[-aus:] *= np.linspace(1, 0, aus)[:, None] ** 1.5
    mix *= .9 / np.abs(mix).max()
    with tempfile.TemporaryDirectory() as tmp:
        wavfile.write(f"{tmp}/m.wav", SR, (mix * 32767).astype(np.int16))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/m.wav",
                        "-af", "loudnorm=I=-13:TP=-1.5", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5",
                        os.path.join(ZIEL, name + ".ogg")], check=True)
    r = lambda x: 20 * np.log10(np.sqrt((np.broadcast_to(x, (L, 2))[int(q * SR):int(schluss * q * SR)] ** 2).mean()) + 1e-9)
    print(f"{name:32} {stil:5} {dauer:4.1f} s | Trommeln {r(trommeln):.0f} Begleitung {r(wand):.0f} Bass {r(bass):.0f} Melodie {r(solo):.0f} dB")


if __name__ == "__main__":
    os.makedirs(ZIEL, exist_ok=True)
    for name, daten in STUECKE.items():
        baue(name, *daten)
