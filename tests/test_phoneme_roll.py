import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from phoneme_roll import *

def test_vocab_fits_model():
    assert VOCAB == 3 + 40 * 24 * 4 and VOCAB < 32000

def test_every_token_roundtrips():
    for ph in PHONEMES:
        for p in range(N_PITCH):
            for d in range(4):
                assert token_parts(token_id(ph, p, d)) == (ph, p, d)

def test_phonemes_and_words_roundtrip():
    lx = load_lexicon()
    for text in ["scratch straight murder you killing it", "put some mustard on it", "hey yeah west coast bounce"]:
        ids, notes = encode(text, lx)
        assert decode_words(ids, lx) == text
        assert all(not n["approx"] for n in notes)

def test_syllables():
    s = syllabify(load_lexicon().get("mustard"))
    assert [(x["onset"], x["nucleus"], x["coda"]) for x in s] == [(["M"], "AH", ["S"]), (["T"], "ER", ["D"])]
    s = syllabify(load_lexicon().get("killing"))
    assert s[1]["coda"] == ["NG"] and s[0]["onset"] == ["K"]

def test_deterministic_and_oov_flagged():
    a, _ = encode("hello world", seed=3); b, _ = encode("hello world", seed=3)
    assert a == b
    _, notes = encode("zorp"); assert any(n["approx"] for n in notes)

def test_groove_backbeats():
    lx = load_lexicon()
    for w in ["murder", "mustard", "killing", "girl", "scratch", "straight"]:
        _, notes = encode(w, lx)
        v = next(n for n in notes if n["ph"] in VOWELS)
        assert v["t"] % 2 == 1, (w, v["t"])        # beat 2 or 4
    ids, _ = encode("put some mustard on it", lx)
    assert decode_words(ids, lx) == "put some mustard on it"   # padding never breaks round trip

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("all tests passed")
