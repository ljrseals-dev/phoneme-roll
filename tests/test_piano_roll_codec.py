import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import random
from piano_roll_codec import *

def test_demo64_is_bijective():
    c = demo64_codec(); assert c.vocab_size == 64
    notes = [c.decode_token(t) for t in range(64)]
    assert len(set(notes)) == 64                      # every id is a distinct note
    assert all(c.encode_note(*n) == t for t, n in enumerate(notes))

def test_roundtrip_random_full():
    c = full_midi_codec(); r = random.Random(1)
    for _ in range(200):
        notes = [(r.choice([None] + list(range(128))), r.choice(c.durations)) for _ in range(r.randint(0, 40))]
        assert c.decode(c.encode(notes)) == notes
    assert c.vocab_size <= 32000

def test_specials_and_eos_stop():
    c = full_midi_codec(); ids = c.encode([(60, 0.25)])
    assert ids[0] == 1 and ids[-1] == 2
    assert c.decode(ids + [c.encode_note(62, 0.5)]) == [(60, 0.25)]

def test_strict_and_snap():
    c = full_midi_codec()
    try: c.encode([(60, 0.3)]); assert False
    except ValueError: pass
    assert c.decode(c.encode([(60, 0.3)], strict=False)) == [(60, 0.25)]

def test_frames_roundtrip():
    c = full_midi_codec()
    frames = [60]*4 + [None]*2 + [62]*3 + [60]*20          # last run splits across durations
    assert c.decode_frames(c.encode_frames(frames)) == frames
    assert len(set(c.encode_frames([60]*3))) == 1 + 2      # bos, one 0.75 note, eos distinct ids

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("all tests passed")
