#!/usr/bin/env python3
"""Erzeugt die Weihnachtsjingles (gemeinfreie Melodien) als OGG.

Braucht: pip install mido, fluidsynth, ffmpeg, FluidR3_GM.sf2 (MIT-Lizenz).
Aufruf:  python3 tools/jingles.py
"""
import os, subprocess, tempfile
import mido

SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
ZIEL = os.path.join(os.path.dirname(__file__), "../app/src/main/assets/jingles")
T = 480
STUFE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
AKKORD = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10)}


def ton(n):  # "F#5" -> MIDI
    return 12 * (int(n[-1]) + 1) + STUFE[n[0]] + n.count("#") - n[1:].count("b")


# name: (bpm, Taktart, Auftakt, Melodie "Ton:Schläge", Akkorde "Akkord:Schläge")
STUECKE = {
    "jingle_bells": (215, 4, 0,
        "E5:1 E5:1 E5:2 E5:1 E5:1 E5:2 E5:1 G5:1 C5:1.5 D5:.5 E5:4 "
        "F5:1 F5:1 F5:1 F5:1 F5:1 E5:1 E5:2 G5:1 G5:1 F5:1 D5:1 C5:4",
        "C:4 C:4 C:4 C:4 F:4 C:4 G7:4 C:4"),
    "stille_nacht": (150, 3, 0,
        "G4:1.5 A4:.5 G4:1 E4:3 G4:1.5 A4:.5 G4:1 E4:3 D5:2 D5:1 B4:3 C5:2 C5:1 G4:3",
        "C:3 C:3 C:3 C:3 G7:3 G7:3 C:3 C:3"),
    "o_tannenbaum": (105, 3, .5,
        "C5:.5 F5:.75 F5:.25 F5:1.5 G5:.5 A5:.75 A5:.25 A5:1.5 A5:.5 "
        "G5:.5 A5:.5 Bb5:1 E5:1 G5:1 F5:2",
        "F:3 F:3 C7:3 C7:1 F:2"),
    "we_wish_you": (190, 3, 1,
        "D5:1 G5:1 G5:.5 A5:.5 G5:.5 F#5:.5 E5:1 E5:1 E5:1 A5:1 A5:.5 B5:.5 A5:.5 G5:.5 "
        "F#5:1 D5:1 D5:1 B5:1 B5:.5 C6:.5 B5:.5 A5:.5 G5:1 E5:1 D5:.5 D5:.5 "
        "E5:1 A5:1 F#5:1 G5:3",
        "G:3 C:3 A7:3 D:3 B7:3 Em:3 C:1 D7:2 G:3"),
    "joy_to_the_world": (120, 2, 0,
        "D6:1 C#6:.75 B5:.25 A5:1.5 G5:.5 F#5:1 E5:1 D5:1.5 A5:.5 "
        "B5:1.5 B5:.5 C#6:1.5 C#6:.5 D6:3",
        "D:2 D:2 D:1 A7:1 D:2 G:2 A7:2 D:3"),
    "deck_the_halls": (175, 4, 0,
        "C6:1.5 Bb5:.5 A5:1 G5:1 F5:1 G5:1 A5:1 F5:1 "
        "G5:.5 A5:.5 Bb5:.5 G5:.5 A5:1.5 G5:.5 F5:1 E5:1 F5:2",
        "F:4 F:4 C7:2 F:2 C7:2 F:2"),
    "ihr_kinderlein_kommet": (125, 2, .5,
        "G5:.5 G5:1 E5:.5 G5:.5 G5:1 E5:.5 G5:.5 F5:1 D5:.5 F5:.5 E5:1.5 "
        "G5:.5 G5:1 E5:.5 G5:.5 G5:1 E5:.5 G5:.5 F5:1 D5:.5 F5:.5 E5:2",
        "C:2 C:2 G7:2 C:2 C:2 C:2 G7:2 C:2"),
    "morgen_kommt_der_weihnachtsmann": (170, 4, 0,
        "C5:1 C5:1 G5:1 G5:1 A5:1 A5:1 G5:2 F5:1 F5:1 E5:1 E5:1 D5:1 D5:1 C5:2",
        "C:4 F:2 C:2 G7:2 C:2 G7:2 C:2"),
}


def paare(text):
    return [(a, float(b)) for a, b in (x.split(":") for x in text.split())]


def baue(name, bpm, takt, auftakt, melodie, akkorde):
    mel, akk = paare(melodie), paare(akkorde)
    laenge = auftakt + sum(d for _, d in akk)
    assert abs(sum(d for _, d in mel) - laenge) < 1e-6, (name, sum(d for _, d in mel), laenge)
    ev = []  # (Zeit in Schlägen, Reihenfolge, Nachricht)

    def note(kanal, n, start, dauer, vel):
        ev.append((start, 1, mido.Message("note_on", channel=kanal, note=n, velocity=vel)))
        ev.append((start + dauer, 0, mido.Message("note_off", channel=kanal, note=n)))

    # 0 Glockenspiel, 1 Celesta, 2 Harfe, 3 Streicher, 9 Schlagzeug (Schellen)
    for k, prog, vol in ((0, 9, 92), (1, 8, 110), (2, 46, 96), (3, 48, 58)):
        ev.append((0, 0, mido.Message("program_change", channel=k, program=prog)))
        ev.append((0, 0, mido.Message("control_change", channel=k, control=7, value=vol)))
        ev.append((0, 0, mido.Message("control_change", channel=k, control=91, value=70)))
    t = 0
    for i, (n, d) in enumerate(mel):
        letzter = i == len(mel) - 1
        note(0, ton(n), t, d * .95 + (2 if letzter else 0), 88)
        note(1, ton(n), t, d * .95 + (2 if letzter else 0), 100)
        t += d
    t = auftakt
    for i, (a, d) in enumerate(akk):
        wurzel = a.rstrip("m7")
        basis = ton(wurzel + "3")
        if basis > 55:
            basis -= 12
        stufen = AKKORD[a[len(wurzel):]]
        for s in stufen[:3]:
            note(3, basis + 12 + s, t, d * .98, 60)
        schlaege = int(d)
        for s in range(schlaege):  # Bass auf die Eins, Akkord nachschlagend
            if s == 0:
                note(2, basis, t, d, 92)
            else:
                for q in stufen[1:]:
                    note(2, basis + 12 + q, t + s, 1, 62)
        if i == len(akk) - 1:
            for k, q in enumerate((0, 4, 7, 12, 16, 19, 24)):  # Schluss-Arpeggio
                note(2, basis + 12 + q, t + k * .16, 3, 70)
        t += d
    s = 0
    while s < laenge - 1:  # Schlittenschellen, GM-Note 83
        note(9, 83, auftakt + s, .5, 72 if s % takt == 0 else 46)
        s += 1

    mid = mido.MidiFile(ticks_per_beat=T)
    spur = mido.MidiTrack()
    mid.tracks.append(spur)
    spur.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    jetzt = 0
    for zeit, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = round(zeit * T)
        spur.append(m.copy(time=tick - jetzt))
        jetzt = tick
    dauer = laenge * 60 / bpm + 0.9
    with tempfile.TemporaryDirectory() as tmp:
        mid.save(f"{tmp}/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.7", "-r", "44100",
                        "-F", f"{tmp}/a.wav", SF2, f"{tmp}/a.mid"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{tmp}/a.wav",
                        "-af", f"atrim=0:{dauer},loudnorm=I=-16:TP=-1.5,"
                               f"afade=t=out:st={dauer-1.1}:d=1.1",
                        "-ar", "44100", "-c:a", "libvorbis", "-q:a", "4",
                        os.path.join(ZIEL, name + ".ogg")], check=True)
    print(f"{name}: {dauer:.1f} s")


if __name__ == "__main__":
    os.makedirs(ZIEL, exist_ok=True)
    for name, daten in STUECKE.items():
        baue(name, *daten)
