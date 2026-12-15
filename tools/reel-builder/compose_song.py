"""Compose an original cozy track with real recorded instruments (General MIDI soundfont).

Structure follows the reel timeline at 80 BPM (one bar = 3 s):
  bars 1-3  (0-9 s)   soft piano intro, no drums
  end bar 3 (8.25-9 s) reverse-cymbal swell
  bars 4-7  (9-21 s)  the "drop": drums, bass, piano chords, glockenspiel melody
  bar 8     (21-24 s) crash on the reveal, strings join, fuller
  24 s+               final chord rings out with a little glockenspiel sparkle

Needs: fluidsynth, a GM soundfont (fluid-soundfont-gm), python mido, ffmpeg.
Usage: python3 compose_song.py [OUT_WAV]   (default: sounds/cozy-song.wav)
"""
import random
import subprocess
import sys
from pathlib import Path

import mido

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sounds" / "cozy-song.wav"
OUT.parent.mkdir(parents=True, exist_ok=True)
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"

BPM = 80
TPB = 480                      # ticks per beat
BAR = 4 * TPB
random.seed(11)

# General MIDI programs (0-based) and channels
PIANO, EPIANO, GLOCK, BASS, STRINGS, REVCYM = 0, 4, 9, 33, 48, 119
CH = {"piano": 0, "epiano": 1, "glock": 2, "bass": 3, "strings": 4, "fx": 5, "drums": 9}

# D major: Dmaj7 - Bm7 - Gmaj7 - A7sus4 -> A
CHORDS = [[50, 54, 57, 61], [47, 50, 54, 57], [43, 47, 50, 54], [45, 50, 52, 55]]
ROOTS = [38, 35, 31, 33]
# glockenspiel melody per chord: (beat, note, beats)
MELODY = [
    [(0, 78, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 73, 1.5)],
    [(0, 74, 1), (1, 71, 1), (2.5, 69, 1.5)],
    [(0, 71, 0.5), (0.5, 74, 0.5), (1, 78, 1), (2, 76, 2)],
    [(0, 76, 1), (1, 74, 1), (2, 73, 0.5), (2.5, 69, 1.5)],
]

events = []  # (tick, msg)


def note(ch, n, start_beats, dur_beats, vel, humanize=True):
    t0 = int(start_beats * TPB) + (random.randint(-12, 12) if humanize else 0)
    t1 = t0 + int(dur_beats * TPB)
    v = max(1, min(127, vel + (random.randint(-8, 8) if humanize else 0)))
    events.append((max(t0, 0), mido.Message("note_on", channel=ch, note=n, velocity=v)))
    events.append((t1, mido.Message("note_off", channel=ch, note=n, velocity=0)))


def cc(ch, control, value, beat):
    events.append((int(beat * TPB), mido.Message("control_change", channel=ch, control=control, value=value)))


# setup: programs, volumes, reverb sends
for name, prog in (("piano", PIANO), ("epiano", EPIANO), ("glock", GLOCK), ("bass", BASS),
                   ("strings", STRINGS), ("fx", REVCYM)):
    events.append((0, mido.Message("program_change", channel=CH[name], program=prog)))
for name, vol, rev in (("piano", 92, 60), ("epiano", 80, 50), ("glock", 70, 80), ("bass", 100, 10),
                       ("strings", 60, 90), ("fx", 70, 70), ("drums", 95, 30)):
    cc(CH[name], 7, vol, 0)
    cc(CH[name], 91, rev, 0)

for bar in range(8):
    b = bar * 4  # beat offset
    k = bar % 4
    chord, root = CHORDS[k], ROOTS[k]
    if bar < 3:
        # intro: gentle broken-chord piano in eighths
        pattern = [0, 2, 1, 3, 2, 1, 3, 2]
        for i, idx in enumerate(pattern):
            vel = 36 + (10 if i == 0 else 0) + bar * 4
            note(CH["piano"], chord[idx] + 12, b + i * 0.5, 0.9, vel)
        note(CH["piano"], root + 12, b, 3.8, 40 + bar * 4)
    else:
        # drop: piano chords on beats 1 and 2.5, electric piano pad, bass, glock melody
        for n in chord:
            note(CH["piano"], n + 12, b, 1.4, 58)
            note(CH["piano"], n + 12, b + 2.5, 1.3, 50)
            note(CH["epiano"], n, b, 3.9, 40)
        note(CH["bass"], root, b, 1.4, 92)
        note(CH["bass"], root, b + 1.5, 0.4, 70)
        note(CH["bass"], root + 7, b + 2.5, 1.2, 80)
        for (off, n, dur) in MELODY[k]:
            note(CH["glock"], n, b + off, dur, 64 if bar < 7 else 74)
        # drums: soft kick, side-stick, swung hats, shaker
        for beat in range(4):
            if beat in (0, 2):
                note(CH["drums"], 36, b + beat, 0.5, 92)
            if beat in (1, 3):
                note(CH["drums"], 37, b + beat, 0.5, 70)
            note(CH["drums"], 42, b + beat, 0.25, 52)
            note(CH["drums"], 42, b + beat + 0.58, 0.25, 38)  # swing
            note(CH["drums"], 70, b + beat + 0.5, 0.25, 34)
        if bar == 5:
            note(CH["drums"], 36, b + 3.5, 0.5, 70)
    if bar == 7:
        note(CH["drums"], 49, b, 2, 78)  # crash on the reveal
        for n in chord:
            note(CH["strings"], n + 12, b, 4, 62)

# reverse-cymbal swell into the drop (lands on bar 4 = 9 s)
note(CH["fx"], 60, 10, 2.0, 90, humanize=False)

# ending (bar 9, 24 s): final Dmaj9 rings out, glockenspiel sparkle
end = 32
for n in [38, 50, 54, 57, 61, 64]:
    note(CH["piano"], n + (12 if n > 40 else 0), end, 6, 60, humanize=False)
for n in [50, 54, 57, 61]:
    note(CH["strings"], n + 12, end, 5, 50, humanize=False)
note(CH["bass"], 38, end, 4, 85, humanize=False)
for i, n in enumerate([81, 85, 88, 90, 93]):
    note(CH["glock"], n, end + 0.5 + i * 0.25, 1.5, 55 - i * 4, humanize=False)
for name in ("piano", "strings", "glock"):
    cc(CH[name], 64, 127, end)  # sustain pedal

# write MIDI
mid = mido.MidiFile(ticks_per_beat=TPB)
track = mido.MidiTrack()
mid.tracks.append(track)
track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0))
last = 0
for tick, msg in sorted(events, key=lambda e: (e[0], e[1].type == "note_on")):
    track.append(msg.copy(time=tick - last))
    last = tick
midi_path = OUT.with_suffix(".mid")
mid.save(midi_path)

raw = OUT.with_name(OUT.stem + "-raw.wav")
subprocess.run(["fluidsynth", "-ni", "-g", "0.7", "-r", "44100", "-F", str(raw), SF2, str(midi_path)],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# warm it up: gentle low-pass, light compression, loudness to ~-14 LUFS, trim to 27 s
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
                "lowpass=f=11000,acompressor=threshold=0.2:ratio=2.5:attack=15:release=200,"
                "loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:27,afade=t=out:st=25.5:d=1.5",
                "-ar", "44100", str(OUT)], check=True)
raw.unlink()
print("wrote", OUT)
